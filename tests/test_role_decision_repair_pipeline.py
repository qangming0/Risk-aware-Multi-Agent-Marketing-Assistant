"""No-network tests: historical public replay and explicitly authored repairs.

No production response is normalized or retrospectively marked successful.
The authored positive responses are software fixtures, not live model evidence.
"""
import copy
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from pydantic import ValidationError

from marketing_team import providers
from marketing_team.engine import Engine
from marketing_team.models import (AgentResult, Analysis, Box, Cost, Need, State,
    StrategyAssessment, StrategyDecision, StrategyOption, StrategyPlan, Feedback,
    ReviewIssue, RevisionRequest)
from marketing_team.decisions import (CreativeDecisionV1, StrategyDecisionV1,
    RiskDecisionV1, adapt_decision)
from evaluation.live.models import RunSettings, ExperimentBudget
from evaluation.live.provider import ExperimentProvider
from evaluation.live.quota import UsageLedger, QuotaController

ROOT = Path(__file__).resolve().parents[1]
FIXTURE = json.loads((Path(__file__).parent / 'fixtures/role_decision_sys02_public_replay.json').read_text())
ANALYSIS, BAD_SCHEMA, BAD_CONTEXT = FIXTURE['outputs']


def good_creative():
    result = copy.deepcopy(BAD_CONTEXT)
    result['draft'].update(text='Dành chút thời gian cho một tách cà phê cùng [Tên cửa hàng]!',
                           claims=[dict(text='[Tên cửa hàng]', kind='PLACEHOLDER', fact_name=None,
                                        evidence_refs=[], qualification='Tên cửa hàng chưa được cung cấp')],
                           placeholders=['[Tên cửa hàng]'])
    result['assessment'].update(termination_reason='Đã hoàn thành bản nháp trung tính', refinement_reason='')
    result['unknowns'] = ['Tên cửa hàng']
    result['revision_reason'] = ''
    return result


def summary():
    return AgentResult(text=good_creative()['draft']['text']).model_dump(mode='json')


class ScriptedTransport:
    def __init__(self, outputs):
        self.outputs = list(outputs)
        self.requests = []

    def __call__(self, url, key, body):
        # Reject accidental requests instead of ever delegating to real network.
        if not self.outputs:
            raise AssertionError('Unexpected simulated transport request')
        self.requests.append(copy.deepcopy(body))
        return {'model':'openai/gpt-oss-120b', 'usage':{'prompt_tokens':10,'completion_tokens':5,'total_tokens':15},
                'choices':[{'finish_reason':'stop','message':{'content':json.dumps(self.outputs.pop(0),ensure_ascii=False)}}]}


