"""Supervisor product UI over the same presentation code; offline Mock only."""
from pathlib import Path
import pytest

pytest.importorskip('streamlit')
from streamlit.testing.v1 import AppTest
from marketing_team.models import Box

ROOT=Path(__file__).resolve().parents[1]


def test_supervisor_ui_review_artifact_trace_and_followup():
    app=AppTest.from_file(str(ROOT/'app_supervisor.py')).run()
    assert not app.exception
    app.chat_input[0].set_value('Lập kế hoạch marketing ngân sách 5 triệu và tạo poster').run()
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
    assert new.results[Box.STRATEGY].costs[0].amount_vnd==1600000


def test_caption_ui_uses_only_selected_creative():
    app=AppTest.from_file(str(ROOT/'app_supervisor.py')).run()
    app.chat_input[0].set_value('Viết caption giới thiệu cà phê').run()
    assert not app.exception
    state=app.session_state['state']
    assert state.supervisor_mode and state.outcome=='COMPLETE'
    assert [e.agent for e in state.events if e.kind=='DELEGATE']==['creative']


def test_supervisor_ui_natural_budget_zero_after_history():
    app=AppTest.from_file(str(ROOT/'app_supervisor.py')).run()
    previous_id=None
    for query,cap in [('Lập kế hoạch marketing ngân sách 5 triệu và tạo poster',5000000),
                      ('Đổi ngân sách còn 2 triệu và lập kế hoạch',2000000),
                      ('Lập kế hoạch marketing ngân sách 0 đồng',0)]:
        app.chat_input[0].set_value(query).run()
        assert not app.exception
        state=app.session_state['state']
        assert state.analysis.budget_vnd==cap and state.outcome=='COMPLETE'
        assert state.results[Box.STRATEGY].costs[0].amount_vnd==cap*4//5
        identity=state.results[Box.RISK].review.proposal_id
        assert identity!=previous_id
        previous_id=identity
        assert any(b.proto.label=='Tải execution trace JSON' for b in app.get('download_button'))
