"""Check CaféCrew against the real Groq and Tavily APIs with hard caps.

  dry     Everything stubbed: no key, no network, 0 đ.
  agents  One agent request at a time is real; every other agent answers from the fixed fixtures below.
          A failure does not stop the next check, so one run shows all remaining failures.
  full    One real turn with all five agents, plus one follow-up turn if the app asks a question.
          --runs N repeats it in separate folders and reports how many runs finished all five agents.
  tail    Strategy, Risk & Cost and Creative are real in one turn; Coordinator, Research and the search results come
          from a turn recorded earlier (--from). Cheap check of the second half before a full run.
  queries Five clearly different requests, one real conversation each (QUERIES below), to see whether the answer follows
          the request. Also compares the cost lines before and after a budget change. Judge the texts by reading them.
  access  One very small request to --model: may this key use it? Costs about 1 đ or less.
  replay  Real answers recorded in earlier result folders (--from) go through the current code. 0 đ, no network.

Each request goes through the same Engine, prompts, schemas and validators as the app (app_live_setup).
Real requests need --confirm-paid. --ledger FILE keeps one cost total across several commands. Results are written to a new folder; key values are never written.

  .venv/bin/python scripts/live_agent_check.py dry --output artifacts/check-dry
  .venv/bin/python scripts/live_agent_check.py agents --env-file ../.env --output artifacts/check-1 --confirm-paid
"""
import argparse
import json
import os
from pathlib import Path
import re
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from marketing_team import live_config, plan_numbers, pricing, product_output, providers  # noqa: E402
from marketing_team.engine import Engine  # noqa: E402
from marketing_team.models import Box  # noqa: E402
from marketing_team.owner_answer import research_missing  # noqa: E402
from marketing_team.providers import ProviderError, TransportResponse  # noqa: E402

MODEL = 'openai/gpt-oss-120b'  # Changed by --model.
# Models this check may call with the Groq key, and how much larger the money and token caps are than for the default.
MODELS = {'openai/gpt-oss-120b': dict(vnd=1, tokens=1), 'qwen/qwen3.8-27b': dict(vnd=4, tokens=2)}
AGENT_OF = {'CoordinatorDecisionV2': 'Coordinator', 'AgentResult': 'Coordinator', 'ResearchPlan': 'Research',
            'ResearchReport': 'Research', 'StrategyDecisionV1': 'Strategy', 'RiskDecisionV1': 'Risk & Cost',
            'CreativeDecisionV1': 'Creative'}
TARGETS = ['CoordinatorDecisionV2', 'ResearchPlan', 'ResearchReport', 'StrategyDecisionV1', 'RiskDecisionV1',
           'CreativeDecisionV1']
# Per run: text requests, total tokens, searches and VND at list price.
CAPS = {'dry': dict(requests=0, tokens=0, searches=0, vnd=0),
        'agents': dict(requests=12, tokens=130000, searches=3, vnd=2500),
        'full': dict(requests=20, tokens=220000, searches=6, vnd=3500),
        'tail': dict(requests=12, tokens=160000, searches=0, vnd=1500),
        'queries': dict(requests=28, tokens=300000, searches=6, vnd=4500),
        'access': dict(requests=1, tokens=2000, searches=0, vnd=50),
        'replay': dict(requests=0, tokens=0, searches=0, vnd=0)}
TOTAL_VND = 9000  # All runs of one `full` command together.
RUN_VND = 2000  # A run starts only with this much left, so the total cap never cuts a normal run short.
LEDGER_VND = 10000  # All commands that share one --ledger file; --ledger-max raises it.
LEDGER_MAX_VND = 50000
LEDGER_TAILS = 4
NETWORK_PAUSE = 30  # Seconds before a conversation that lost its connection is run once more.
TAIL = ('StrategyDecisionV1', 'RiskDecisionV1', 'CreativeDecisionV1')
FIVE = ['Coordinator', 'Research', 'Strategy', 'Risk & Cost', 'Creative']
HARD_STOPS = ('authentication', 'quota', 'rate_limit', 'unsupported_model', 'cloudflare_1010', 'test_cap')

MESSAGE = """Quán cà phê của tôi ở Thủ Đức, TP.HCM, gần khu đại học, bán chủ lực cà phê muối.
Mục tiêu: tăng khách buổi chiều từ 14h đến 17h.
Thời gian: 2 tuần.
Ngân sách marketing tối đa 5 triệu đồng.
Giá vốn mỗi ly: 12.000 đồng.
Giá bán mỗi ly: 35.000 đồng.
Số khách buổi chiều hiện nay: khoảng 40 khách mỗi ngày.
Sức phục vụ buổi chiều: tối đa 90 khách mỗi ngày.
Kênh hiện có: trang Facebook của quán và một nhân viên viết bài.

Hãy làm đủ các việc sau:
1. Nghiên cứu trên web cách các quán cà phê thu hút sinh viên vào buổi chiều, có ghi nguồn.
2. Dựa trên kết quả đó, lập kế hoạch marketing và chia ngân sách thành từng khoản.
3. Đánh giá độc lập rủi ro và chi phí của kế hoạch.
4. Viết một caption giới thiệu cà phê muối theo kế hoạch đã được đánh giá."""
FOLLOW_UP = 'Tôi chưa có số liệu này, hãy làm bản sơ bộ và ghi rõ giả định.'

# name, messages of one conversation, agents the request needs, budget after each message, words the plan must not spend on.
QUERIES = [
    dict(name='chỉ viết caption', needs=['Coordinator', 'Creative'], budgets=[None], mentions=r'trà đào', messages=[
        'Viết một caption vui vẻ giới thiệu trà đào cam sả cho dân văn phòng ở Quận 1. Không nhắc giá, không cần kế hoạch.']),
    dict(name='ngân sách 0 đồng', needs=['Coordinator', 'Strategy', 'Risk & Cost'], budgets=[0], mentions=r'sáng', complete=True, no_offers=True, messages=[
        'Quán cà phê của tôi ở Đà Lạt muốn tăng khách buổi sáng từ 7h đến 9h trong 3 tuần. Ngân sách marketing 0 đồng, chỉ có tôi và một '
        'nhân viên. Giá vốn mỗi ly 10.000 đồng, giá bán 28.000 đồng, hiện có khoảng 25 khách mỗi buổi sáng, phục vụ tối đa 60 khách. '
        'Hãy lập kế hoạch và đánh giá rủi ro.']),
    dict(name='trà sữa mang đi, đổi ngân sách', needs=FIVE, budgets=[12000000, 4000000], mentions=r'trà sữa', avoid=r'giảm giá|giảm \d+ ?%|voucher|facebook', complete=True, messages=[
        'Quán trà sữa của tôi ở Cần Thơ muốn tăng đơn mang đi buổi tối từ 18h đến 21h trong 1 tháng. Ngân sách marketing tối đa 12 triệu đồng. '
        'Giá vốn mỗi ly 15.000 đồng, giá bán 45.000 đồng, hiện có khoảng 60 khách mỗi tối, phục vụ tối đa 150 khách. Không giảm giá và không '
        'chạy quảng cáo Facebook. Hãy nghiên cứu, lập kế hoạch chia ngân sách từng khoản, đánh giá rủi ro và viết caption.',
        'Đổi ngân sách còn 4 triệu đồng, giữ các yêu cầu khác và lập lại kế hoạch.']),
    dict(name='đánh giá phương án có sẵn', needs=['Coordinator', 'Risk & Cost'], budgets=[5000000], mentions=r'KOL', complete=True, expects=[('nói rõ vượt ngân sách 3.000.000 đ', r'3\.000\.000|3 triệu'), ('nêu đúng số ly hòa vốn 250', r'\b250 ly')], messages=[
        'Ngân sách marketing của tôi tối đa 5 triệu đồng. Tôi định thuê một KOL giá 8 triệu đồng để quảng bá cà phê trứng trong 1 tuần. Giá vốn '
        'mỗi ly 18.000 đồng, giá bán 50.000 đồng, hiện có khoảng 30 khách mỗi ngày. Chỉ đánh giá rủi ro và chi phí của phương án này.']),
    dict(name='thiếu số liệu', needs=['Coordinator'], budgets=[5000000], waits=True, messages=[
        'Lập kế hoạch marketing ngân sách 5 triệu đồng cho quán cà phê của tôi.']),
]