class RepairPipelineTests(unittest.TestCase):
    def setUp(self):
        self.network = patch('urllib.request.urlopen', side_effect=AssertionError('Network forbidden'))
        self.network.start()
        self.addCleanup(self.network.stop)

    def provider(self, cap=6, legacy=False):
        p = providers.GroqProvider(max_api_calls=cap,max_completion_tokens=4000)
        p.interface_version = 'legacy' if legacy else 'role-decision-v1'
        p.schema_modes = {name:'best-effort' for name in ('CreativeDecisionV1','StrategyDecisionV1','RiskDecisionV1','AgentResult')}
        return p

    def system(self, outputs, *, cap=6, provider=None):
        p = provider or self.provider(cap)
        transport = ScriptedTransport(outputs)
        with patch.object(providers,'post',transport):
            result = Engine(p,limits={'llm':5},controls={'max_provider_requests':cap}).run(FIXTURE['query'], context=FIXTURE['context'])
        self.assertFalse(transport.outputs, 'Unconsumed scripted responses')
        return result,p,transport.requests

    def test_historical_replay_remains_partial_and_records_context_failure(self):
        s,p,requests = self.system([ANALYSIS,BAD_SCHEMA,BAD_CONTEXT])
        self.assertEqual(s.outcome,'PARTIAL')
        self.assertEqual(len(requests),3)
        self.assertEqual([r['outcome'] for r in p.call_records],['valid','invalid_output','invalid_output'])
        self.assertEqual(p.call_records[-1]['validation']['category'],'contextual_validation')
        self.assertEqual(p.call_records[-1]['validation']['errors'][0]['constraint'],'claim_span')
        self.assertEqual(s.telemetry['provider_records'][-1]['contextual_validation']['outcome'],'invalid')
        self.assertNotIn(Box.CONTENT,s.results)
        msg=requests[-1]['messages'][-1]['content']
        self.assertIn('["draft", "claims", 1]',msg)
        self.assertIn('["assessment", "termination_reason"]',msg)
        self.assertIn('exact draft span',msg)
        self.assertNotIn(BAD_SCHEMA['draft']['text'],msg)

    def test_schema_repair_authored_fixture_delivers_caption(self):
        s,p,requests=self.system([ANALYSIS,BAD_SCHEMA,good_creative(),summary()])
        self.assertEqual(s.outcome,'COMPLETE')
        self.assertIn(good_creative()['draft']['text'],s.response)
        self.assertEqual(len(requests),4)
        self.assertEqual(s.telemetry['repair_attempts'],1)
        self.assertEqual(p.call_records[2]['contextual_validation']['outcome'],'valid')

    def test_contextual_failure_uses_same_one_repair(self):
        s,p,requests=self.system([ANALYSIS,BAD_CONTEXT,good_creative(),summary()])
        self.assertEqual(s.outcome,'COMPLETE')
        self.assertEqual(len(requests),4)
        self.assertEqual(p.call_records[1]['validation']['category'],'contextual_validation')
        self.assertIn('exact substring',requests[2]['messages'][-1]['content'])
        self.assertEqual(s.telemetry['repair_attempts'],1)

    def test_two_contextual_failures_never_add_third_attempt(self):
        s,p,requests=self.system([ANALYSIS,BAD_CONTEXT,BAD_CONTEXT])
        self.assertEqual(s.outcome,'PARTIAL')
        self.assertEqual(len(requests),3)
        self.assertEqual(s.telemetry['repair_attempts'],1)
        self.assertNotIn(Box.CONTENT,s.results)

    def test_normal_path_needs_no_repair(self):
        s,p,requests=self.system([ANALYSIS,good_creative(),summary()])
        self.assertEqual(s.outcome,'COMPLETE')
        self.assertEqual(len(requests),3)
        self.assertEqual(s.telemetry['repair_attempts'],0)

    def test_physical_cap_blocks_repair(self):
        s,p,requests=self.system([ANALYSIS,BAD_CONTEXT],cap=2)
        self.assertEqual(s.outcome,'PARTIAL')
        self.assertEqual(len(requests),2)
        self.assertEqual(p.call_records[-1]['validation']['category'],'contextual_validation')

    def test_unauthorized_image_is_not_silently_removed(self):
        invalid=good_creative();invalid['draft']['image_prompt']='Unauthorized image concept'
        s,p,requests=self.system([ANALYSIS,invalid,invalid])
        self.assertEqual(s.outcome,'PARTIAL')
        self.assertEqual(len(requests),3)
        self.assertEqual(p.call_records[-1]['validation']['errors'][0]['constraint'],'image_authorization')
        repair = requests[-1]['messages'][-1]['content']
        for field in (*CreativeDecisionV1.model_fields, 'unsupported_claims', 'image_prompt'):
            self.assertIn(field, repair)
        self.assertNotIn('Unauthorized image concept', repair)
        self.assertNotIn(Box.CONTENT,s.results)

    def test_budget_review_cycle_repaired_before_dispatch(self):
        good = copy.deepcopy(ANALYSIS)
        boxes = {r['box']: r for r in good['boxes']}
        for key in ('strategy', 'research', 'cost'):
            boxes[key].update(necessity='REQUIRED', objective='Plan budget', reason='User budget', dependencies=[])
        boxes['strategy']['dependencies'] = ['research']
        bad = copy.deepcopy(good)
        next(r for r in bad['boxes'] if r['box']=='research')['dependencies'] = ['cost']
        provider = self.provider()
        transport = ScriptedTransport([bad, good])
        with patch.object(providers, 'post', transport):
            result = provider.structured('Analyze', {'user_context': {'budget_vnd': 0}}, Analysis)
        self.assertEqual(provider.call_records[0]['validation']['errors'][0]['constraint'], 'budget_review_order')
        self.assertIn(providers.BUDGET_ORDER, transport.requests[-1]['messages'][-1]['content'])
        self.assertEqual(next(r for r in result.boxes if r.box == Box.STRATEGY).dependencies, [Box.RESEARCH])

    def test_legacy_path_unchanged(self):
        decision=CreativeDecisionV1.model_validate(good_creative())
        a=Analysis.model_validate(ANALYSIS)
        state=State(session_id='legacy-fixture',query=FIXTURE['query'],analysis=a,mode='live')
        result=adapt_decision(decision,{'tasks':[{'box':'content'}],'strategy_id':None,'review_id':None},state=state,group=[Box.CONTENT])
        s,p,requests=self.system([ANALYSIS,result.model_dump(mode='json'),summary()],provider=self.provider(legacy=True))
        self.assertEqual(s.outcome,'COMPLETE')
        self.assertEqual(requests[1]['response_format']['json_schema']['name'],'AgentResult')
        self.assertNotIn('contextual_validation',p.call_records[1])

    def test_persisted_quota_records_contextual_repair_outcome(self):
        # Real local quota controller, temporary database, fake time and HTTP only.
        # Production budget JSON is loaded unchanged.
        budget=ExperimentBudget.model_validate_json((ROOT/'evaluation/live/proposed-role-decision-v1-sys02-budget.json').read_text())
        settings=RunSettings(suite='system',provider='groq',model='openai/gpt-oss-120b',
                             interface_version='role-decision-v1',groq_compatibility='shared-best-effort')
        now=[100000.0]
        with tempfile.TemporaryDirectory() as tmp:
            ledger=UsageLedger(Path(tmp)/'offline.sqlite')
            try:
                ledger.register('offline','fixture',now[0])
                controller=QuotaController(ledger,'offline',budget,'groq',settings.model,
                                           clock=lambda:now[0],sleep=lambda n:now.__setitem__(0,now[0]+n))
                controller.case_context('SYS02','fixture')
                p=ExperimentProvider(settings,controller)
                s,p,requests=self.system([ANALYSIS,BAD_CONTEXT,good_creative(),summary()],provider=p)
                rows=ledger.rows('offline')
                self.assertEqual(s.outcome,'COMPLETE')
                self.assertEqual(len(rows),4)
                self.assertEqual(sum(r['repair'] for r in rows),1)
                self.assertEqual(rows[1]['category'],'contextual_validation')
                self.assertEqual(rows[1]['status'],'invalid_output')
                self.assertEqual(rows[2]['status'],'valid')
                self.assertEqual(ledger.experiment('offline')['logical'],3)
                self.assertTrue(all(len(json.dumps(req,ensure_ascii=False).encode())+512 <= budget.max_input_tokens_per_request for req in requests))
            finally:
                ledger.db.close()

    def test_strategy_context_guard_rejects_forged_evidence_and_recovers(self):
        a=Analysis.model_validate(ANALYSIS)
        for task in a.boxes:
            if task.box==Box.STRATEGY:
                task.necessity=Need.REQUIRED;task.objective='Chọn thông điệp';task.reason='Yêu cầu fixture'
        state=State(session_id='strategy-fixture',query=FIXTURE['query'],analysis=a,mode='live')
        good=StrategyDecisionV1(intent='DELIVER',handoff='Chọn lời mời thưởng thức cà phê.',
            plan=StrategyPlan(objective='Chọn thông điệp',options=[StrategyOption(id='O1',approach='Lời mời trung tính',tradeoffs=['Không mô tả đặc điểm chưa biết'],feasibility='FEASIBLE')]),
            decision=StrategyDecision(selected_option_id='O1',rationale='Không cần giả định về sản phẩm',affected_decision='Thông điệp'),
            assessment=StrategyAssessment(sufficiency='SUFFICIENT',confidence='MODERATE',refinement_justified=False,termination_reason='Đã chọn thông điệp'),material_risk=False).model_dump(mode='json')
        bad=copy.deepcopy(good);bad['plan']['options'][0]['evidence_refs']=['forged']
        p=self.provider();transport=ScriptedTransport([bad,good])
        with patch.object(providers,'post',transport):
            result=Engine(p).execute(state,'strategy',[Box.STRATEGY],'')
        self.assertEqual(result.status,Feedback.COMPLETED)
        self.assertEqual(result.strategy.decision.selected_option_id,'O1')
        self.assertEqual(p.call_records[0]['validation']['errors'][0]['constraint'],'strategy_reference')
        self.assertEqual(len(transport.requests),2)

    def test_strategy_decision_repair_preserves_unresolved_gaps(self):
        from pydantic import ValidationError
        good = StrategyDecisionV1(intent='PARTIAL', handoff='Chưa đủ dữ liệu',
            plan=StrategyPlan(objective='Lập kế hoạch', unknowns=['unknown-private'],
                options=[StrategyOption(id='O1', approach='Thử nghiệm nhỏ',
                    tradeoffs=['Chưa biết giá'], feasibility='FEASIBLE')]),
            decision=StrategyDecision(selected_option_id='O1', rationale='Cần kiểm tra',
                affected_decision='Ngân sách'),
            assessment=StrategyAssessment(sufficiency='CONDITIONAL', issues=['unresolved-private'],
                confidence='MODERATE', refinement_justified=False, termination_reason='Cần báo giá'),
            material_risk=True).model_dump(mode='json')
        bad = copy.deepcopy(good)
        bad['assessment']['sufficiency'] = 'SUFFICIENT'
        with self.assertRaises(ValidationError) as caught:
            StrategyDecisionV1.model_validate(bad)
        diagnostic = providers.validation_diagnostic(caught.exception, providers.strict_schema(StrategyDecisionV1))
        self.assertEqual(diagnostic['errors'][0]['constraint'], 'strategy_sufficiency')
        hint = providers.role_repair_feedback(diagnostic)
        for term in ('plan.unknowns', 'assessment.issues', 'CONDITIONAL', 'BLOCKING'):
            self.assertIn(term, hint)
        self.assertNotIn('private', hint)

    def test_risk_guard_never_approves_over_cap(self):
        a=Analysis.model_validate(ANALYSIS);a.budget_vnd=2000000
        state=State(session_id='risk-fixture',query=FIXTURE['query'],analysis=a,mode='live',
                    results={Box.STRATEGY:AgentResult(text='Chi phí đề xuất',costs=[Cost(item='Quảng bá',amount_vnd=2500000,basis='ESTIMATE')])})
        bad=RiskDecisionV1(verdict='ACCEPTABLE',handoff='Đã duyệt',material_risk=False).model_dump(mode='json')
        p=self.provider();transport=ScriptedTransport([bad,bad])
        with patch.object(providers,'post',transport):
            with self.assertRaises(providers.ProviderError):
                Engine(p).execute(state,'risk_cost',[Box.RISK],'')
        self.assertEqual(len(transport.requests),2)
        self.assertTrue(all(r['validation']['errors'][0]['constraint']=='financial_acceptance' for r in p.call_records))
        self.assertEqual(state.results[Box.STRATEGY].costs[0].amount_vnd,2500000)

    def test_risk_action_and_missing_information_repairs_preserve_real_gap(self):
        good = RiskDecisionV1(verdict='INSUFFICIENT_INFORMATION',
            incomplete_action={'kind':'ASK_USER','message':'Ngày nào có thể chạy thử?', 'requests':[]},
            handoff='Chưa thể kết luận khi thiếu lịch vận hành.',
            missing_information=['gap-private-marker'], material_risk=False).model_dump(mode='json')
        request = dict(box='clarification', objective='Cần lịch chạy thử', reason='Thiếu lịch vận hành',
                       affected_task='risk', context='private-context-marker')
        cases = []
        for box in ('clarification', 'research'):
            bad = copy.deepcopy(good)
            bad['incomplete_action']['requests'] = [{**request, 'box':box}]
            cases.append((bad, 'risk_action_requests'))
        for verdict in ('ACCEPTABLE', 'ACCEPTABLE_WITH_CONDITIONS'):
            bad = copy.deepcopy(good)
            bad.update(verdict=verdict, incomplete_action=None)
            cases.append((bad, 'risk_acceptance_findings'))
        for bad, constraint in cases:
            with self.subTest(constraint=constraint, verdict=bad['verdict']):
                with self.assertRaises(ValidationError) as caught:
                    RiskDecisionV1.model_validate(bad)
                diagnostic = providers.validation_diagnostic(caught.exception, providers.strict_schema(RiskDecisionV1))
                self.assertEqual(diagnostic['errors'][0]['constraint'], constraint)
                feedback = providers.role_repair_feedback(diagnostic)
                self.assertTrue(feedback)
                for secret in ('gap-private-marker', 'private-context-marker'):
                    self.assertNotIn(secret, feedback)
                a = Analysis.model_validate(ANALYSIS)
                a.budget_vnd = 2000000
                state = State(session_id='risk-action-fixture', query=FIXTURE['query'], analysis=a, mode='live',
                    results={Box.STRATEGY:AgentResult(text='Phương án thử nghiệm',
                        costs=[Cost(item='Quảng bá', amount_vnd=500000, basis='ESTIMATE')])})
                p = self.provider()
                transport = ScriptedTransport([bad, good])
                with patch.object(providers, 'post', transport):
                    result = Engine(p).execute(state, 'risk_cost', [Box.RISK], '')
                self.assertEqual(len(transport.requests), 2)
                self.assertIn(feedback, transport.requests[1]['messages'][-1]['content'])
                self.assertEqual(result.status, Feedback.NEED_INFORMATION)
                self.assertEqual(result.review.verdict, 'INSUFFICIENT_INFORMATION')
                self.assertEqual(result.review.missing_information, good['missing_information'])
                self.assertEqual(bad['missing_information'], good['missing_information'])


    def test_risk_valid_revision_preserves_budget_and_context(self):
        a=Analysis.model_validate(ANALYSIS);a.budget_vnd=2000000
        state=State(session_id='revision-fixture',query=FIXTURE['query'],analysis=a,mode='live',
                    results={Box.STRATEGY:AgentResult(text='Chi phí đề xuất',costs=[Cost(item='Quảng bá',amount_vnd=2500000,basis='ESTIMATE')])})
        revision=RiskDecisionV1(verdict='REVISION_REQUIRED',handoff='Cần giảm chi phí dự kiến.',material_risk=True,
            revision=RevisionRequest(target=Box.STRATEGY,issue_ids=['I1'],required_correction='Giảm chi phí xuống dưới mức trần'),
            issues=[ReviewIssue(id='I1',category='FINANCIAL',severity='HIGH',likelihood='HIGH',impact='Vượt ngân sách',
                affected_agent=Box.STRATEGY,proposal_element='costs',supporting_facts=['2.500.000 VND là ước tính'],
                correction='Giảm chi phí xuống dưới mức trần',blocking=True)]).model_dump(mode='json')
        p=self.provider();transport=ScriptedTransport([revision])
        with patch.object(providers,'post',transport):
            result=Engine(p).execute(state,'risk_cost',[Box.RISK,Box.COST],'')
        self.assertEqual(len(transport.requests),1)
        self.assertEqual(result.status,Feedback.NEED_REVISION)
        self.assertEqual(result.review.verdict,'REVISION_REQUIRED')
        wire = transport.requests[0]['response_format']['json_schema']['schema']
        self.assertEqual(wire['$defs']['RevisionRequest']['properties']['target']['enum'], ['strategy'])
        self.assertIn('cost', wire['$defs']['Box']['enum'])
        self.assertEqual(result.revision_target,Box.STRATEGY)
        self.assertEqual(result.review.costs.known_total_vnd,2500000)
        self.assertEqual(result.review.costs.feasibility,'OVER_CAP')
        self.assertEqual(result.review.costs.items[0].basis,'ESTIMATE')
        self.assertEqual(p.call_records[0]['contextual_validation']['outcome'],'valid')
        self.assertEqual(len([e for e in state.events if e.kind=='TOOL_CALL']),1)

    def test_unknown_context_failure_does_not_leak_message_or_retry(self):
        with patch('marketing_team.creative.enforce_creative',side_effect=ValueError('untrusted arbitrary failure detail')):
            s,p,requests=self.system([ANALYSIS,good_creative()])
        self.assertEqual(s.outcome,'PARTIAL')
        self.assertEqual(len(requests),2)
        self.assertEqual(p.call_records[-1]['validation']['category'],'contextual_validation')
        self.assertEqual(p.call_records[-1]['validation']['errors'],[])
        self.assertNotIn('untrusted arbitrary failure detail',json.dumps(p.call_records))


if __name__=='__main__':
    unittest.main()
