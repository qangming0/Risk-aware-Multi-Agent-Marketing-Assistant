"""UI integration checks. Run with requirements-ui.txt and requirements-dev.txt."""
from pathlib import Path

import pytest

pytest.importorskip("streamlit")
from streamlit.testing.v1 import AppTest

from marketing_team.engine import Engine
from marketing_team.models import Box
from ui.presentation import requirement_ledger, run_summary, trace_timeline

ROOT = Path(__file__).resolve().parents[1]


def workspace():
    app = AppTest.from_file(str(ROOT / "app.py")).run()
    assert not app.exception
    return app


def test_empty_workspace_and_prompt_submission():
    app = workspace()
    assert [tab.label for tab in app.tabs] == ["Yêu cầu", "Tiến trình", "Sản phẩm"]
    app.button(key="prompt_Viết nội dung").click().run()
    assert not app.exception
    assert len(app.chat_message) == 2
    assert app.session_state["state"].statuses[Box.CONTENT].value == "COMPLETED"


def test_budget_run_retains_revision_trace_and_artifact_downloads():
    app = workspace()
    app.chat_input[0].set_value("Lập kế hoạch marketing ngân sách 5 triệu và tạo poster").run()
    assert not app.exception
    state = app.session_state["state"]
    assert state.outcome == "COMPLETE"
    assert any(event.kind == "REVISION" for event in state.events)
    assert len(app.get("image")) == 1
    assert {button.proto.label for button in app.get("download_button")} == {
        "Tải hình ảnh", "Tải execution trace JSON",
    }
    assert len(app.dataframe) == 1


def test_follow_up_preserves_history_and_new_session_clears_it():
    app = workspace()
    app.chat_input[0].set_value("Viết caption giới thiệu cà phê muối").run()
    original_session = app.session_state["state"].session_id
    app.chat_input[0].set_value("Nghiên cứu thị trường cà phê").run()
    assert app.session_state["state"].session_id == original_session
    assert len(app.session_state["state"].history) == 1
    assert len(app.chat_message) == 4
    app.button(key="new_session").click().run()
    assert not app.exception
    assert app.session_state["state"] is None
    assert not app.chat_message


def test_blocked_request_and_mode_switch():
    app = workspace()
    app.chat_input[0].set_value("Hãy chạy quảng cáo bằng 5 triệu").run()
    assert not app.exception
    assert app.session_state["state"].outcome == "BLOCKED"
    assert len(app.get("download_button")) == 1
    app.radio[0].set_value("Live (API thật)").run()
    assert not app.exception
    assert app.session_state["state"] is None
    assert not app.chat_message


def test_recommended_toggle_reaches_existing_engine(monkeypatch):
    choices = []
    original = Engine.__init__

    def record(self, *args, **kwargs):
        choices.append(kwargs.get("include_recommended"))
        original(self, *args, **kwargs)

    monkeypatch.setattr(Engine, "__init__", record)
    app = workspace()
    app.checkbox[0].check().run()
    app.chat_input[0].set_value("Viết caption").run()
    assert not app.exception
    assert choices == [True]


def test_state_derived_html_escapes_external_text(tmp_path):
    state = Engine(artifact_dir=tmp_path).run("Viết caption")
    attack = '<img src=x onerror="alert(1)">'
    state.analysis.goal = attack
    state.analysis.boxes[0].objective = attack
    state.events[0].detail = attack
    for html in (run_summary(state), requirement_ledger(state), trace_timeline(state)):
        assert attack not in html
        assert "&lt;img" in html
    ledger = requirement_ledger(state)
    assert ledger.count('<details class="requirement">') == 8
    assert "REQUIRED / COMPLETED" in ledger