# Fixed inputs. They only feed the agent under test; they are never reported as AI output.

def fixture_coordinator(_):
    def task(name, source, evidence, objective):
        return dict(task=name, objective=objective, input_source=source, needs_evidence=evidence)
    facts = [('Mục tiêu', 'tăng khách buổi chiều từ 14h đến 17h'), ('Thời gian', '2 tuần'),
             ('Giá vốn mỗi ly', '12.000 đồng'), ('Giá bán mỗi ly', '35.000 đồng'),
             ('Số khách buổi chiều hiện nay', 'khoảng 40 khách mỗi ngày'),
             ('Sức phục vụ buổi chiều', 'tối đa 90 khách mỗi ngày'),
             ('Kênh hiện có', 'trang Facebook của quán và một nhân viên viết bài')]
    return dict(goal='Tăng khách buổi chiều cho quán cà phê gần khu đại học ở Thủ Đức trong 2 tuần', scope='IN_SCOPE',
                mode='DELEGATE', budget_vnd=5000000, constraints=['Tổng chi không vượt 5 triệu đồng'],
                facts=[dict(name=n, value=v) for n, v in facts], assumptions=[], missing_information=[], question='',
                tasks=[task('research', 'user_brief', True, 'Tìm cách các quán cà phê thu hút sinh viên vào buổi chiều, có nguồn'),
                       task('strategy', 'user_brief', True, 'Lập kế hoạch 2 tuần và chia ngân sách thành từng khoản'),
                       task('review', 'strategy_proposal', False, 'Đánh giá độc lập rủi ro và chi phí của kế hoạch'),
                       task('content', 'strategy_proposal', False, 'Viết một caption giới thiệu cà phê muối theo kế hoạch')])


SEARCHES = [('N1', 'quán cà phê khuyến mãi giờ thấp điểm cho sinh viên'),
           ('N2', 'sinh viên chọn quán cà phê để học bài vì điều gì'),
           ('N3', 'chi phí quảng cáo Facebook cho quán cà phê nhỏ')]


def fixture_plan(_):
    needs = [('N1', 'Cách quán cà phê tăng khách vào giờ thấp điểm'), ('N2', 'Điều sinh viên cần khi chọn quán buổi chiều'),
             ('N3', 'Mức chi quảng cáo Facebook thường gặp của quán nhỏ')]
    return dict(objective='Tìm cách thu hút sinh viên vào buổi chiều', user_facts=['Quán ở gần khu đại học tại Thủ Đức'],
                relevant_context=[], constraints=['Ngân sách tối đa 5 triệu đồng'], unknowns=['Ưu đãi của các quán lân cận'],
                deliverables=['Phát hiện có nguồn cho kế hoạch'], search_needed=True, search_reason='Cần ví dụ công khai có nguồn',
                needs=[dict(id=i, description=d, priority='HIGH', external_required=True) for i, d in needs],
                queries=[dict(need_id=i, query=q, reason='Tìm ví dụ cho nhu cầu ' + i) for i, q in SEARCHES], limitations=[])


SNIPPETS = [
    'Nhiều quán gần trường áp dụng giờ vàng buổi chiều, mua hai ly giảm ly thứ hai hoặc tặng thêm topping. Chủ quán cho biết khách quay lại '
    'nhiều hơn khi ưu đãi chỉ kéo dài vài tiếng và được nhắc mỗi ngày trên trang của quán. ',
    'Sinh viên thường chọn quán có ổ cắm, wifi ổn định, bàn đủ rộng và không bị nhắc giờ. Giá một ly từ 25.000 đến 40.000 đồng được xem là vừa '
    'túi tiền khi ngồi học từ hai đến ba tiếng. ',
    'Quán nhỏ thường thử quảng cáo Facebook từ 50.000 đến 100.000 đồng mỗi ngày trong bán kính 2 đến 3 km, theo dõi số tin nhắn và số khách tới '
    'quán rồi mới tăng tiền. Nội dung có hình ly nước thật được tương tác nhiều hơn. ']


def fixture_search(number):
    snippet = SNIPPETS[(number - 1) % len(SNIPPETS)]
    return {'results': [{'title': f'Bài mẫu {number}-{i} về quán cà phê và sinh viên', 'url': f'https://example.com/mau/{number}/{i}',
                         'content': f'Ví dụ {i}. ' + snippet * 4} for i in range(1, 4)]}


