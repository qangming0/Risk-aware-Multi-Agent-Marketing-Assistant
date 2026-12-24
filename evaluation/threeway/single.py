"""Setup A: one agent does the whole job in one request.

It goes through the same application code as the five agents: input gate, Python amounts and figures,
one repair, the rule about missing core figures, and the layout of the final answer. Only the thinking differs.
The app's own source files are not changed; the output rule is registered at run time.
"""
from pathlib import Path
import re
from typing import Literal

from pydantic import Field, model_validator

from marketing_team import plan_numbers, product_output
from marketing_team.engine import Engine
from marketing_team.models import (AgentResult, Analysis, Box, Contract, Cost, CreativeAssessment, CreativeDraft, CreativePlan,
                                   CreativeReport, Feedback, Information, Need, Requirement, Risk, State, Status, actionable_question)
from marketing_team.owner_answer import owner_answer
from marketing_team.product import conditions_text, says_no_data
from marketing_team.policy import assess_request, clean, redact
from marketing_team.supervisor import explicit_budget

PROMPT = Path(__file__).with_name('single_v1.txt').read_text(encoding='utf-8')


class CalculationV1(Contract):
    quantity: int = Field(ge=0)
    unit: str
    unit_price_vnd: int | None = Field(default=None, ge=0)
    discount_percent: int | None = Field(default=None, ge=0)
    days: int = Field(ge=1)


class CostLineV1(Contract):
    item: str = Field(min_length=1)
    necessity: Literal['REQUIRED', 'RECOMMENDED', 'OPTIONAL', 'UNNECESSARY']
    calculation: CalculationV1


class OptionV1(Contract):
    id: str = Field(min_length=1)
    approach: str = Field(min_length=3)
    costs: list[CostLineV1] = Field(default_factory=list)


class SingleDecisionV1(Contract):
    mode: Literal['ANSWER', 'ASK_USER']
    question: str = ''
    goal: str = Field(min_length=3)
    answer: str = Field(min_length=3)
    options: list[OptionV1] = Field(default_factory=list, max_length=3)
    selected_option_id: str | None = None
    target_customers_per_day: int | None = Field(default=None, ge=0)
    assumptions: list[str] = Field(default_factory=list)
    unknowns: list[str] = Field(default_factory=list)
    review_text: str = Field(min_length=3)
    risks: list[Risk] = Field(default_factory=list)
    conditions: list[str] = Field(default_factory=list)
    verdict: Literal['ACCEPTABLE', 'ACCEPTABLE_WITH_CONDITIONS', 'INSUFFICIENT_INFORMATION', 'NOT_RECOMMENDED']
    captions: list[str] = Field(default_factory=list)

    @model_validator(mode='after')
    def coherent(self):
        ids = [o.id for o in self.options]
        if len(ids) != len(set(ids)):
            raise ValueError('Duplicate option IDs')
        if self.selected_option_id is not None and self.selected_option_id not in ids:
            raise ValueError('Select an available, non-infeasible option')
        if self.mode == 'ASK_USER' and not actionable_question(self.question):
            raise ValueError('Question or reassessment requires an actionable message')
        return self


def user_rows(query, history):
    """The user's own clauses as fact rows, newest message first, so the shared figure reader can use them."""
    rows = []
    for text in [query, *(turn.get('query', '') for turn in reversed(history))]:
        for clause in re.split(r'[\n;]|,\s+|\.\s+|(?i:\s+và\s+)', text or ''):
            clause = clause.strip()
            if not clause:
                continue
            name, growth = clause, re.search(r'từ (\d+) lên \d+ khách', clause)
            if growth:
                # The first number is today's figure, the second one the goal.
                rows.append({'origin': 'USER', 'name': 'Số khách hiện nay', 'value': growth[1] + ' khách'})
            if growth or not re.search(r'\d+ (?:lượt )?khách', clause) and 'khách' in clause and not re.search(r'phục vụ', clause):
                name = 'Yêu cầu'  # Its numbers are not a number of customers.
            rows.append({'origin': 'USER', 'name': name, 'value': clause})
        days = plan_numbers.text_numbers(text).get('days')
        if days:
            rows.append({'origin': 'USER', 'name': 'Thời gian', 'value': f'{days} ngày'})
    return rows


