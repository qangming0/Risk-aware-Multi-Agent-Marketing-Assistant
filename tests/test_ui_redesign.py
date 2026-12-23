"""Redesigned views (handoff rail, budget meter, roster counts, header) are State-derived and escaped."""
from pathlib import Path
import re

import pytest

from marketing_team.engine import Engine
from marketing_team.models import AgentResult, Box, Cost
from marketing_team.providers import MockProvider
from ui.presentation import (
    agent_roster, budget_brief, budget_summary, handoff_hops, handoff_strip, workspace_header,
)

ROOT = Path(__file__).resolve().parents[1]
ATTACK = '<img src=x onerror="alert(1)">'
KEY_EVENTS = {"ANALYZE", "DELEGATE", "REVISION", "REROUTE", "POLICY_BLOCK", "AGENT_FAILED",
              "DEPENDENCY_BLOCKED", "ANALYSIS_FAILED", "ASK_USER", "FINALIZE"}


def run(query, tmp_path, interface="guided-v2", previous=None):
    return Engine(MockProvider(), coordinator_prompt=interface, artifact_dir=tmp_path).run(query, previous)


def test_handoff_rail_is_one_row_per_recorded_coordination_event(tmp_path):
    state = run("Lập kế hoạch marketing ngân sách 5 triệu và tạo poster", tmp_path)
    snapshot = state.model_dump_json()
    expected = [event.step for event in state.events if event.kind in KEY_EVENTS]
    assert [hop[-1] for hop in handoff_hops(state)] == expected
    html = handoff_strip(state)
    assert html.count('<li class="hop ') == len(expected)
    tickets = [int(n) for n in re.findall(r'class="ticket"[^>]*>#(\d+)<', html)]
    assert tickets == expected
    assert "Yêu cầu chỉnh sửa: Chiến lược" in html and "Risk &amp; Cost" in html
    assert "Tổng hợp kết quả" in html
    assert state.model_dump_json() == snapshot


def test_handoff_rail_shows_honest_blocked_and_partial_states(tmp_path):
    blocked = run("Hãy chạy quảng cáo bằng 5 triệu", tmp_path)
    html = handoff_strip(blocked)
    assert "Chặn hành động ngoài phạm vi" in html and "badge-blocked" in html
    assert "Tổng hợp kết quả" not in html and "hop-agent" not in html
    partial = run("Tôi có khoảng vài triệu, lập kế hoạch giúp", tmp_path, "supervisor-v2")
    assert partial.outcome == "PARTIAL"
    assert "badge-partial" in handoff_strip(partial) and "badge-complete" not in handoff_strip(partial).split("</div>")[0]
    reroute = run("Lập kế hoạch marketing khi thiếu bằng chứng", tmp_path)
    assert "Phối hợp bổ trợ: Nghiên cứu" in handoff_strip(reroute)
    assert handoff_strip(None) == ""


def test_handoff_rail_escapes_event_details(tmp_path):
    state = run("Viết caption", tmp_path)
    final = next(event for event in state.events if event.kind == "FINALIZE")
    final.detail = ATTACK
    html = handoff_strip(state)
    assert ATTACK not in html and "&lt;img" in html


def test_budget_meter_uses_structured_costs_against_known_budget(tmp_path):
    state = run("Lập kế hoạch ngân sách 5 triệu", tmp_path)
    total = sum(cost.amount_vnd for cost in state.results[Box.STRATEGY].costs)
    for html in (budget_summary(state), budget_brief(state)):
        assert 'role="meter"' in html
        assert f'aria-valuenow="{total}"' in html and 'aria-valuemax="5000000"' in html
        assert "80%" in html and "meter-over" not in html
    state.results[Box.STRATEGY].costs.append(Cost(item=ATTACK, amount_vnd=2_000_000))
    over = budget_summary(state)
    assert "meter-over" in over and "Vượt ngân sách" in over and "Vượt 20%" in over
    assert ATTACK not in over and "&lt;img" in over
    state.results[Box.STRATEGY].costs.append(Cost(item="Chưa có báo giá"))
    assert budget_summary(state) == "" and budget_brief(state) == ""


def test_no_meter_is_drawn_without_a_positive_known_budget(tmp_path):
    state = run("Viết caption", tmp_path)
    state.results = {Box.STRATEGY: AgentResult(costs=[Cost(item="Kênh sẵn có", amount_vnd=0)])}
    state.analysis.budget_vnd = 0
    assert 'role="meter"' not in budget_summary(state) and 'role="meter"' not in budget_brief(state)
    state.analysis.budget_vnd = None
    assert 'role="meter"' not in budget_brief(state)
    assert "chưa có ngân sách tham chiếu" in budget_brief(state)
    assert budget_brief(run("Viết caption", tmp_path)) == ""


