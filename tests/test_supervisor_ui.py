"""Supervisor product UI over the same presentation code; offline Mock only."""
from pathlib import Path
import pytest

pytest.importorskip('streamlit')
from streamlit.testing.v1 import AppTest
from marketing_team.models import Box

ROOT=Path(__file__).resolve().parents[1]
ANSWER='Giá vốn 12.000 đ/ly, giá bán 35.000 đ/ly, buổi chiều hiện có khoảng 40 khách.'


def test_supervisor_ui_review_artifact_trace_and_followup():
    app=AppTest.from_file(str(ROOT/'app_supervisor.py'),default_timeout=30).run()
    assert not app.exception
    app.chat_input[0].set_value('Lập kế hoạch marketing ngân sách 5 triệu và tạo poster').run()
    assert not app.exception
    waiting=app.session_state['state']
    # Product rule: a budget plan missing unit cost, price and customers asks first, without Creative.
    assert waiting.supervisor_mode and waiting.outcome=='WAITING'
    assert 1<=len(waiting.product['questions'])<=3
    assert 'creative' not in [e.agent for e in waiting.events if e.kind=='DELEGATE']
    assert len(app.get('image'))==0
    app.chat_input[0].set_value(ANSWER).run()
    assert not app.exception
    state=app.session_state['state']
    assert state.supervisor_mode and state.outcome=='COMPLETE'
    assert state.coordinator_decision and state.canonical_plan
    assert any(e.agent=='risk_cost' and e.kind=='DELEGATE' for e in state.events)
    assert not any(e.kind=='REVISION' for e in state.events)
    assert len(app.get('image'))==1
    assert {b.proto.label for b in app.get('download_button')}=={'Tải hình ảnh','Tải execution trace JSON'}
    app.chat_input[0].set_value('Đổi ngân sách còn 2 triệu và lập kế hoạch').run()
    assert not app.exception
    new=app.session_state['state']
    assert new.supervisor_mode and new.analysis.budget_vnd==2000000
    assert len(new.results[Box.STRATEGY].costs)>=3
    assert sum(c.amount_vnd for c in new.results[Box.STRATEGY].costs)==1600000


def test_caption_ui_uses_only_selected_creative():
    app=AppTest.from_file(str(ROOT/'app_supervisor.py'),default_timeout=30).run()
    app.chat_input[0].set_value('Viết caption giới thiệu cà phê').run()
    assert not app.exception
    state=app.session_state['state']
    assert state.supervisor_mode and state.outcome=='COMPLETE'
    assert [e.agent for e in state.events if e.kind=='DELEGATE']==['creative']


def test_supervisor_ui_natural_budget_zero_after_history():
    app=AppTest.from_file(str(ROOT/'app_supervisor.py'),default_timeout=30).run()
    previous_id=None
    app.chat_input[0].set_value('Lập kế hoạch marketing ngân sách 5 triệu và tạo poster').run()
    assert app.session_state['state'].outcome=='WAITING'
    for query,cap in [(ANSWER,5000000),
                      ('Đổi ngân sách còn 2 triệu và lập kế hoạch',2000000),
                      ('Lập kế hoạch marketing ngân sách 0 đồng',0)]:
        app.chat_input[0].set_value(query).run()
        assert not app.exception
        state=app.session_state['state']
        assert state.analysis.budget_vnd==cap and state.outcome=='COMPLETE'
        assert sum(c.amount_vnd for c in state.results[Box.STRATEGY].costs)==cap*4//5
        identity=state.results[Box.RISK].review.proposal_id
        assert identity!=previous_id
        previous_id=identity
        assert any(b.proto.label=='Tải execution trace JSON' for b in app.get('download_button'))