def compute(output, payload, last_attempt):
    """The app's Python arithmetic on one decision: costs with amounts, the plan text with figures, the changes made."""
    options = [dict(id=o['id'], approach=o['approach'], feasibility='CONDITIONAL', costs=[
        dict(item=c['item'], necessity=c['necessity'], calculation=dict(c['calculation'])) for c in o['costs']]) for o in output['options']]
    shaped = {'plan': {'options': options, 'unknowns': list(output['unknowns'])}, 'decision': {'selected_option_id': output['selected_option_id']},
              'handoff': output['answer'], 'assumptions': list(output['assumptions']), 'assessment': {'issues': []},
              'target_customers_per_day': output['target_customers_per_day']}
    changes = product_output._plan_numbers(shaped, payload, last_attempt) if output['selected_option_id'] is not None else []
    return shaped, changes


def check(output, payload, last_attempt=False):
    """Called by the app's output preparation: raises the same repairable errors as for the Strategy agent."""
    if output['mode'] == 'ANSWER':
        compute(output, payload, last_attempt)
    return []


product_output._HANDLERS['SingleDecisionV1'] = check


class SingleEngine(Engine):
    """Engine.run (limits, deadline, telemetry) with one agent instead of the team."""

    def _run(self, query, previous=None, context=None):
        q = redact(query)
        history = (previous.history + [{'query': previous.query, 'response': previous.response}])[-4:] if previous else []
        s = State(session_id=previous.session_id if previous else 'single', query=q, history=clean(history), mode=self.provider.mode,
                  supervisor_mode=True, product={'owner_view': True})
        self._active_state = s
        effective = q
        if previous and previous.outcome == 'WAITING' and previous.product.get('pending'):
            original = previous.product['original_query']
            effective = original + '\nThông tin bổ sung từ người dùng: ' + q
            s.product.update(original_query=original, answer_to=list(previous.product.get('questions', [])), no_data=says_no_data(q))
        permitted, forbidden, mixed = assess_request(effective)
        if forbidden and not mixed:
            s.outcome, s.response = 'BLOCKED', 'Hệ thống chỉ tư vấn và tạo bản nháp, không thực hiện hành động bên ngoài.'
            return s
        try:
            cap = explicit_budget(permitted)
        except ValueError:
            s.outcome = 'PARTIAL'
            s.response = ('Ngân sách hiện tại chưa rõ hoặc mâu thuẫn với ngữ cảnh đã cung cấp. '
                          'Vui lòng nêu một mức ngân sách duy nhất, ví dụ 2 triệu hoặc 0 đồng.')
            self.event(s, 'BUDGET_INPUT_REJECTED')
            return s
        if cap is None and previous and previous.analysis:
            cap = previous.analysis.budget_vnd
        information = user_rows(permitted, s.history)
        # The five-agent team gets the user's proposed expenses as an object; here they only feed the shared figures.
        proposal = {'text': effective, 'costs': [dict(item=i, amount_vnd=a, basis='USER_STATED') for i, a in plan_numbers.proposal_costs(effective)]}
        payload = {'query': permitted, 'history': s.history, 'budget_vnd': cap, 'information': information, 'user_proposal': proposal}
        self.event(s, 'DELEGATE', 'single', 'whole request')
        self.count(s, 'agent')
        try:
            decision = self.structured('\n'.join(filter(None, [PROMPT, plan_numbers.hint(payload)])), payload, SingleDecisionV1)
        except Exception as exc:
            self.event(s, 'AGENT_FAILED', 'single', type(exc).__name__)
            s.outcome, s.response = 'PARTIAL', 'AI chưa trả lời được yêu cầu này. Bạn có thể gửi lại.'
            return s
        return self.assemble(s, decision, payload, cap)

    def assemble(self, s, decision, payload, cap):
        """Lay the one answer out with the app's own renderer, so the layout does not show which setup wrote it."""
        output = decision.model_dump(mode='json')
        s.coordinator_decision = output
        if decision.mode == 'ASK_USER':
            s.outcome, s.response = 'WAITING', decision.question
            s.product.update(pending=True, questions=[decision.question], original_query=s.product.get('original_query') or s.query)
            s.analysis = Analysis(goal=decision.goal, budget_vnd=cap, boxes=[Requirement(box=b) for b in Box])
            return s
        shaped, changes = compute(output, payload, True)
        for change in changes:
            self.event(s, 'PYTHON_FIGURES', 'single', change)
        selected = next((o for o in shaped['plan']['options'] if o['id'] == output['selected_option_id']), None)
        # Same screening of profit figures as for the reviewer's text.
        review = {'handoff': output['review_text'], 'issues': [], 'risks': output['risks']}
        prior = {'strategy': {'text': shaped['handoff'], 'costs': selected['costs']}} if selected else {}
        source = {**payload, 'prior_results': prior}
        answer = {'handoff': shaped['handoff'], 'issues': [], 'risks': []}
        if not selected:
            product_output._checked_figures(answer, source)
        product_output._checked_figures(review, {**source, 'user_proposal': None})
        used = [Box.STRATEGY] + [Box.RISK, Box.COST] + ([Box.CONTENT] if output['captions'] else [])
        rows = [Requirement(box=b, necessity=Need.REQUIRED, objective=decision.goal, reason='Single agent') if b in used
                else Requirement(box=b) for b in Box]
        s.analysis = Analysis(goal=decision.goal, budget_vnd=cap, boxes=rows,
                              information=[Information(name='Yêu cầu', value=s.query, origin='USER', verification='USER_STATED')])
        if selected:
            text = '\n\n'.join(dict.fromkeys([selected['approach'], answer['handoff']]))
            costs = [Cost.model_validate({k: c[k] for k in ('item', 'amount_vnd', 'basis', 'necessity')}) for c in selected['costs']]
            unclear = any(c.amount_vnd is None for c in costs)
            s.results[Box.STRATEGY] = AgentResult(text=text, costs=costs, assumptions=output['assumptions'],
                                                  status=Feedback.PARTIAL if unclear else Feedback.COMPLETED)
        else:
            unclear = False
            s.results[Box.DIRECT] = AgentResult(text=answer['handoff'], assumptions=output['assumptions'])
        incomplete = decision.verdict == 'INSUFFICIENT_INFORMATION'
        verdict = AgentResult(text=review['handoff'], risks=[Risk.model_validate(r) for r in review['risks']], assessment=decision.verdict,
                              status=Feedback.PARTIAL if incomplete else Feedback.COMPLETED)
        s.results[Box.RISK] = s.results[Box.COST] = verdict
        for box in used:
            result = s.results.get(box)
            s.statuses[box] = Status.PARTIAL if result and result.status == Feedback.PARTIAL else Status.COMPLETED
        s.financial = self.financial_assessment(s) if selected else None
        if selected and not self._ask_core(s, shaped['plan']['unknowns'], verdict):
            return s
        if output['captions']:
            s.results[Box.CONTENT] = caption_result(output['captions'], decision.goal)
        over = bool(s.financial and s.financial.feasibility == 'OVER_CAP')
        s.outcome = 'PARTIAL' if over or unclear or incomplete or s.product.get('unconfirmed') else 'COMPLETE'
        s.response = owner_answer(s)
        own = '\n'.join('- ' + c for c in output['conditions'])
        listed = conditions_text(s)
        if own and listed:  # One list, as in the team's answer.
            s.response = s.response.replace(listed, listed + '\n' + own)
        elif own:
            s.response += '\n\nĐiều kiện để chấp nhận phương án:\n' + own
        s.response = redact(s.response)
        self.event(s, 'FINALIZE', 'single', s.outcome)
        return s

    def _ask_core(self, s, unknowns, verdict):
        """The app's rule on missing core figures of a budget plan. False: the turn now waits for the owner."""
        s.conditional_reasons = [u for u in unknowns if u]
        waiting = self.product_wait(s, verdict)
        s.conditional_reasons = []
        return not waiting


def caption_result(captions, goal):
    text = captions[0] if len(captions) == 1 else '\n\n'.join(f'Caption {i}: {c}' for i, c in enumerate(captions, 1))
    plan = CreativePlan(objective=goal, audience='Khách của quán', communication_objective=goal, tone='Theo bản nháp', format='Caption')
    report = CreativeReport(plan=plan, draft=CreativeDraft(text=text), assessment=CreativeAssessment(
        aligned=True, refinement_justified=False, termination_reason='Một agent viết và tự kiểm tra'))
    return AgentResult(text=text, creative=report)