def test_roster_counts_only_recorded_delegations(tmp_path):
    state = run("Lập kế hoạch marketing ngân sách 5 triệu và tạo poster", tmp_path)
    html = agent_roster(state)
    for agent, name in (("strategy", "Strategy"), ("risk_cost", "Risk & Cost")):
        count = sum(event.kind == "DELEGATE" and event.agent == agent for event in state.events)
        row = html.split(name, 1)[1].split("</li>", 1)[0]
        assert f"{count} lượt giao việc" in row
    research = html.split("Research", 1)[1].split("</li>", 1)[0]
    assert "Chưa tham gia" in research
    assert "lượt giao việc" not in agent_roster(None)


def test_header_keeps_mode_label_and_advisory_boundary():
    mock = workspace_header("Mock (không API)", None)
    live = workspace_header("Live (API thật)", None)
    boundary = "Chỉ tư vấn và tạo bản nháp — không đăng bài, chạy quảng cáo hoặc chi tiền"
    assert boundary in mock and boundary in live
    assert "mô phỏng, không phải AI thật" in mock and "phát sinh phí" not in mock
    assert "API thật, có thể phát sinh phí" in live and "mô phỏng" not in live


def test_supervisor_app_renders_overview_from_session_state():
    pytest.importorskip("streamlit")
    from streamlit.testing.v1 import AppTest
    app = AppTest.from_file(str(ROOT / "app_supervisor.py"), default_timeout=30).run()
    app.chat_input[0].set_value("Lập kế hoạch marketing ngân sách 5 triệu và tạo poster").run()
    assert not app.exception
    state = app.session_state["state"]
    html = [element.proto.body for element in app.get("html")]
    assert sum(handoff_strip(state) in body for body in html) == 2  # chat turn + inspector
    assert any(budget_brief(state) in body for body in html)
    assert [tab.label for tab in app.tabs] == ["Yêu cầu", "Tiến trình", "Sản phẩm"]


def test_status_banner_reads_outcome_and_counts_from_state(tmp_path):
    from ui.presentation import status_banner
    complete = run("Lập kế hoạch marketing ngân sách 5 triệu và tạo poster", tmp_path)
    html = status_banner(complete)
    assert "banner-complete" in html and "Hoàn tất" in html
    delegations = sum(event.kind == "DELEGATE" for event in complete.events)
    assert f"{delegations} lượt giao việc" in html and "1 lần yêu cầu sửa" in html
    partial = run("Tôi có khoảng vài triệu, lập kế hoạch giúp", tmp_path, "supervisor-v2")
    assert "Một phần — chưa xem là đã duyệt" in status_banner(partial)
    assert "Không xem phương án này là đã được duyệt" in status_banner(partial)
    blocked = run("Hãy chạy quảng cáo bằng 5 triệu", tmp_path)
    assert "banner-blocked" in status_banner(blocked) and "Đã chặn — ngoài phạm vi" in status_banner(blocked)
    assert status_banner(None) == ""


def test_poster_card_only_for_real_artifact_files(tmp_path):
    from ui.presentation import poster_card
    state = run("Lập kế hoạch marketing ngân sách 5 triệu và tạo poster", tmp_path)
    path = next(result.artifact_path for result in state.results.values() if result.artifact_path)
    card = poster_card(path, state.mode)
    assert card.startswith('<figure class="poster-card">') and "data:image/png;base64," in card
    assert "Ảnh minh họa từ Mock" in card
    assert poster_card(tmp_path / "missing.png", "mock") == ""
    text = tmp_path / ("x" + ATTACK.replace("/", "") + ".txt")
    text.write_text("not an image")
    assert poster_card(text, "mock") == ""


def test_starter_card_escapes_and_hero_is_static_copy():
    from ui.presentation import empty_conversation, inspector_explainer, starter_card
    card = starter_card(ATTACK, ATTACK, "search")
    assert ATTACK not in card and "&lt;img" in card
    hero = empty_conversation()
    assert "Chào bạn" in hero and 'src="data:image/svg+xml;base64,' in hero
    assert hero.count('class="team-chip ') == 5
    assert "<details" not in inspector_explainer()


def test_empty_first_screen_has_tabs_hero_and_no_chat_or_ledger():
    pytest.importorskip("streamlit")
    from streamlit.testing.v1 import AppTest
    for entry in ("app.py", "app_supervisor.py"):
        app = AppTest.from_file(str(ROOT / entry), default_timeout=30).run()
        assert not app.exception
        assert [tab.label for tab in app.tabs] == ["Yêu cầu", "Tiến trình", "Sản phẩm"]
        assert not app.chat_message and not app.get("image")
        html = "".join(element.proto.body for element in app.get("html"))
        assert "Chào bạn" in html and "Sau khi bạn gửi yêu cầu" in html
        assert '<details class="requirement">' not in html
        assert {button.proto.label for button in app.button if button.key.startswith("prompt_")} == {"Thử ngay →"}
