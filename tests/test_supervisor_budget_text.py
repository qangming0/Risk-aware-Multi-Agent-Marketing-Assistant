"""Budget literals through the real supervisor input path; no injected context."""
import pytest
from marketing_team.engine import Engine
from marketing_team.providers import MockProvider
from marketing_team.models import Box, Status
from marketing_team.review import proposal_identity


def turn(engine, text, previous=None):
    return engine.run(text, previous=previous)


def test_natural_budget_5m_2m_zero_review_identity():
    engine=Engine(MockProvider(),coordinator_prompt='supervisor-v2')
    old=None;ids=[]
    for text,cap in [('Lập kế hoạch marketing ngân sách 5 triệu và tạo poster',5000000),
                     ('Đổi ngân sách còn 2 triệu và lập kế hoạch',2000000),
                     ('Lập kế hoạch marketing ngân sách 0 đồng',0)]:
        state=turn(engine,text,old)
        assert state.analysis.budget_vnd==cap
        assert state.coordinator_decision['budget_vnd']==cap
        assert state.canonical_plan['budget_vnd']==cap
        proposal=state.results[Box.STRATEGY]
        assert sum(c.amount_vnd for c in proposal.costs)==cap*4//5
        assert state.results[Box.RISK].review.proposal_id==proposal_identity(proposal)
        assert state.outcome=='COMPLETE'
        ids.append(state.results[Box.RISK].review.proposal_id);old=state
    assert len(set(ids))==3


@pytest.mark.parametrize('followup,expect_image', [
    ('Đổi ngân sách còn 2 triệu và lập kế hoạch', False),
    ('Đổi ngân sách còn 2 triệu và tạo poster mới', True),
    ('Đổi ngân sách còn 2 triệu, giữ nguyên các yêu cầu trước', True),
    ('Đổi ngân sách còn 2 triệu, không  giữ nguyên các yêu cầu trước', False),
    ('Đổi ngân sách còn 2 triệu, không cần poster, giữ nguyên các yêu cầu khác', False),
    ('Đổi ngân sách còn 2 triệu, không tạo poster, giữ nguyên các yêu cầu khác', False),
])
def test_followup_only_generates_requested_or_explicitly_retained_image(followup, expect_image, tmp_path):
    engine=Engine(MockProvider(),coordinator_prompt='supervisor-v2',artifact_dir=tmp_path)
    first=turn(engine,'Lập kế hoạch marketing ngân sách 5 triệu và tạo poster')
    assert Box.IMAGE in first.results
    second=turn(engine,followup,first)
    assert (Box.IMAGE in second.results)==expect_image
    assert ('image' in [task['task'] for task in second.coordinator_decision['tasks']])==expect_image


def test_retaining_previous_request_keeps_image_across_followups(tmp_path):
    engine=Engine(MockProvider(),coordinator_prompt='supervisor-v2',artifact_dir=tmp_path)
    first=turn(engine,'Lập kế hoạch marketing ngân sách 5 triệu và tạo poster')
    second=turn(engine,'Đổi ngân sách còn 2 triệu, giữ nguyên các yêu cầu trước',first)
    third=turn(engine,'Giữ nguyên các yêu cầu trước',second)
    assert Box.IMAGE in second.results and Box.IMAGE in third.results
    assert Box.STRATEGY in third.results


def test_retaining_after_image_was_removed_does_not_restore_it(tmp_path):
    engine=Engine(MockProvider(),coordinator_prompt='supervisor-v2',artifact_dir=tmp_path)
    first=turn(engine,'Lập kế hoạch marketing ngân sách 5 triệu và tạo poster')
    second=turn(engine,'Đổi ngân sách còn 2 triệu và lập kế hoạch',first)
    third=turn(engine,'Giữ nguyên các yêu cầu trước',second)
    assert Box.IMAGE not in second.results and Box.IMAGE not in third.results


@pytest.mark.parametrize('text,cap',[('Lập kế hoạch ngân sách 0 triệu',0),
    ('Lập kế hoạch ngân sách 2.000.000 đồng',2000000)])
def test_explicit_budget_formats(text,cap):
    engine=Engine(MockProvider(),coordinator_prompt='supervisor-v2')
    old=turn(engine,'Lập kế hoạch ngân sách 5 triệu')
    state=turn(engine,text,old)
    assert state.analysis.budget_vnd==cap and state.outcome=='COMPLETE'


