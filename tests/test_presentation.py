"""Presentation contracts: no invented activity, budget or changes to source results."""

from copy import deepcopy

from marketing_team.engine import Engine
from marketing_team.models import AgentResult, Box, Cost, Event, Need, State
from ui.presentation import (
    budget_summary, display_text, format_vnd, requirement_ledger, result_facts,
    timeline_groups, trace_timeline, unique_results,
)


def test_vietnamese_amounts_and_enum_labels_do_not_rewrite_source_or_urls():
    assert format_vnd(4_000_000) == "4.000.000 ₫"
    assert format_vnd(0) == "0 ₫"
    for invalid in (None, True, -1, 2.5, "4000000"):
        assert format_vnd(invalid) == "Chưa xác định"
    source = "4000000 VND (ESTIMATE), UNKNOWN; ACCEPTABLE_WITH_CONDITIONS"
    assert display_text(source) == "4.000.000 ₫ (Ước tính), Chưa xác định; Chấp nhận có điều kiện"
    assert source == "4000000 VND (ESTIMATE), UNKNOWN; ACCEPTABLE_WITH_CONDITIONS"
    assert display_text("https://example.com/UNKNOWN/report") == "https://example.com/UNKNOWN/report"
    assert display_text("https://example.com?status=UNKNOWN") == "https://example.com?status=UNKNOWN"


def test_budget_requires_complete_structured_costs_and_does_not_double_count(tmp_path):
    state = Engine(artifact_dir=tmp_path).run("Lập kế hoạch ngân sách 5 triệu")
    original = deepcopy(state.model_dump())
    summary = budget_summary(state)
    assert state.model_dump() == original
    assert all(amount in summary for amount in ("5.000.000 ₫", "4.000.000 ₫", "1.000.000 ₫"))
    state.results[Box.COST] = state.results[Box.STRATEGY].model_copy(deep=True)
    assert summary == budget_summary(state)
    state.results[Box.STRATEGY].costs.append(Cost(item="Chưa có báo giá"))
    assert budget_summary(state) == ""
    state.results[Box.STRATEGY].costs = []
    assert budget_summary(state) == ""
    assert original["results"][Box.STRATEGY]["costs"][0]["amount_vnd"] == 4_000_000
    assert budget_summary(Engine(artifact_dir=tmp_path).run("Viết caption")) == ""


def test_zero_budget_is_known_but_unknown_cap_is_never_fabricated(tmp_path):
    state = Engine(artifact_dir=tmp_path).run("Viết caption")
    state.results = {Box.STRATEGY: AgentResult(costs=[Cost(item="Kênh sẵn có", amount_vnd=0)])}
    state.analysis.budget_vnd = None
    assert "0 ₫" in budget_summary(state)
    assert "Chưa phân bổ" not in budget_summary(state)
    state.analysis.budget_vnd = 0
    assert "Ngân sách tham chiếu" in budget_summary(state)


def test_timeline_preserves_every_original_event_and_revision_target(tmp_path):
    state = Engine(artifact_dir=tmp_path).run("Lập kế hoạch ngân sách 5 triệu và tạo poster")
    snapshot = state.model_dump_json()
    assert [event for group in timeline_groups(state) for event in group] == state.events
    html = trace_timeline(state)
    assert "Risk &amp; Cost" in html
    assert "Yêu cầu chỉnh sửa: Chiến lược" in html
    assert "Cần chỉnh sửa" in html and "Tổng hợp kết quả" in html
    assert "6.000.000" not in html  # The original rejected cost is not stored in events.
    assert state.model_dump_json() == snapshot
    assert len(unique_results(state)) < len(state.results)


def test_rerouting_has_real_agent_and_no_fake_finalization_for_blocked_request(tmp_path):
    engine = Engine(artifact_dir=tmp_path)
    state = engine.run("Lập kế hoạch marketing khi thiếu bằng chứng")
    assert "Phối hợp bổ trợ: Nghiên cứu" in trace_timeline(state)
    blocked = engine.run("Hãy chạy quảng cáo bằng 5 triệu")
    assert "Tổng hợp kết quả" not in trace_timeline(blocked)
    assert "Chặn hành động ngoài phạm vi" in trace_timeline(blocked)


def test_facts_are_conditional_escaped_and_all_necessities_remain_distinct(tmp_path):
    assert result_facts(AgentResult(text="Một câu trả lời")) == ""
    attack = '<img src=x onerror="alert(1)">'
    facts = result_facts(AgentResult(assumptions=[attack], costs=[Cost(item=attack)]))
    assert attack not in facts and "&lt;img" in facts
    state = Engine(artifact_dir=tmp_path).run("Viết caption")
    for requirement, need in zip(state.analysis.boxes, list(Need) * 2):
        requirement.necessity = need
    html = requirement_ledger(state)
    for label in ("Bắt buộc", "Bổ trợ", "Không cần", "Chưa xác định"):
        assert label in html
    assert html.count('<details class="requirement">') == 8


def test_grouping_does_not_merge_distinct_agent_identities():
    same_text = AgentResult(text="Cần xác minh dữ liệu")
    state = State(session_id="presentation-test", query="Một yêu cầu",
                  results={Box.RESEARCH: same_text, Box.STRATEGY: same_text.model_copy()},
                  events=[Event(step=1, kind="DELEGATE", agent="creative", detail="content"),
                          Event(step=2, kind="AGENT_RESULT", agent="creative", detail="NEED_INFORMATION"),
                          Event(step=3, kind="ASK_USER", agent="coordinator")])
    assert len(unique_results(state)) == 2
    groups = timeline_groups(state)
    assert [len(group) for group in groups] == [2, 1]
    assert groups[-1][0].agent == "coordinator"
