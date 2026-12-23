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