def test_followup_without_new_budget_keeps_current_not_older_value():
    engine=Engine(MockProvider(),coordinator_prompt='supervisor-v2')
    first=turn(engine,'Lập kế hoạch ngân sách 5 triệu')
    second=turn(engine,'Đổi ngân sách còn 2 triệu và lập kế hoạch',first)
    state=turn(engine,'Tiếp tục lập kế hoạch',second)
    assert state.analysis.budget_vnd==2000000
    assert state.financial.feasibility!='OVER_CAP'


def test_no_budget_is_none_not_zero():
    state=turn(Engine(MockProvider(),coordinator_prompt='supervisor-v2'),'Lập kế hoạch marketing sơ bộ')
    assert state.analysis.budget_vnd is None


@pytest.mark.parametrize('text',['Lập kế hoạch ngân sách 2 triệu hoặc 5 triệu',
    'Lập kế hoạch ngân sách 2 triệu; ngân sách 5 triệu',
    'Lập kế hoạch ngân sách từ 2 triệu đến 5 triệu',
    'Lập kế hoạch ngân sách marketing tối đa: 5.000.000 VNĐ hoặc 2.000.000 VNĐ',
    'Lập kế hoạch ngân sách marketing 5 triệu đồng hoặc 2 triệu đồng',
    'Lập kế hoạch ngân sách 5 triệu đồng hoặc 2 triệu đồng',
    'Lập kế hoạch ngân sách marketing từ 2 triệu đến 5 triệu',
    'Lập kế hoạch ngân sách marketing 2 triệu; ngân sách marketing 5 triệu',
    'Ngân sách marketing của tôi giảm xuống còn 2.000.000 VNĐ hoặc 5.000.000 VNĐ. Hãy cập nhật kế hoạch.',
    'Ngân sách marketing của tôi giảm xuống còn 2 triệu; ngân sách marketing còn 5 triệu. Hãy cập nhật kế hoạch.'])
def test_ambiguous_current_budget_never_approves_an_old_cap(text):
    engine=Engine(MockProvider(),coordinator_prompt='supervisor-v2')
    old=turn(engine,'Lập kế hoạch ngân sách 5 triệu')
    state=turn(engine,text,old)
    assert state.outcome!='COMPLETE'
    assert Box.STRATEGY not in state.results and Box.RISK not in state.results
    assert 'Vui lòng nêu một mức ngân sách duy nhất' in state.response
    assert 'API' not in state.response
    assert any(e.kind=='BUDGET_INPUT_REJECTED' for e in state.events)


@pytest.mark.parametrize('amount',['5.000.000 VNĐ','5 triệu đồng','5000000 VND'])
def test_marketing_budget_with_duration_through_engine(amount):
    text=f'Thời gian: 2 tuần.\n\nNgân sách marketing tối đa: {amount}.\n\nHãy xây dựng kế hoạch marketing.'
    state=turn(Engine(MockProvider(),coordinator_prompt='supervisor-v2'),text)
    assert state.analysis.budget_vnd==5000000
    assert state.coordinator_decision['budget_vnd']==5000000
    assert state.canonical_plan['budget_vnd']==5000000
    assert state.outcome=='COMPLETE'
    assert Box.STRATEGY in state.results and Box.RISK in state.results
    assert not any(e.kind=='BUDGET_INPUT_REJECTED' for e in state.events)


def test_campaign_duration_is_not_a_budget():
    state=turn(Engine(MockProvider(),coordinator_prompt='supervisor-v2'),
               'Thời gian: 2 tuần. Hãy lập kế hoạch marketing và phân bổ ngân sách phù hợp.')
    assert state.analysis.budget_vnd is None
    assert state.coordinator_decision['budget_vnd'] is None
    assert not any(e.kind=='BUDGET_INPUT_REJECTED' for e in state.events)