def fixture_report(payload):
    ids = [e['id'] for e in payload.get('evidence', [])]
    needs = [n['id'] for n in payload['plan']['needs']]
    claims = ['Quán gần trường thường dùng ưu đãi ngắn trong buổi chiều để kéo khách quay lại',
              'Sinh viên ưu tiên quán có ổ cắm, wifi ổn định và chỗ ngồi học được vài tiếng',
              'Quán nhỏ thường thử quảng cáo với số tiền thấp mỗi ngày rồi mới tăng']
    findings = [dict(claim=c, kind='EXTERNAL', need_ids=[needs[i % len(needs)]], evidence_refs=[ids[i * len(ids) // 3]],
                     qualification='Nguồn là bài viết phổ thông, chưa có số liệu riêng cho Thủ Đức')
                for i, c in enumerate(claims)] if ids else []
    return dict(objective=payload['plan']['objective'], findings=findings, assumptions=[], constraints=[],
                evidence_assessments=[dict(evidence_id=i, relevance='RELEVANT', reason='Nói về quán cà phê và sinh viên', limitations=[])
                                      for i in ids],
                unknowns=[], limitations=['Chưa có số liệu riêng cho khu vực Thủ Đức'], unsupported_claims=[], completion='COMPLETE' if ids else 'PARTIAL',
                confidence='LOW', additional_research_justified=False, next_queries=[], downstream_may_proceed=True,
                handoff='Có thể dùng ưu đãi giờ chiều và nội dung về chỗ học; hiệu quả cần thử tại quán.')


COSTS = [('Ưu đãi giờ chiều - mục đích: mời sinh viên thử cà phê muối', 200, 'ly', 10000, 1),
         ('Quảng cáo Facebook quanh quán - mục đích: tiếp cận sinh viên trong 3 km', 1, 'ngày', 100000, 14),
         ('In bảng ưu đãi và tờ rơi - mục đích: nhắc khách đi ngang quán', 300, 'tờ', 2000, 1)]


def calculation(quantity, unit, price, days, percent=None):
    return dict(quantity=quantity, unit=unit, unit_price_vnd=price, discount_percent=percent, days=days)


def fixture_strategy(payload):
    ids = list(payload.get('evidence') or {})[:2]
    plan = ('Tuần 1 chạy ưu đãi giảm 10.000 đồng cho ly cà phê muối từ 14h đến 17h, tối đa 15 ly mỗi ngày, nhân viên đăng một bài lúc 11h. '
            'Tuần 2 giữ cách có nhiều khách hơn. Mỗi ngày ghi số khách buổi chiều và số ly ưu đãi.')
    return dict(target_customers_per_day=60, intent='DELIVER', message='', research_support=None, handoff=plan,
                plan=dict(objective='Tăng khách buổi chiều trong 2 tuần', constraints=['Tổng chi không vượt 5 triệu đồng'], unknowns=[],
                          options=[dict(id='O1', approach='Ưu đãi ngắn giờ chiều cho sinh viên, kết hợp bài đăng hằng ngày và quảng cáo nhỏ quanh quán',
                                        tradeoffs=['Giảm lãi trên các ly ưu đãi'], requirements=['Nhân viên ghi số khách mỗi ngày'],
                                        costs=[dict(item=row[0], necessity='RECOMMENDED', calculation=calculation(*row[1:])) for row in COSTS],
                                        evidence_refs=ids, feasibility='FEASIBLE', limitations=['Hiệu quả chưa được kiểm chứng tại quán'])]),
                decision=dict(selected_option_id='O1', rationale='Dễ làm với một nhân viên và nằm trong ngân sách', affected_decision='Cách tăng khách buổi chiều'),
                assessment=dict(sufficiency='SUFFICIENT', confidence='LOW', issues=[], refinement_justified=False, refinement_reason='',
                                termination_reason='Đã có một phương án làm được'),
                assumptions=['Sinh viên phản hồi với ưu đãi giờ chiều'], limitations=[], revision_reason='', risks=[], material_risk=False)


def fixture_risk(_):
    return dict(verdict='ACCEPTABLE_WITH_CONDITIONS', incomplete_action=None, revision=None,
                handoff='Kế hoạch nằm trong ngân sách nhưng ưu đãi làm giảm lãi mỗi ly, nên cần giới hạn số suất và theo dõi mỗi ngày.',
                issues=[dict(id='R1', category='FINANCIAL', severity='MEDIUM', likelihood='MODERATE',
                             impact='Ly ưu đãi chỉ còn lãi gộp 13.000 đồng nên khách tăng ít sẽ không bù được chi phí', affected_agent='strategy',
                             proposal_element='costs', supporting_facts=[], evidence_refs=[],
                             correction='Giữ tối đa 15 ly ưu đãi mỗi ngày và xem lại sau 5 ngày', constraints=[], blocking=False)],
                constraints=[], new_cost_items=[], missing_information=[], unsupported_claims=[], limitations=[], addressed_issue_ids=[],
                risks=[dict(level='MEDIUM', issue='Khách đến dồn vào một khung giờ có thể vượt sức phục vụ',
                            mitigation='Chia ưu đãi theo khung 14h và 16h')], material_risk=False)


def fixture_creative(_):
    text = 'Chiều nay học bài ở đâu? Ghé quán thử một ly cà phê muối từ 14h đến 17h nhé. [Tên quán], [địa chỉ].'
    return dict(action=dict(kind='DELIVER', message='', requests=[]),
                plan=dict(objective='Mời sinh viên ghé quán buổi chiều', audience='Sinh viên gần quán', communication_objective='Biết đến cà phê muối',
                          tone='Thân thiện', format='Bài đăng Facebook', constraints=[], prohibited_claims=[]),
                draft=dict(text=text, image_prompt='', placeholders=['[Tên quán]', '[địa chỉ]'],
                           claims=[dict(text='[Tên quán]', kind='PLACEHOLDER', fact_name=None, evidence_refs=[], qualification='Quán cần điền')]),
                assessment=dict(aligned=True, issues=[], unsupported_claims=[], refinement_justified=False, refinement_reason='',
                                termination_reason='Bài viết đủ để quán điền và đăng'),
                assumptions=[], unknowns=['Tên quán và địa chỉ'], limitations=[], revision_reason='', risks=[], costs=[], material_risk=False)


FIXTURES = {'CoordinatorDecisionV2': fixture_coordinator, 'ResearchPlan': fixture_plan, 'ResearchReport': fixture_report,
            'StrategyDecisionV1': fixture_strategy, 'RiskDecisionV1': fixture_risk, 'CreativeDecisionV1': fixture_creative}


class Transport:
    """Replaces providers.post: sends real requests within the caps, answers the rest from fixtures."""

    def __init__(self, caps, real_post, clock=time.monotonic):
        self.caps, self.real_post, self.clock = caps, real_post, clock
        self.real = set()        # Schema names sent for real; 'search' for Tavily.
        self.requests = self.tokens = self.searches = 0
        self.vnd = 0.0
        self.search_log, self.saved_rows, self.search_number = [], [], 0
        self.pacer = None
        self.recorded = None     # A Replay that answers what is not sent for real.
        self.stop = ''

    def _refuse(self, reason):
        self.stop = self.stop or reason
        raise ProviderError('Test cap reached', category='test_cap')

    def __call__(self, url, key, payload):
        if self.recorded and ('tavily' in url or payload['response_format']['json_schema']['name'] not in self.real):
            self.recorded.pacer = self.pacer
            return self.recorded(url, key, payload)
        if 'tavily' in url:
            return self._search(url, key, payload)
        name = payload['response_format']['json_schema']['name']
        if name not in self.real:
            if self.pacer is not None and self.pacer.history:
                self.pacer.history.pop()  # Fixtures use no tokens of the real key.
            output = FIXTURES[name](json.loads(payload['messages'][1]['content']))
            return TransportResponse({'model': 'fixture', 'choices': [
                {'finish_reason': 'stop', 'message': {'content': json.dumps(output, ensure_ascii=False)}}]}, None)
        cap = payload['max_completion_tokens']
        reserve = live_config.GroqPacer.estimate(payload, cap)
        worst = float(pricing.text_cost_usd('groq', MODEL, reserve - cap, cap)) * pricing.VND_PER_USD
        if self.stop:
            self._refuse(self.stop)
        if (self.requests >= self.caps['requests'] or self.tokens + reserve > self.caps['tokens']
                or self.vnd + worst > self.caps['vnd']):
            self._refuse('giới hạn của bài kiểm (request, token hoặc tiền)')
        self.requests += 1
        try:
            data = self.real_post(url, key, payload)
        except ProviderError as exc:
            if exc.category in HARD_STOPS:
                self.stop = exc.category
            # Groq does not say whether a failed request is billed: count the worst case against the caps.
            self.tokens += reserve
            self.vnd += worst
            raise
        usage = data.get('usage') or {}
        self.tokens += usage.get('total_tokens') or reserve
        known = pricing.text_cost_usd('groq', MODEL, usage.get('prompt_tokens'), usage.get('completion_tokens'))
        self.vnd += float(known) * pricing.VND_PER_USD if known is not None else worst
        return data

    def _search(self, url, key, payload):
        self.search_number += 1
        if 'search' not in self.real:
            rows = self.saved_rows[(self.search_number - 1) % len(self.saved_rows)] if self.saved_rows else None
            return rows or fixture_search(self.search_number)
        unit = float(pricing.search_cost_usd(1)) * pricing.VND_PER_USD
        if self.stop or self.searches >= self.caps['searches'] or self.vnd + unit > self.caps['vnd']:
            self._refuse('giới hạn của bài kiểm (tìm kiếm)')
        self.searches += 1
        self.vnd += unit
        entry = {'query': payload['query'], 'ok': False, 'rows': 0, 'urls': []}
        self.search_log.append(entry)
        data = self.real_post(url, key, payload)
        rows = [r for r in data.get('results') or [] if isinstance(r, dict)]
        entry.update(ok=bool(rows), rows=len(rows), urls=[r.get('url') for r in rows])
        self.saved_rows.append(data)
        return data


class Replay:
    """Replaces providers.post: recorded real answers in order, then fixtures. Never sends anything."""

    def __init__(self, trace):
        self.answers, self.rows, self.log, self.pacer = {}, {}, [], None
        self.query = trace['query']
        records = (trace.get('telemetry') or {}).get('provider_records', [])
        # The limit Groq reported in the real run; without it the pacer would assume a much lower one.
        limits = [(r.get('rate_limit_headers') or {}).get('x-ratelimit-limit-tokens') for r in records]
        limit = next((n for n in limits if n), None)
        self.headers = {'x-ratelimit-limit-tokens': str(limit)} if limit else None
        for record in records:
            if record.get('response_model') in (None, 'fixture') or record['schema'] not in FIXTURES:
                continue
            raw = record.get('model_output') or record.get('raw_decision') or record.get('raw_coordinator_decision')
            if raw is None and record['outcome'] == 'valid' and record['schema'] == 'ResearchPlan':
                raw = (trace.get('research_plans') or [None])[-1]
            if raw is None and record['outcome'] == 'valid' and record['schema'] == 'ResearchReport':
                raw = next((r['research'] for r in (trace.get('results') or {}).values() if r.get('research')), None)
            if raw is None:
                self.log.append({'schema': record['schema'], 'before': record['outcome'], 'now': 'không lưu câu trả lời gốc', 'why': ''})
            else:
                self.answers.setdefault(record['schema'], []).append((record['outcome'], raw))
        for row in (trace.get('research_evidence') or {}).values():
            self.rows.setdefault(row.get('query') or '', []).append(
                {'title': row['title'], 'url': row['url'], 'content': row['excerpt']})
        self.sent, self.searches = [], 0

    def __call__(self, url, key, payload):
        if 'tavily' in url:
            self.searches += 1
            rows = self.rows.get(payload['query'])
            return {'results': rows} if rows else fixture_search(self.searches)
        name = payload['response_format']['json_schema']['name']
        if self.pacer is not None and self.pacer.history:
            self.pacer.history.pop()  # Nothing is sent, so nothing counts against the key's limit.
        queue = self.answers.get(name) or []
        before, output = queue.pop(0) if queue else (None, FIXTURES[name](json.loads(payload['messages'][1]['content'])))
        self.sent.append((name, before))
        return TransportResponse({'model': 'replay' if before else 'fixture', 'choices': [
            {'finish_reason': 'stop', 'message': {'content': json.dumps(output, ensure_ascii=False)}}]}, self.headers)


def check_replay(folders, folder):
    """Each recorded turn runs through the Engine; every real answer reports its verdict then and now."""
    replays = []
    for source in folders:
        for path in sorted(Path(source).expanduser().rglob('trace-*.json')):
            trace = json.loads(path.read_text(encoding='utf-8'))
            if trace.get('history'):
                continue  # A follow-up turn needs its first turn.
            transport = providers.post = Replay(trace)
            if not transport.answers:
                continue
            failed = []
            for number in range(1, 7):
                state = run_turn(transport, folder, query=transport.query)
                rows = [r for r in state.telemetry['provider_records'] if r['schema'] in FIXTURES]
                for (name, before), row in zip(transport.sent, rows):
                    if before:
                        errors = (row.get('validation') or {}).get('errors') or []
                        transport.log.append({'schema': name, 'before': before, 'now': row['outcome'],
                                              'why': '; '.join(e.get('repair_instruction') or str(e.get('path')) for e in errors),
                                              'changes': row.get('output_changes') or []})
                transport.sent = []
                (folder / f'trace-replay-{len(replays) + 1}-{number}.json').write_text(state.model_dump_json(indent=1), encoding='utf-8')
                failed += failed_agents(state)
                if not any(transport.answers.values()):
                    break  # Every recorded answer has been used.
            replays.append({'source': path.parent.name + '/' + path.name, 'outcome': state.outcome, 'agent_failed': failed,
                            'finished': finished_agents(state), 'answers': transport.log})
            print(f"{replays[-1]['source']}: {len(transport.log)} câu trả lời thật · {state.outcome}")
    return replays


def load_env(path):
    """KEY=VALUE lines, never executed; a variable that is already set wins (same as run_live.sh)."""
    for line in Path(path).expanduser().read_text(encoding='utf-8').splitlines():
        match = re.match(r'\s*(?:export\s+)?([A-Za-z_]\w*)\s*=\s*(.*?)\s*$', line)
        if not match or line.lstrip().startswith('#'):
            continue
        name, value = match.groups()
        quoted = re.fullmatch(r'"(.*)"|\'(.*)\'', value)
        value = next(g for g in quoted.groups() if g is not None) if quoted else re.sub(r'\s#.*$', '', value).strip()
        os.environ.setdefault(name, value)


def run_turn(transport, folder, previous=None, query=MESSAGE):
    provider, _, kwargs = live_config.app_live_setup(
        on_wait=lambda seconds: print(f'  chờ hạn mức Groq khoảng {seconds} giây') if seconds % 15 == 0 else None)
    transport.pacer = provider.pacer
    return Engine(provider, artifact_dir=folder, coordinator_prompt='supervisor-v2', **kwargs).run(query, previous)


def request_rows(state, only=None):
    rows = []
    for record in (state.telemetry or {}).get('provider_records', []):
        if only is not None and record['schema'] not in only:
            continue
        usage, diagnostic = record.get('usage') or {}, record.get('diagnostic') or {}
        cost = pricing.text_cost_usd('groq', MODEL, usage.get('prompt_tokens'), usage.get('completion_tokens'))
        rows.append({'agent': AGENT_OF.get(record['schema'], '?'), 'schema': record['schema'], 'phase': record['phase'],
                     'mode': record.get('schema_mode'), 'outcome': record['outcome'],
                     'problem': diagnostic or (record.get('validation') if record['outcome'] != 'valid' else None),
                     'generation_failure': record.get('generation_failure'),
                     'finish_reason': record.get('finish_reason'), 'completion_cap': record.get('completion_cap'),
                     'tokens_in': usage.get('prompt_tokens'), 'tokens_out': usage.get('completion_tokens'),
                     'latency_ms': record.get('latency_ms'), 'wait_ms': record.get('pacing_wait_ms'),
                     'limit_tokens': (record.get('rate_limit_headers') or {}).get('x-ratelimit-limit-tokens'),
                     'cost_vnd': pricing.usd_to_vnd(cost) if cost is not None else None,
                     'output_changes': record.get('output_changes') or []})
    return rows


def accepted_output(state, name):
    record = next((r for r in reversed((state.telemetry or {}).get('provider_records', []))
                   if r['schema'] == name and r['outcome'] == 'valid'), None)
    if record is None:
        return None
    if name == 'ResearchPlan':
        return state.research_plans[-1].model_dump(mode='json') if state.research_plans else None
    if name == 'ResearchReport':
        result = next((r for r in state.results.values() if r.research), None)
        return result.research.model_dump(mode='json') if result else None
    return record.get('raw_coordinator_decision') or record.get('raw_decision')


def failed_agents(state):
    return [e.agent for e in state.events if e.kind in ('AGENT_FAILED', 'ANALYSIS_FAILED')]


def finished_agents(state):
    """Agents whose own work reached the answer; a plan without research findings does not count as Research."""
    risk = state.results.get(Box.RISK) or state.results.get(Box.COST)
    strategy, creative = state.results.get(Box.STRATEGY), state.results.get(Box.CONTENT)
    done = [bool(state.coordinator_decision), Box.RESEARCH in state.results and not research_missing(state),
            bool(strategy and strategy.costs), bool(risk and risk.review), bool(creative and creative.text)]
    return [name for name, ok in zip(FIVE, done) if ok]


def check_agents(transport, folder, real):
    checks = []
    owner = {'CoordinatorDecisionV2': 'coordinator', 'ResearchPlan': 'research', 'ResearchReport': 'research',
             'StrategyDecisionV1': 'strategy', 'RiskDecisionV1': 'risk_cost', 'CreativeDecisionV1': 'creative'}
    for name in TARGETS:
        if transport.stop:
            checks.append({'target': name, 'ok': False, 'reason': 'Chưa gửi: ' + transport.stop, 'requests': [], 'output': None})
            continue
        # The Research report is checked with real search results; later checks reuse them.
        transport.real = ({name} | ({'search'} if name == 'ResearchReport' else set())) if real else set()
        transport.search_number = 0
        state = run_turn(transport, folder)
        (folder / f'trace-{name}.json').write_text(state.model_dump_json(indent=1), encoding='utf-8')
        rows = request_rows(state, {name})
        output = accepted_output(state, name)
        failed = failed_agents(state)
        ok = output is not None and owner[name] not in failed
        reason = '' if ok else (transport.stop or (rows[-1]['problem'] if rows and rows[-1]['problem'] else 'Kết quả không được hệ thống nhận: ' + ', '.join(failed)))
        checks.append({'target': name, 'ok': ok, 'reason': reason, 'requests': rows, 'output': output,
                       'turn_outcome': state.outcome, 'other_failed': [a for a in failed if a != owner[name]]})
        print(f"{AGENT_OF[name]} · {name}: {'ĐẠT' if ok else 'KHÔNG ĐẠT'} · {len(rows)} request")
    return checks


def recordings(folders):
    """Recorded turns whose Coordinator and Research answers can feed the second half."""
    found = []
    for path in (p for f in folders for p in sorted(Path(f).expanduser().rglob('trace-*.json'))):
        trace = json.loads(path.read_text(encoding='utf-8'))
        if not trace.get('history') and {'CoordinatorDecisionV2', 'ResearchPlan', 'ResearchReport'} <= set(Replay(trace).answers):
            found.append((path, trace))
    return found


def check_full(transport, folder, real, run=1):
    transport.real = set() if not real else set(TAIL) if transport.recorded else {*TARGETS, 'AgentResult', 'search'}
    turns, state = [], None
    for query in (transport.recorded.query if transport.recorded else MESSAGE, FOLLOW_UP):
        started = time.monotonic()
        state = run_turn(transport, folder, state, query)
        number = len(turns) + 1
        (folder / f'trace-turn-{number}.json').write_text(state.model_dump_json(indent=1), encoding='utf-8')
        rows = request_rows(state)
        turns.append({'run': run, 'turn': number, 'query': query, 'outcome': state.outcome, 'answer': state.response, 'seconds': round(time.monotonic() - started, 1),
                      'requests': rows, 'agent_failed': failed_agents(state),
                      'finished': finished_agents(state), 'vnd': sum(r['cost_vnd'] or 0 for r in rows),
                      'verdict': next((r.assessment for r in state.results.values() if r.review), ''),
                      'outputs': {n: accepted_output(state, n) for n in TARGETS}, 'evidence': state.evidence})
        print(f'Lần chạy {run} · Lượt {number}: {state.outcome} · {len(rows)} request')
        if state.outcome != 'WAITING' or transport.stop:
            break
    return turns


def plan_lines(state):
    result = state.results.get(Box.STRATEGY)
    return [(c.item, c.amount_vnd) for c in result.costs] if result else []


def same_shares(before, after):
    """True when a new budget only rescaled the old lines (same count, each share within six points)."""
    amounts = [[a or 0 for _, a in rows] for rows in (before, after)]
    if not all(sum(a) for a in amounts) or len(before) != len(after):
        return False
    old, new = ([x * 100 / sum(a) for x in a] for a in amounts)
    return all(abs(x - y) <= 6 for x, y in zip(old, new))


def check_query(transport, folder, case, real, run):
    """One conversation. The checks are facts about the answer; whether it is a good answer is for a reader."""
    transport.real = {*TARGETS, 'AgentResult', 'search'} if real else set()
    turns, state, plans, checks, done = [], None, [], [], []
    for query, budget in zip(case['messages'], case['budgets']):
        for attempt, text in enumerate((query, FOLLOW_UP)):
            started = time.monotonic()
            state = run_turn(transport, folder, state, text)
            (folder / f'trace-turn-{len(turns) + 1}.json').write_text(state.model_dump_json(indent=1), encoding='utf-8')
            rows = request_rows(state)
            turns.append({'run': run, 'turn': len(turns) + 1, 'query': text, 'outcome': state.outcome, 'answer': state.response,
                          'seconds': round(time.monotonic() - started, 1), 'requests': rows, 'agent_failed': failed_agents(state),
                          'finished': finished_agents(state), 'vnd': sum(r['cost_vnd'] or 0 for r in rows),
                          'verdict': next((r.assessment for r in state.results.values() if r.review), ''),
                          'outputs': {n: accepted_output(state, n) for n in TARGETS}, 'evidence': state.evidence})
            print(f"{case['name']} · Lượt {len(turns)}: {state.outcome} · {len(rows)} request")
            if state.outcome != 'WAITING' or case.get('waits') or transport.stop:
                break
        # An agent that finished in an earlier turn of this conversation did its work; its result is still in use.
        lines, done = plan_lines(state), [a for a in FIVE if a in done or any(a in t['finished'] for t in turns)]
        plans.append(lines)
        cap, total = state.analysis.budget_vnd if state.analysis else None, sum(a or 0 for _, a in lines)
        label = f"Tin nhắn {len(plans)}: "
        checks += [(label + 'có đủ agent mà yêu cầu cần: ' + ', '.join(case['needs']), set(case['needs']) <= set(done)),
                   (label + f'hiểu đúng ngân sách ({budget})', cap == budget)]
        if case['needs'] == ['Coordinator', 'Creative']:
            checks.append((label + 'không gọi thừa agent', not {'Strategy', 'Risk & Cost', 'Research'} & set(done)))
        if case.get('complete'):
            checks.append((label + 'không hỏi lại khi đã đủ số liệu', turns[-1]['query'] == query and state.outcome != 'WAITING'))
        answer_plan, post = state.results.get(Box.STRATEGY), state.results.get(Box.CONTENT)
        if answer_plan and state.financial and all(a is not None for _, a in lines):
            checks.append((label + f'tổng chi của hệ thống ({state.financial.known_total_vnd}) đúng bằng tổng kế hoạch',
                           state.financial.known_total_vnd == total))
        if post and post.text:
            facts = {'information': [i.model_dump(mode='json') for i in state.analysis.information]}
            clean = product_output._for_customers(post.text, plan_numbers.shop_numbers(facts), cap)
            checks.append((label + 'caption không lộ giá vốn, ngân sách hay câu tiếng Anh thừa', clean == post.text.strip()))
        checks.append((label + 'câu hỏi không ghép sai ngữ pháp', not re.search(r'thông tin về (?:chưa|không|cần)\b', state.response)))
        if case.get('no_offers'):
            strategy = state.results.get(Box.STRATEGY)
            option = {'costs': [{'item': item} for item, _ in lines]}
            checks.append((label + 'không có giảm giá, quà tặng trong kế hoạch 0 đồng', bool(strategy) and not plan_numbers.unfunded_offers(option, strategy.text)))
        checks += [(label + text, bool(re.search(pattern, state.response))) for text, pattern in case.get('expects', [])]
        if budget is not None and lines:
            checks.append((label + f'tổng {total} không vượt ngân sách', total <= budget))
        if case.get('mentions'):
            checks.append((label + 'nhắc đúng chi tiết riêng của yêu cầu', bool(re.search(case['mentions'], state.response, re.IGNORECASE))))
        if case.get('avoid'):
            banned = [item for item, _ in lines if re.search(case['avoid'], item, re.IGNORECASE)]
            checks.append((label + 'không chi vào thứ người dùng cấm' + (': ' + '; '.join(banned) if banned else ''), bool(lines) and not banned))
        if case.get('waits'):
            checks.append((label + 'dừng lại hỏi số liệu còn thiếu', state.outcome == 'WAITING'))
        if transport.stop:
            break
    if len(plans) == 2:
        checks.append(('Đổi ngân sách không chỉ nhân lại cùng tỉ lệ', bool(plans[0] and plans[1]) and not same_shares(*plans)))
    return turns, {'name': case['name'], 'checks': checks, 'plans': plans, 'stopped': transport.stop or len(plans) < len(case['messages'])}


def network_failure(turns):
    """The conversation lost an agent to the connection, not to an answer."""
    return any(t['agent_failed'] for t in turns) and any(
        ((r['problem'] or {}).get('category') == 'network') for t in turns for r in t['requests'] if r['outcome'] == 'provider_error')


def check_access(transport):
    """Whether this key may use the model. Not an agent request; the answer text is not kept."""
    provider, _, _ = live_config.app_live_setup()
    body = {'model': MODEL, 'messages': [{'role': 'user', 'content': 'Trả lời đúng một chữ: có'}], 'max_completion_tokens': 200}
    try:
        data = transport.real_post(provider.base_url + '/chat/completions', provider.key, body)
    except ProviderError as exc:
        return {'model': MODEL, 'ok': False, 'http_status': exc.status, 'category': exc.category, 'code': getattr(exc, 'model_blocked', '')}
    usage = data.get('usage') or {}
    cost = pricing.text_cost_usd('groq', MODEL, usage.get('prompt_tokens'), usage.get('completion_tokens'))
    transport.requests, transport.tokens = 1, usage.get('total_tokens') or 0
    transport.vnd = float(cost) * pricing.VND_PER_USD if cost is not None else 50.0
    return {'model': MODEL, 'ok': True, 'http_status': 200, 'category': '', 'code': ''}


def run_summary(turns):
    """One row per full run, judged by its last turn."""
    rows = []
    for number in sorted({t['run'] for t in turns}):
        own = [t for t in turns if t['run'] == number]
        rows.append({'run': number, 'five': own[-1]['finished'] == FIVE, 'finished': own[-1]['finished'], 'outcome': own[-1]['outcome'],
                     'verdict': own[-1]['verdict'], 'turns': len(own), 'requests': sum(len(t['requests']) for t in own),
                     'seconds': round(sum(t['seconds'] for t in own), 1), 'text_vnd': round(sum(t['vnd'] for t in own))})
    return rows


def cell(value):
    return '-' if value is None else str(value)


def table(rows):
    lines = ['| Agent | Bước | Lần | Kiểu JSON | Kết quả | Dừng vì | Trần ra | Token vào | Token ra | Gọi (s) | Chờ (s) | Giá (đ) |',
             '|---|---|---|---|---|---|---|---|---|---|---|---|']
    for r in rows:
        seconds = ['-' if r[k] is None else f'{r[k] / 1000:.1f}' for k in ('latency_ms', 'wait_ms')]
        lines.append('| ' + ' | '.join(map(cell, [r['agent'], r['schema'], r['phase'], r['mode'], r['outcome'], r['finish_reason'],
                                                  r['completion_cap'], r['tokens_in'], r['tokens_out'], *seconds, r['cost_vnd']])) + ' |')
    return lines


def as_json(value):
    return ['```json', json.dumps(value, ensure_ascii=False, indent=1), '```']


def report(result):
    lines = [f"# Kết quả {result['mode']}", '', 'Mô hình: ' + result.get('model', MODEL), '',
             f"Tổng: {result['requests']} request chữ, {result['tokens']} token, {result['searches']} lượt tìm, "
             f"khoảng {round(result['vnd'])} đ theo giá niêm yết. Request lỗi được tính ở mức cao nhất vì không biết có bị trừ tiền không.", '']
    if result['stop']:
        lines += ['Dừng sớm: ' + str(result['stop']), '']
    if result.get('runs'):
        lines += [f"Đủ 5 agent: {sum(r['five'] for r in result['runs'])}/{result['runs_asked']} lượt chạy", '',
                  '| Lượt chạy | Đủ 5 agent | Kết quả | Kết luận rủi ro | Request | Giây | Tiền chữ (đ) | Agent xong |', '|---|---|---|---|---|---|---|---|']
        lines += [f"| {r['run']} | {'CÓ' if r['five'] else 'KHÔNG'} | {r['outcome']} | {r['verdict'] or '-'} | {r['requests']} | {r['seconds']} | "
                  f"{r['text_vnd']} | {', '.join(r['finished']) or '-'} |" for r in result['runs']] + ['']
    if result.get('access'):
        a = result['access']
        lines += [f"Quyền dùng {a['model']}: {'CÓ' if a['ok'] else 'KHÔNG'} (HTTP {a['http_status']} {a['category']} {a['code']})".rstrip(), '']
    for query in result.get('queries', []):
        lines += [f"## Yêu cầu: {query['name']}", '', '| Kiểm tra | Kết quả |', '|---|---|']
        lines += [f"| {text} | {'ĐẠT' if ok else 'KHÔNG ĐẠT'} |" for text, ok in query['checks']] + ['']
        for number, plan in enumerate(query['plans'], 1):
            total = sum(a or 0 for _, a in plan)
            lines += [f'Khoản chi sau tin nhắn {number}:'] + [
                f"- {item}: {'chưa rõ' if a is None else a} đ" + (f' ({a * 100 / total:.0f}%)' if a and total else '') for item, a in plan] + [''] if plan else []
    for lost in result.get('network_retries', []):
        lines += [f"Mất kết nối ở '{lost['name']}': lần đầu {len(lost['turns'])} lượt, {sum(t['vnd'] for t in lost['turns'])} đ, đã chạy lại một lần. Vết lần đầu vẫn được giữ.", '']
    for replay in result.get('replays', []):
        lines += [f"## {replay['source']}: {replay['outcome']}", '', 'Agent xong: ' + ', '.join(replay['finished'])
                  + '. Agent lỗi: ' + (', '.join(replay['agent_failed']) or 'không có') + '.', '', '| Bước | Lúc chạy thật | Bây giờ | Lý do |', '|---|---|---|---|']
        lines += [f"| {a['schema']} | {a['before']} | {a['now']} | {a['why'] or '-'} |" for a in replay['answers']] + ['']
        lines += [f"- {a['schema']} đã chỉnh: " + '; '.join(a['changes']) for a in replay['answers'] if a.get('changes')] + ['']
    for check in result.get('checks', []):
        lines += [f"## {AGENT_OF[check['target']]} · {check['target']}: {'ĐẠT' if check['ok'] else 'KHÔNG ĐẠT'}", '']
        if check['reason']:
            lines += ['Lý do: ' + (check['reason'] if isinstance(check['reason'], str) else json.dumps(check['reason'], ensure_ascii=False)), '']
        lines += table(check['requests']) + ['']
        lines += ['Hệ thống đã chỉnh: ' + '; '.join(c for r in check['requests'] for c in r['output_changes']), ''] if any(
            r['output_changes'] for r in check['requests']) else []
        lines += [f"JSON dở dang ({r['phase']}): " + json.dumps(r['generation_failure']) for r in check['requests'] if r['generation_failure']]
        lines += ['', *as_json(check['output']), ''] if check['output'] else ['']
    for turn in result.get('turns', []):
        lines += [f"## Lần chạy {turn['run']} · Lượt {turn['turn']}: {turn['outcome']} · {turn['seconds']} giây", '',
                  'Người dùng: ' + ' '.join(turn['query'].split()), '',
                  'Agent có kết quả được nhận: ' + (', '.join(turn['finished']) or 'không có'), '',
                  *table(turn['requests']), '', '### Câu trả lời người dùng thấy', '', turn['answer'], '']
        for name, output in turn['outputs'].items():
            if output:
                lines += [f'### {AGENT_OF[name]} · {name}', '', *as_json(output), '']
        for row in turn['requests']:
            if row['problem'] or row['output_changes']:
                lines += [f"- {row['schema']} ({row['phase']}): " + json.dumps({'lỗi': row['problem'], 'đã chỉnh': row['output_changes']}, ensure_ascii=False)]
        lines.append('')
    if result['search_log']:
        lines += ['## Tìm kiếm', ''] + [f"- {'có kết quả' if s['ok'] else 'KHÔNG có kết quả'}: {s['query']} ({s['rows']} nguồn) {' '.join(s['urls'])}"
                                       for s in result['search_log']] + ['']
    return '\n'.join(lines)


def main(argv=None, real_post=None):
    global MODEL
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('mode', choices=list(CAPS))
    parser.add_argument('--output', required=True, help='new folder for the results')
    parser.add_argument('--env-file')
    parser.add_argument('--runs', type=int, choices=range(1, 6), default=1, help='number of full or tail runs')
    parser.add_argument('--from', dest='sources', nargs='+', default=[], help='earlier result folders for replay and tail')
    parser.add_argument('--model', choices=list(MODELS), default=MODEL, help='Groq model for this command')
    parser.add_argument('--only', type=int, nargs='+', choices=range(1, len(QUERIES) + 1), default=[], help='queries: run only these requests')
    parser.add_argument('--ledger-max', type=int, default=LEDGER_VND, help=f'cost cap in VND of the ledger file, at most {LEDGER_MAX_VND}')
    parser.add_argument('--ledger', help='file that adds up the cost of several paid commands')
    parser.add_argument('--confirm-paid', action='store_true', help='required for modes that call the real APIs')
    args = parser.parse_args(argv)
    real = args.mode not in ('dry', 'replay')
    if (args.mode in ('replay', 'tail')) != bool(args.sources) or args.runs > 1 and args.mode not in ('full', 'tail'):
        parser.error('--from chỉ dùng với replay và tail, --runs chỉ dùng với full và tail')
    if args.only and args.mode != 'queries' or not 0 < args.ledger_max <= LEDGER_MAX_VND:
        parser.error(f'--only chỉ dùng với queries, --ledger-max tối đa {LEDGER_MAX_VND}')
    MODEL = args.model
    scale = MODELS[MODEL]
    caps = {**CAPS[args.mode], 'vnd': CAPS[args.mode]['vnd'] * scale['vnd'], 'tokens': CAPS[args.mode]['tokens'] * scale['tokens']}
    run_vnd = RUN_VND * scale['vnd']
    cases = [(n, c) for n, c in enumerate(QUERIES, 1) if not args.only or n in args.only]
    folder = Path(args.output).resolve()
    if folder.exists():
        parser.error('Thư mục kết quả đã tồn tại')
    if real and not args.confirm_paid:
        parser.error('Chế độ này gọi API có tính phí; thêm --confirm-paid')
    ledger = json.loads(Path(args.ledger).read_text(encoding='utf-8')) if args.ledger and Path(args.ledger).exists() else []
    budget = TOTAL_VND * scale['vnd']
    if args.ledger:
        budget = min(budget, args.ledger_max - sum(e['vnd'] for e in ledger))
    if real and args.mode != 'access' and args.ledger and (budget < min(run_vnd, caps['vnd'])
                                 or args.mode == 'tail' and sum(e['mode'] == 'tail' for e in ledger) >= LEDGER_TAILS):
        print('Không chạy: sổ chi phí đã hết trần tiền hoặc hết số lần thử')
        return 2
    sources = recordings(args.sources) if args.mode == 'tail' else []
    if args.mode == 'tail' and not sources:
        parser.error('Không có lượt nào đủ câu trả lời Coordinator và Research để dùng lại')
    if args.env_file:
        load_env(args.env_file)
    os.environ.update(LLM_PROVIDER='groq', GROQ_MODEL=MODEL, IMAGE_PROVIDER='none')
    names = ('GROQ_API_KEY', 'TAVILY_API_KEY')
    if real:
        missing = [n for n in names if not os.environ.get(n, '').strip()]
        print('; '.join(n + ': ' + ('TRỐNG' if n in missing else 'CÓ') for n in names))
        if missing:
            return 2
    else:
        os.environ.update({n: 'offline-fixture' for n in names})
    folder.mkdir(parents=True)
    original = providers.post
    def new_transport(number, left):
        made = Transport({**caps, 'vnd': min(caps['vnd'], left)}, real_post or original)
        made.recorded = Replay(sources[(number - 1) % len(sources)][1]) if sources else None
        return made
    transport = new_transport(1, budget)
    result = {'mode': args.mode, 'model': MODEL, 'caps': caps, 'runs_asked': args.runs}
    spent = [transport]
    providers.post = transport
    try:
        if args.mode == 'replay':
            result['replays'] = check_replay(args.sources, folder)
        if args.mode in ('dry', 'agents'):
            result['checks'] = check_agents(transport, folder, real)
        if args.mode in ('dry', 'full', 'tail'):
            result['turns'] = []
            for number in range(1, args.runs + 1):
                if number > 1:
                    # A failed run does not cancel the next one, unless the key itself has a problem.
                    left = budget - sum(t.vnd for t in spent)
                    if transport.stop in HARD_STOPS or left < min(run_vnd, caps['vnd']):
                        print(f'Không chạy lượt {number}: ' + (transport.stop if transport.stop in HARD_STOPS else 'sắp hết trần chi phí'))
                        break
                    transport = providers.post = new_transport(number, left)
                    spent.append(transport)
                target = folder / f'run-{number}' if args.runs > 1 else folder
                target.mkdir(exist_ok=True)
                result['turns'] += check_full(transport, target, real, number)
            result['runs'] = run_summary(result['turns'])
        if args.mode == 'access':
            result['access'] = check_access(transport)
        if args.mode == 'queries':
            result['turns'], result['queries'] = [], []
            for number, case in cases:
                if number != cases[0][0]:
                    left = budget - sum(t.vnd for t in spent)
                    if transport.stop in HARD_STOPS or left < run_vnd:
                        print(f"Không chạy '{case['name']}': " + (transport.stop if transport.stop in HARD_STOPS else 'sắp hết trần chi phí'))
                        break
                    transport = providers.post = new_transport(number, left)
                    spent.append(transport)
                target = folder / f'query-{number}'
                target.mkdir()
                turns, checked = check_query(transport, target, case, real, number)
                left = budget - sum(t.vnd for t in spent)
                if network_failure(turns) and left >= run_vnd and transport.stop not in HARD_STOPS:
                    # Once only, and both attempts stay in the report.
                    print(f"{case['name']}: mất kết nối, chờ {NETWORK_PAUSE} giây rồi chạy lại một lần")
                    result.setdefault('network_retries', []).append({'name': case['name'], 'turns': turns, 'checks': checked})
                    time.sleep(NETWORK_PAUSE)
                    transport = providers.post = new_transport(number, left)
                    spent.append(transport)
                    target = folder / f'query-{number}-retry'
                    target.mkdir()
                    turns, checked = check_query(transport, target, case, real, number)
                result['turns'] += turns
                result['queries'].append(checked)
    finally:
        providers.post = original
        result.update({k: sum(getattr(t, k) for t in spent) for k in ('requests', 'tokens', 'searches')},
                      vnd=round(sum(t.vnd for t in spent), 1), stop='; '.join(dict.fromkeys(t.stop for t in spent if t.stop)),
                      search_log=[row for t in spent for row in t.search_log])
        if args.ledger and real:
            ledger.append({'mode': args.mode, 'model': MODEL, 'output': folder.name, 'requests': result['requests'], 'vnd': result['vnd']})
            Path(args.ledger).write_text(json.dumps(ledger, ensure_ascii=False, indent=1), encoding='utf-8')
            result['ledger_vnd'] = round(sum(e['vnd'] for e in ledger), 1)
        (folder / 'results.json').write_text(json.dumps(result, ensure_ascii=False, indent=1), encoding='utf-8')
        (folder / 'REPORT_DATA.md').write_text(report(result), encoding='utf-8')
    keys = [v for k, v in os.environ.items() if k.endswith('_API_KEY') and len(v) >= 8] if real else []
    leaked = any(k in p.read_text(encoding='utf-8', errors='ignore') for p in folder.rglob('*') if p.is_file() for k in keys)
    print('Quét key trong kết quả: ' + ('NOT CLEAN' if leaked else 'CLEAN'))
    print(f"Tổng: {result['requests']} request, {result['tokens']} token, {result['searches']} lượt tìm, khoảng {round(result['vnd'])} đ")
    if 'ledger_vnd' in result:
        print(f"Sổ chi phí: {round(result['ledger_vnd'])}/{args.ledger_max} đ")
    if result.get('runs'):
        print(f"Đủ 5 agent: {sum(r['five'] for r in result['runs'])}/{args.runs} lượt chạy")
    if 'access' in result:
        print(f"Quyền dùng {MODEL}: " + ('CÓ' if result['access']['ok'] else f"KHÔNG ({result['access']['http_status']} {result['access']['category']} {result['access']['code']})"))
    if 'queries' in result:
        print(f"Đạt mọi kiểm tra: {sum(all(ok for _, ok in q['checks']) and not q['stopped'] for q in result['queries'])}/{len(cases)} yêu cầu")
    print('Kết quả: ' + str(folder / 'REPORT_DATA.md'))
    good = (all(c['ok'] for c in result.get('checks', [])) and all(s['ok'] for s in result['search_log'])
            and all(not t['agent_failed'] for t in result.get('turns', [])) and not result['stop'] and not leaked
            and all(r['five'] for r in result.get('runs', [])) and len(result.get('runs', [0] * args.runs)) == args.runs
            and (args.mode != 'queries' or len(result['queries']) == len(cases)
                 and all(ok and not q['stopped'] for q in result['queries'] for _, ok in q['checks']))
            and (args.mode != 'access' or result['access']['ok'])
            and (args.mode != 'replay' or bool(result['replays']) and all(not r['agent_failed'] for r in result['replays'])))
    return 0 if good else 1


if __name__ == '__main__':
    raise SystemExit(main())
