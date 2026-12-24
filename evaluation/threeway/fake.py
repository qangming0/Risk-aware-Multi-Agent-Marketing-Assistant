"""Fixed fake answers for `run sim`. They exercise every path; they are not evidence about any setup."""
import copy
import json
import re

from marketing_team.providers import TransportResponse
from scripts import live_agent_check as live

LINES = {'T1': [('Quảng cáo Facebook', 1, 'ngày', 120000, 14), ('In tờ rơi', 800, 'tờ', 1500, 1), ('Standee trước quán', 2, 'cái', 350000, 1)],
         'T2': [('Standee', 2, 'cái', 350000, 1), ('Chụp ảnh món', 1, 'gói', None, 1), ('Tự đăng bài', 1, 'bài', 0, 14)],
         'T3': [('Tự đăng bài mỗi sáng', 1, 'bài', 0, 14), ('Mời khách quen giới thiệu bạn', 1, 'việc', 0, 14), ('Bảng viết tay', 1, 'cái', 0, 1)],
         'T4': [('KOL nhỏ', 2, 'người', 1500000, 1), ('Quảng cáo Facebook', 1, 'ngày', 120000, 14), ('Tự quay video', 1, 'việc', 0, 1)],
         'T6': [('Thử bảng thông báo buổi tối', 1, 'gói', 500000, 1), ('Tự nhắn khách quen', 1, 'việc', 0, 1), ('Quảng cáo thử', 5, 'ngày', 100000, 1)],
         'T7': [('Quảng cáo món bạc xỉu', 1, 'ngày', 70000, 21), ('In bảng món', 2, 'cái', 200000, 1), ('Tự đăng bài', 1, 'bài', 0, 21)],
         'T8': [('Tuần 1: quảng cáo Facebook', 1, 'ngày', 120000, 7), ('Tuần 1: standee', 2, 'cái', 350000, 1), ('Tuần 2-3: tờ rơi', 600, 'tờ', 1500, 1)]}
MARGIN = 'Không nên giảm 25%: lãi gộp chỉ còn 40% giá bán. Mức giảm tối đa là khoảng 18%.'


class Fake:
    """Replaces providers.post. The first review of cases 1 and 7 asks for a revision; the next one accepts."""

    def __init__(self, transport, case):
        self.transport, self.case, self.reviews = transport, case, 0

    def __call__(self, url, key, payload):
        if self.transport.pacer is not None and self.transport.pacer.history:
            self.transport.pacer.history.pop()
        name = payload['response_format']['json_schema']['name']
        body = json.loads(payload['messages'][1]['content'])
        output = getattr(self, name)(body)
        return TransportResponse({'model': 'fake', 'choices': [
            {'finish_reason': 'stop', 'message': {'content': json.dumps(output, ensure_ascii=False)}}]}, None)

    def CoordinatorDecisionV2(self, body):
        out = copy.deepcopy(live.fixture_coordinator(body))
        out.update(goal=self.case['title'], constraints=[], facts=[], budget_vnd=(body.get('user_context') or {}).get('budget_vnd'))
        for name, pattern in (('Giá vốn mỗi ly', r'[Gg]iá vốn mỗi ly ([\d.]+ đồng)'), ('Giá bán mỗi ly', r'giá bán ([\d.]+ đồng)')):
            found = re.search(pattern, body['query'])
            if found:
                out['facts'].append(dict(name=name, value=found[1]))
        kinds = ('review',) if self.case['id'] == 'T5' else ('strategy', 'review', 'content') if self.case['id'] == 'T8' else ('strategy', 'review')
        out['tasks'] = [t for t in out['tasks'] if t['task'] in kinds]
        for task in out['tasks']:
            task['needs_evidence'] = False
        if kinds == ('review',):
            out['tasks'][0]['input_source'] = 'user_proposal'
        return out

    def StrategyDecisionV1(self, body):
        out = copy.deepcopy(live.fixture_strategy({**body, 'evidence': {}}))
        rows = LINES.get(self.case['id'], live.COSTS)
        out['plan']['options'][0]['costs'] = [dict(item=r[0] + ' - mục đích: thử', necessity='RECOMMENDED',
                                                   calculation=live.calculation(*r[1:])) for r in rows]
        plan = 'Đã bớt việc theo góp ý.' if body.get('revision_context') else 'Làm từng tuần và ghi số khách mỗi ngày.'
        out['handoff'] = out['plan']['options'][0]['approach'] = plan
        out['plan'].update(objective=self.case['title'], constraints=[])
        out['target_customers_per_day'] = None
        return out

    def RiskDecisionV1(self, body):
        out = copy.deepcopy(live.fixture_risk(body))
        self.reviews += 1
        out['issues'][0].update(impact='Khách tăng thêm có thể không đủ bù chi phí', correction='Theo dõi số khách mỗi ngày')
        out['handoff'] = MARGIN if self.case['id'] == 'T5' else 'Khách tăng thêm có thể không đủ bù chi phí, cần theo dõi mỗi ngày.'
        if self.case['id'] in ('T1', 'T7', 'P1') and self.reviews == 1:
            out['issues'][0].update(severity='HIGH', blocking=True, correction='Bớt việc cho vừa số nhân viên')
            out.update(verdict='REVISION_REQUIRED', revision=dict(target='strategy', issue_ids=['R1'], required_correction='Bớt việc cho vừa số nhân viên'))
        return out

    def CreativeDecisionV1(self, body):
        return live.fixture_creative(body)

    def SingleDecisionV1(self, body):
        rows = LINES.get(self.case['id'], live.COSTS)
        margin = self.case['id'] == 'T5'
        return dict(mode='ANSWER', question='', goal=self.case['title'], answer=MARGIN if margin else 'Làm từng tuần và ghi số khách mỗi ngày.',
                    options=[] if margin else [dict(id='O1', approach='Làm việc nhỏ trước', costs=[
                        dict(item=r[0] + ' - mục đích: thử', necessity='RECOMMENDED', calculation=live.calculation(*r[1:])) for r in rows])],
                    selected_option_id=None if margin else 'O1', target_customers_per_day=None, assumptions=['Khách phản hồi tốt'], unknowns=[],
                    review_text='Khách tăng thêm có thể không đủ bù chi phí.', risks=[dict(level='MEDIUM', issue='Khách đến ít hơn dự tính',
                                                                                       mitigation='Theo dõi mỗi ngày')],
                    conditions=['Ghi số khách mỗi ngày'], verdict='ACCEPTABLE_WITH_CONDITIONS',
                    captions=['Tuần 1: [Tên quán] mời bạn thử cà phê dừa nướng.', 'Quay lại [Tên quán] nhé.'] if self.case['id'] == 'T8' else [])