@pytest.mark.parametrize('update',[
    'Ngân sách marketing của tôi giảm xuống còn 2.000.000 VNĐ. Hãy cập nhật lại kế hoạch, giữ nguyên mục tiêu ban đầu.',
    'Giảm ngân sách còn 2 triệu. Hãy cập nhật kế hoạch.',
])
def test_current_budget_update_supersedes_history_and_retains_brief(update):
    engine=Engine(MockProvider(),coordinator_prompt='supervisor-v2')
    first=turn(engine,'Mục tiêu: Tăng khách buổi chiều.\nThời gian: 2 tuần.\nNgân sách marketing tối đa: 5.000.000 VNĐ.\nHãy lập kế hoạch marketing.')
    second=turn(engine,update,first)
    zero=turn(engine,'Ngân sách marketing của tôi giảm xuống còn 0 đồng. Hãy cập nhật kế hoạch.',second)
    identities=[]
    for state,cap in [(first,5000000),(second,2000000),(zero,0)]:
        assert state.outcome=='COMPLETE'
        assert state.analysis.budget_vnd==state.coordinator_decision['budget_vnd']==state.canonical_plan['budget_vnd']==cap
        facts={i.name:i.value for i in state.analysis.information if i.origin=='USER'}
        assert facts['Mục tiêu']=='Tăng khách buổi chiều.' and facts['Thời gian']=='2 tuần.'
        assert sum(c.amount_vnd for c in state.results[Box.STRATEGY].costs)==cap*4//5
        assert state.results[Box.RISK].review.proposal_id==proposal_identity(state.results[Box.STRATEGY])
        identities.append(state.results[Box.RISK].review.proposal_id)
    assert len(set(identities))==3
    assert second.history[0]['query']==first.query
    assert zero.history[-1]['query']==update
    unchanged=turn(engine,'Tiếp tục cập nhật kế hoạch, giữ nguyên mục tiêu ban đầu.',zero)
    assert unchanged.analysis.budget_vnd==0


def test_live_boundary_rejects_old_budget_for_explicit_current_zero(monkeypatch):
    from test_supervisor_lifecycle import Wire,decision,task
    from marketing_team.providers import GroqProvider
    wire=Wire(decision([task('strategy')],budget_vnd=5000000))
    monkeypatch.setattr('marketing_team.providers.post',wire)
    state=Engine(GroqProvider(),coordinator_prompt='supervisor-v2').run('Lập kế hoạch ngân sách 0 đồng')
    assert state.outcome=='PARTIAL' and Box.STRATEGY not in state.results
    import json
    assert json.loads(wire.requests[0]['messages'][1]['content'])['user_context']['budget_vnd']==0
    assert wire.names==['CoordinatorDecisionV2','CoordinatorDecisionV2']


def test_wrong_current_proposal_cost_never_gets_complete(monkeypatch):
    from test_supervisor_lifecycle import Wire,decision,task
    from marketing_team.providers import GroqProvider
    wire=Wire(decision([task('strategy')],budget_vnd=0),amounts=(4000000,4000000))
    monkeypatch.setattr('marketing_team.providers.post',wire)
    state=Engine(GroqProvider(),coordinator_prompt='supervisor-v2').run('Lập kế hoạch ngân sách 0 đồng')
    assert state.analysis.budget_vnd==0 and state.outcome=='PARTIAL'
    assert state.financial.feasibility=='OVER_CAP'


def test_adapter_omitted_budget_binds_current_literal_before_history():
    from marketing_team.supervisor import adapt_supervisor
    from test_supervisor_v2 import decision,task
    plan=adapt_supervisor(decision([task('strategy')]),
        {'query':'Lập kế hoạch ngân sách 0 đồng','previous_brief':{'budget_vnd':5000000}})
    assert plan.analysis.budget_vnd==0


def test_real_direct_failure_remains_failed(monkeypatch):
    from test_supervisor_lifecycle import Wire,decision
    from marketing_team.providers import GroqProvider,ProviderError
    wire=Wire(decision())
    def stub(url,key,body):
        if body['response_format']['json_schema']['name']=='AgentResult':
            raise ProviderError('Offline direct failure',category='response')
        return wire(url,key,body)
    monkeypatch.setattr('marketing_team.providers.post',stub)
    state=Engine(GroqProvider(),coordinator_prompt='supervisor-v2').run('Tư vấn một ý tưởng cà phê')
    assert state.outcome=='PARTIAL' and state.statuses[Box.DIRECT]==Status.FAILED
    assert Box.DIRECT not in state.results