def test_exact_human_acceptance_budget_and_new_conversation(monkeypatch):
    import marketing_team.engine as engine_module
    from marketing_team.review import proposal_identity
    downstream=[]
    original=engine_module.mock_result
    def observe(agent, boxes, state, refs, feedback):
        downstream.append((agent,state.analysis.budget_vnd,
                           {i.name:i.value for i in state.analysis.information if i.origin=='USER'}))
        return original(agent,boxes,state,refs,feedback)
    monkeypatch.setattr(engine_module,'mock_result',observe)
    query=('Tôi đang kinh doanh một quán cà phê tại Thủ Đức, TP.HCM.\n\n'
           'Mục tiêu: Tăng lượng khách đến quán vào buổi chiều.\n\n'
           'Thời gian: 2 tuần.\n\n'
           'Ngân sách marketing tối đa: 5.000.000 VNĐ.\n\n'
           'Hãy xây dựng kế hoạch marketing và phân bổ ngân sách phù hợp.')
    app=AppTest.from_file(str(ROOT/'app_supervisor.py'),default_timeout=30).run()
    app.radio[0].set_value('Mock (không API)').run()
    app.button(key='new_session').click().run()
    assert app.session_state['state'] is None and app.session_state['messages']==[]
    app.chat_input[0].set_value(query).run()
    assert not app.exception
    first=app.session_state['state']
    assert first.query==query and first.history==[]
    assert first.supervisor_mode and first.mode=='mock' and first.outcome=='WAITING'
    app.chat_input[0].set_value(ANSWER).run()
    assert not app.exception
    state=app.session_state['state']
    assert state.query==ANSWER and state.product['original_query']==query
    assert state.supervisor_mode and state.mode=='mock' and state.outcome=='COMPLETE'
    assert state.analysis.budget_vnd==5000000
    assert state.coordinator_decision['budget_vnd']==5000000
    assert state.canonical_plan['budget_vnd']==5000000
    assert {e.agent for e in state.events if e.kind=='DELEGATE'}=={'strategy','risk_cost'}
    assert first.session_id==state.session_id
    assert sum(c.amount_vnd for c in state.results[Box.STRATEGY].costs)==4000000
    assert any(b.proto.label=='Tải execution trace JSON' for b in app.get('download_button'))
    for text,cap in [('Ngân sách marketing của tôi giảm xuống còn 2.000.000 VNĐ. Hãy cập nhật lại kế hoạch, giữ nguyên mục tiêu ban đầu.',2000000),
                     ('Ngân sách marketing của tôi giảm xuống còn 0 đồng. Hãy cập nhật lại kế hoạch, giữ nguyên mục tiêu ban đầu.',0)]:
        app.chat_input[0].set_value(text).run()
        assert not app.exception
        current=app.session_state['state']
        assert current.analysis.budget_vnd==cap and current.outcome=='COMPLETE'
        assert current.coordinator_decision['budget_vnd']==current.canonical_plan['budget_vnd']==cap
        assert sum(c.amount_vnd for c in current.results[Box.STRATEGY].costs)==cap*4//5
        assert current.results[Box.RISK].review.proposal_id==proposal_identity(current.results[Box.STRATEGY])
        assert current.results[Box.RISK].review.proposal_id!=state.results[Box.RISK].review.proposal_id
        state=current
    for cap in (5000000,2000000,0):
        for agent in ('strategy','risk_cost'):
            seen=[facts for name,budget,facts in downstream if name==agent and budget==cap]
            assert seen
            assert all(facts['Mục tiêu']=='Tăng lượng khách đến quán vào buổi chiều.' and facts['Thời gian']=='2 tuần.' for facts in seen)
    app.button(key='new_session').click().run()
    assert app.session_state['state'] is None and app.session_state['messages']==[]
    app.chat_input[0].set_value('Thời gian: 2 tuần. Hãy lập kế hoạch marketing sơ bộ.').run()
    assert not app.exception
    fresh=app.session_state['state']
    assert fresh.history==[] and fresh.analysis.budget_vnd is None
    assert fresh.session_id!=state.session_id
