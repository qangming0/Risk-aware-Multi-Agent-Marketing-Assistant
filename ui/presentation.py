"""Escaped HTML views over existing engine state; no routing or execution logic."""

from html import escape
import re
from marketing_team.models import AGENTS, Box

BOX_LABELS = {
    Box.RESEARCH: "Nghiên cứu", Box.STRATEGY: "Chiến lược",
    Box.CONTENT: "Nội dung", Box.IMAGE: "Hình ảnh", Box.RISK: "Rủi ro",
    Box.COST: "Chi phí", Box.CLARIFICATION: "Làm rõ yêu cầu",
    Box.DIRECT: "Phản hồi trực tiếp",
}
TEAM = [
    ("coordinator", "Co", "Coordinator", "Phân tích & điều phối"),
    ("research", "Re", "Research", "Thị trường & bằng chứng"),
    ("strategy", "St", "Strategy", "Kế hoạch marketing"),
    ("creative", "Cr", "Creative", "Nội dung & hình ảnh"),
    ("risk_cost", "Ri", "Risk & Cost", "Rủi ro & ngân sách"),
]
NEED_LABELS = {
    "REQUIRED": "Bắt buộc", "RECOMMENDED": "Bổ trợ",
    "NOT_NEEDED": "Không cần", "UNDETERMINED": "Chưa xác định",
}
STATUS_LABELS = {
    "PENDING": "Chờ xử lý", "RUNNING": "Đang xử lý", "COMPLETED": "Hoàn tất",
    "WAITING": "Chờ thông tin", "SKIPPED": "Bỏ qua", "FAILED": "Thất bại",
    "BLOCKED": "Bị chặn", "PARTIAL": "Một phần", "COMPLETE": "Hoàn tất",
    "NEED_SUPPORT": "Cần phối hợp", "NEED_INFORMATION": "Cần thêm thông tin",
    "NEED_REVISION": "Cần chỉnh sửa",
}
EVENT_LABELS = {
    "ANALYZE": "Phân tích yêu cầu", "ANALYSIS_READY": "Xác lập nhiệm vụ",
    "COORDINATOR_DECISION": "Lựa chọn công việc", "CANONICAL_PLAN": "Kế hoạch thực thi",
    "ROLE_POLICY": "Áp dụng quan hệ chuyên môn", "HANDOFF": "Nhận sản phẩm và bằng chứng",
    "REVIEW_DEFERRED": "Đối tượng chưa được review", "PRIOR_APPROVAL_NOT_CARRIED": "Cần review phương án mới",
    "DELEGATE": "Giao việc cho agent", "AGENT_RESULT": "Nhận kết quả",
    "REVISION": "Yêu cầu chỉnh sửa", "REROUTE": "Điều phối bổ trợ",
    "RISK_GATE": "Kiểm tra rủi ro & chi phí", "TOOL_CALL": "Gọi công cụ",
    "TOOL_RESULT": "Nhận kết quả công cụ", "ASK_USER": "Cần thêm thông tin",
    "POLICY_BLOCK": "Chặn hành động ngoài phạm vi",
    "FINALIZE": "Tổng hợp kết quả", "ANALYSIS_FAILED": "Phân tích không thành công",
    "AGENT_FAILED": "Nhiệm vụ không thành công", "DEPENDENCY_BLOCKED": "Thiếu kết quả đầu vào",
    "TOOL_FAILED": "Công cụ không thành công", "TOOL_RETRY": "Thử lại công cụ",
    "TOOL_BLOCKED": "Công cụ bị chặn", "VALIDATION_FAILED": "Kiểm tra kết quả không đạt",
    "PRIVACY_REDACTION": "Lọc thông tin riêng tư", "SYNTHESIS_FALLBACK": "Giữ kết quả chuyên gia",
}
AGENT_LABELS = {agent: name for agent, _, name, _ in TEAM} | {"system": "Hệ thống"}
ASSESSMENT_LABELS = {
    "ACCEPTABLE": "Chấp nhận được", "ACCEPTABLE_WITH_CONDITIONS": "Chấp nhận có điều kiện",
    "REVISION_REQUIRED": "Cần điều chỉnh", "INSUFFICIENT_INFORMATION": "Chưa đủ thông tin",
    "NOT_RECOMMENDED": "Không khuyến nghị",
}
BASIS_LABELS = {"USER_STATED": "Bạn cung cấp", "ESTIMATE": "Ước tính", "UNKNOWN": "Chưa rõ căn cứ"}
RISK_LABELS = {"LOW": "Thấp", "MEDIUM": "Trung bình", "HIGH": "Cao", "UNKNOWN": "Chưa xác định"}
ENUM_LABELS = {
    **NEED_LABELS, **STATUS_LABELS, **ASSESSMENT_LABELS, **RISK_LABELS,
    "ESTIMATE": "Ước tính", "USER_STATED": "Bạn cung cấp", "OPTIONAL": "Tùy chọn",
    "UNNECESSARY": "Không cần", "IN_SCOPE": "Trong phạm vi", "OUT_OF_SCOPE": "Ngoài phạm vi",
    "MIXED": "Có phần ngoài phạm vi", "budget_violation": "vượt ngân sách",
    "unresolved_requirements": "yêu cầu chưa được giải quyết",
}
ENUM_PATTERN = re.compile(r"(?<![\w/])(" + "|".join(map(re.escape, sorted(ENUM_LABELS, key=len, reverse=True))) + r")(?![\w/])")

# Reuse Streamlit's bundled Material symbols; st.html strips inline SVG elements.
ICON_NAMES = {"research": "search", "strategy": "layers", "content": "edit_note",
              "image": "image", "risk": "shield", "cost": "account_balance_wallet",
              "clarification": "help_outline", "direct_response": "reply", "coordinator": "hub",
              "system": "settings"}
AGENT_ICONS = {"coordinator": "coordinator", "research": "research", "strategy": "strategy",
               "creative": "content", "risk_cost": "risk", "system": "system"}

# Status is never colour alone: each tone pairs a glyph with the Vietnamese label.
TONES = {
    "COMPLETE": "complete", "COMPLETED": "complete",
    "PARTIAL": "partial", "NEED_SUPPORT": "partial", "NEED_REVISION": "revision",
    "WAITING": "waiting", "NEED_INFORMATION": "waiting", "PENDING": "neutral", "RUNNING": "neutral",
    "SKIPPED": "neutral", "BLOCKED": "blocked", "FAILED": "blocked",
}
TONE_GLYPHS = {"complete": "check_circle", "partial": "timelapse", "revision": "undo",
               "waiting": "schedule", "blocked": "block", "neutral": "radio_button_unchecked"}


def icon(name):
    return '<span class="role-icon" aria-hidden="true">' + ICON_NAMES.get(name, "hub") + '</span>'


def glyph(name, css="glyph"):
    return '<span class="' + css + '" aria-hidden="true">' + safe(name) + '</span>'


def tone(status):
    return TONES.get(str(status), "neutral")


def status_badge(status, label=None):
    """A status pill: tone colour, glyph and label all come from the same State value."""
    status = str(status)
    kind = tone(status)
    text = label if label is not None else STATUS_LABELS.get(status, status)
    return ('<span class="badge badge-' + kind + '">' + glyph(TONE_GLYPHS[kind])
            + '<span>' + safe(text) + '</span></span>')


def ticket(step):
    """Signature detail: the recorded event step, shown like a café order number."""
    return '<span class="ticket" title="Bước ' + safe(step) + '">#' + safe(f"{int(step):02}" if str(step).isdigit() else step) + '</span>'


def format_vnd(amount):
    """Do not guess, round or substitute missing structured amounts."""
    if isinstance(amount, bool) or not isinstance(amount, int) or amount < 0:
        return "Chưa xác định"
    return f"{amount:,}".replace(",", ".") + " ₫"


def display_text(text):
    """Localize known presentation tokens; leave source results and URLs intact."""
    parts = re.split(r"(https?://[^\s<>]+)", str(text))
    for index in range(0, len(parts), 2):
        parts[index] = re.sub(r"(?<![\w.,])(\d+)\s*(?:VND|VNĐ)(?!\w)",
                              lambda m: format_vnd(int(m[1])), parts[index])
        parts[index] = ENUM_PATTERN.sub(lambda m: ENUM_LABELS[m[0]], parts[index])
    return ''.join(parts)


def unique_results(state):
    """Group boxes that hold the same actual agent result, retaining their order."""
    groups = []
    for box, result in state.results.items():
        existing = next((group for group in groups
                         if AGENTS[group[0][0]] == AGENTS[box] and group[1] == result), None)
        if existing is None:
            groups.append(([box], result))
        else:
            existing[0].append(box)
    return groups


def budget_meter(costs, budget):
    """Proposed allocation against a known, positive reference budget; segments are real cost items."""
    total = sum(cost.amount_vnd for cost in costs)
    scale = max(budget, total)
    over = total > budget
    segments = ''.join(
        '<span class="meter-segment" style="width:' + f"{cost.amount_vnd * 100 / scale:.2f}" + '%" title="'
        + safe(display_text(cost.item)) + ': ' + format_vnd(cost.amount_vnd) + '"></span>'
        for cost in costs if cost.amount_vnd > 0)
    marker = ('<span class="meter-limit" style="left:' + f"{budget * 100 / scale:.2f}" + '%"></span>') if over else ''
    share = round(total * 100 / budget)
    caption = (f"Vượt {share - 100}% so với ngân sách tham chiếu" if over
               else f"Đề xuất dùng {share}% ngân sách tham chiếu")
    return ('<div class="meter' + (' meter-over' if over else '') + '" role="meter" aria-valuemin="0" aria-valuemax="'
            + str(budget) + '" aria-valuenow="' + str(total) + '" aria-label="Tỷ lệ phân bổ ngân sách" aria-valuetext="'
            + safe(caption) + '">' + segments + marker + '</div><p class="meter-caption">' + safe(caption) + '</p>')


def allocation(state):
    """Strategy is the canonical allocation; never add its costs to a duplicate review."""
    if not state:
        return None
    result = state.results.get(Box.STRATEGY) or state.results.get(Box.COST)
    if not result or not result.costs or any(format_vnd(cost.amount_vnd) == "Chưa xác định" for cost in result.costs):
        return None
    return result


def budget_brief(state):
    """Compact inspector view of the same allocation; empty when amounts are not all structured."""
    result = allocation(state)
    if not result:
        return ""
    total = sum(cost.amount_vnd for cost in result.costs)
    budget = state.analysis.budget_vnd if state.analysis else None
    known = format_vnd(budget) != "Chưa xác định"
    figures = ('<strong>' + format_vnd(total) + '</strong>'
               + ('<span> / ' + format_vnd(budget) + ' tham chiếu</span>' if known else '<span> đề xuất, chưa có ngân sách tham chiếu</span>'))
    return ('<section class="budget-brief" aria-label="Ngân sách đề xuất"><div class="budget-brief-head">' + glyph("account_balance_wallet")
            + '<span>Ngân sách đề xuất</span></div><p class="budget-brief-figures">' + figures + '</p>'
            + (budget_meter(result.costs, budget) if known and budget > 0 else '') + '</section>')


def budget_summary(state):
    result = allocation(state)
    if not result:
        return ""
    total = sum(cost.amount_vnd for cost in result.costs)
    budget = state.analysis.budget_vnd if state.analysis else None
    cells = '<div class="figure figure-main"><span>Tổng đề xuất</span><strong>' + format_vnd(total) + '</strong></div>'
    meter = ''
    if format_vnd(budget) != "Chưa xác định":
        cells = '<div class="figure"><span>Ngân sách tham chiếu</span><strong>' + format_vnd(budget) + '</strong></div>' + cells
        balance = budget - total
        cells += ('<div class="figure' + ('' if balance >= 0 else ' figure-over') + '"><span>'
                  + ("Chưa phân bổ" if balance >= 0 else "Vượt ngân sách") + '</span><strong>' + format_vnd(abs(balance)) + '</strong></div>')
        if budget > 0:
            meter = budget_meter(result.costs, budget)
    return ('<section class="budget-summary" aria-label="Tóm tắt ngân sách"><div class="card-title">'
            + glyph("account_balance_wallet") + '<h3>Ngân sách đề xuất</h3><span>Strategy · rà soát bởi Risk &amp; Cost</span></div>'
            '<div class="budget-figures">' + cells + '</div>' + meter +
            '<p class="budget-note">Phương án tư vấn, không phải khoản tiền đã chi. Căn cứ từng khoản được ghi bên dưới.</p></section>')


def result_heading(boxes):
    agent = AGENTS[boxes[0]]
    title = " & ".join(BOX_LABELS[box] for box in boxes)
    if boxes == [Box.STRATEGY]:
        title = "Đề xuất chiến lược"
    return ('<div class="result-heading">' + icon(AGENT_ICONS[agent]) + '<h3>'
            + safe(title) + '</h3><span class="agent-chip">'
            + safe(AGENT_LABELS[agent]) + '</span></div>')


def result_facts(result):
    sections = []
    if result.costs:
        rows = ''.join('<li><div><strong>' + safe(display_text(cost.item)) + '</strong><span>'
                       + safe(BASIS_LABELS.get(cost.basis, cost.basis)) + ' / '
                       + safe(ENUM_LABELS.get(cost.necessity, cost.necessity)) + '</span></div><b>'
                       + format_vnd(cost.amount_vnd) + '</b></li>' for cost in result.costs)
        sections.append('<section class="result-fact"><h4>Chi phí đề xuất</h4><ul class="cost-items">' + rows + '</ul></section>')
    if result.risks:
        rows = ''.join('<li><span class="risk-level risk-' + safe(risk.level.lower()) + '">'
                       + safe(RISK_LABELS.get(risk.level, risk.level)) + '</span><div><p>'
                       + safe(display_text(risk.issue)) + '</p>'
                       + ('<p class="risk-mitigation">' + safe(display_text(risk.mitigation)) + '</p>' if risk.mitigation else '')
                       + '</div></li>' for risk in result.risks)
        sections.append('<section class="result-fact"><h4>Rủi ro & cách giảm thiểu</h4><ul class="risk-items">' + rows + '</ul></section>')
    if result.assumptions:
        sections.append('<section class="result-fact assumptions"><h4>Giả định</h4><ul>'
                        + ''.join('<li>' + safe(display_text(item)) + '</li>' for item in result.assumptions) + '</ul></section>')
    if result.assessment:
        sections.append('<section class="result-fact assessment"><h4>Kết luận đánh giá</h4><p>'
                        + safe(ASSESSMENT_LABELS.get(result.assessment, result.assessment)) + '</p></section>')
    if result.feedback:
        sections.append('<section class="result-fact"><h4>Phản hồi của agent</h4><p>' + safe(display_text(result.feedback)) + '</p></section>')
    return '<div class="result-facts">' + ''.join(sections) + '</div>' if sections else ''


def value(item):
    return item.value if hasattr(item, "value") else str(item)


def safe(item):
    return escape(str(item), quote=True)


def workspace_header(mode, state):
    mock = mode.startswith("Mock")
    chip = ('<span class="mode-chip mode-mock">' + glyph("science") + '<span><b>Mock</b> · mô phỏng, không phải AI thật</span></span>'
            if mock else
            '<span class="mode-chip mode-live">' + glyph("bolt") + '<span><b>Live</b> · API thật, có thể phát sinh phí</span></span>')
    return ('<header class="workspace-header"><h1>Kế hoạch marketing quán cà phê</h1>'
            '<div class="workspace-meta">' + chip + '<p class="boundary">' + glyph("verified_user")
            + '<span>Chỉ tư vấn và tạo bản nháp — không đăng bài, chạy quảng cáo hoặc chi tiền</span></p></div></header>')


def empty_conversation():
    members = ''.join('<li>' + icon(AGENT_ICONS[agent]) + '<span><b>' + safe(name) + '</b>' + safe(description) + '</span></li>'
                      for agent, _, name, description in TEAM)
    return ('<div class="empty-conversation"><h2>Marketing cho<br>quán cà phê của bạn</h2>'
            '<p>Gửi một mục tiêu. Coordinator phân tích yêu cầu, chỉ giao việc cho agent cần thiết '
            'và ghi lại từng lượt bàn giao để bạn kiểm tra.</p>'
            '<ul class="team-preview" aria-label="Đội ngũ agent">' + members + '</ul>'
            '<p class="starter-label">Thử nhanh</p></div>')


def agent_roster(state):
    events = state.events if state else []
    delegated = {agent: sum(1 for event in events if event.kind == "DELEGATE" and event.agent == agent) for agent, *_ in TEAM}
    used = {event.agent for event in events}
    rows = []
    for agent, initials, name, description in TEAM:
        active = agent in used
        if agent == "coordinator":
            note = "Đã điều phối lượt này" if active else "Chưa tham gia"
        else:
            count = delegated[agent]
            note = f"{count} lượt giao việc" if count else ("Đã tham gia" if active else "Chưa tham gia")
        rows.append('<li class="' + ("is-active" if active else "is-idle") + '"><span class="agent-avatar">' + icon(AGENT_ICONS[agent]) + '</span>'
                    '<div class="agent-name">' + name + '<span>' + description + '</span></div>'
                    '<span class="agent-state" title="' + ("Đã tham gia lượt này" if active else "Chưa tham gia")
                    + '"><span class="dot" aria-hidden="true"></span>' + safe(note) + '</span></li>')
    return '<ul class="agent-roster">' + ''.join(rows) + '</ul>'


def collaboration_counts(state):
    counts = [("DELEGATE", "lượt giao việc"), ("REVISION", "lần yêu cầu sửa"), ("REROUTE", "lần phối hợp bổ trợ")]
    return [(count, label) for kind, label in counts
            if (count := sum(event.kind == kind for event in state.events))]


def run_summary(state):
    if not state:
        return ('<div class="run-summary is-empty"><span class="run-status">Chưa có lượt xử lý</span>'
                '<p>Gửi yêu cầu để xem cách đội ngũ phối hợp.</p></div>')
    outcome = value(state.outcome)
    goal = state.analysis.goal if state.analysis else state.query
    stats = ''.join('<li><b>' + str(count) + '</b> ' + label + '</li>' for count, label in collaboration_counts(state))
    return ('<div class="run-summary"><div class="run-summary-top"><span class="run-status state-' + safe(outcome.lower()) + '">'
            + status_badge(outcome) + '</span><span class="run-count">' + str(len(state.events)) + ' sự kiện được ghi nhận</span></div>'
            '<p class="run-goal">' + safe(goal) + '</p>'
            + ('<ul class="run-stats">' + stats + '</ul>' if stats else '') + '</div>')


def handoff_hops(state):
    """Coordination moments read straight from recorded events, in order; nothing is inferred."""
    events = state.events if state else []
    hops = []
    for index, event in enumerate(events):
        if event.kind == "ANALYZE":
            hops.append(("start", event.agent, EVENT_LABELS["ANALYZE"], "", event.step))
        elif event.kind == "DELEGATE":
            result = None
            for later in events[index + 1:]:
                if later.kind == "DELEGATE":
                    break
                if later.kind == "AGENT_RESULT" and later.agent == event.agent:
                    result = later
                    break
            tasks = ", ".join(BOX_LABELS[box] for box in Box if box.value in event.detail.split(","))
            hops.append(("agent", event.agent, tasks or "Nhiệm vụ chuyên môn", result.detail if result else "", event.step))
        elif event.kind in ("REVISION", "REROUTE"):
            hops.append(("revision" if event.kind == "REVISION" else "reroute", event.agent, event_description(event), "", event.step))
        elif event.kind in ("POLICY_BLOCK", "AGENT_FAILED", "DEPENDENCY_BLOCKED", "ANALYSIS_FAILED"):
            hops.append(("blocked", event.agent, event_description(event), "BLOCKED", event.step))
        elif event.kind == "ASK_USER":
            hops.append(("waiting", event.agent, event_description(event), "WAITING", event.step))
        elif event.kind == "FINALIZE":
            hops.append(("end", event.agent, event_description(event), event.detail, event.step))
    return hops


def handoff_strip(state):
    """Per-turn overview: outcome plus the real sequence of handoffs, reviews and synthesis."""
    if not state or not state.events:
        return ""
    items = []
    for kind, agent, text, status, step in handoff_hops(state):
        who = AGENT_LABELS.get(agent, agent)
        if kind == "agent":
            body = '<span class="hop-who">' + safe(who) + '</span><span class="hop-what">' + safe(text) + '</span>'
        elif kind in ("revision", "reroute"):
            body = '<span class="hop-what">' + safe(text) + '</span><span class="hop-by">bởi ' + safe(who) + '</span>'
        elif kind in ("blocked", "waiting"):
            body = '<span class="hop-what">' + safe(text) + '</span><span class="hop-by">' + safe(who) + '</span>'
        elif kind == "end":
            body = '<span class="hop-what">' + safe(text) + '</span>'
        else:
            body = '<span class="hop-who">' + safe(who) + '</span><span class="hop-what">' + safe(text) + '</span>'
        mark = (icon(AGENT_ICONS.get(agent, "coordinator")) if kind in ("start", "agent")
                else glyph({"revision": "undo", "reroute": "alt_route", "end": "flag", "blocked": "block", "waiting": "schedule"}[kind]))
        items.append('<li class="hop hop-' + kind + '">' + ticket(step) + '<span class="hop-mark">' + mark + '</span>'
                     '<span class="hop-body">' + body + '</span>'
                     + ('<span class="hop-status">' + status_badge(status) + '</span>' if status and kind in ("agent", "end") else '<span></span>')
                     + '</li>')
    outcome = value(state.outcome)
    return ('<section class="turn-overview" aria-label="Luồng phối hợp"><div class="turn-overview-head">'
            '<h3>Luồng phối hợp</h3>' + status_badge(outcome) + '</div>'
            '<ol class="handoff">' + ''.join(items) + '</ol></section>')


def requirement_ledger(state):
    requirements = {row.box: row for row in state.analysis.boxes} if state and state.analysis else {}
    rows = []
    for index, box in enumerate(Box, 1):
        requirement = requirements.get(box)
        if state and state.supervisor_mode and requirement and requirement.necessity.value=='NOT_NEEDED':
            continue
        need = value(requirement.necessity) if requirement else ""
        status = value(state.statuses.get(box, "")) if state else ""
        body = '<p>Chưa phân tích yêu cầu</p>'
        if requirement:
            body = '<p>' + safe(requirement.objective or requirement.reason or "Không có nhu cầu thực thi") + '</p>'
            if requirement.reason and requirement.reason != requirement.objective:
                body += '<p>' + safe(requirement.reason) + '</p>'
            if requirement.dependencies:
                body += '<p>Phụ thuộc: ' + safe(", ".join(BOX_LABELS[dep] for dep in requirement.dependencies)) + '</p>'
            body += '<details class="technical-values"><summary>Giá trị kỹ thuật</summary><span class="raw-value">' + safe(need) + ' / ' + safe(status or "Chưa có trạng thái") + '</span></details>'
        rows.append('<details class="requirement"><summary><span class="requirement-icon" title="' + f'{index:02}' + '">'
                    + icon(box.value) + '</span><span class="requirement-name">' + BOX_LABELS[box]
                    + '<small class="execution-status execution-' + safe(status.lower()) + ' tone-' + tone(status) + '">'
                    + '<span class="dot" aria-hidden="true"></span>'
                    + safe(STATUS_LABELS.get(status, "Chưa phân tích")) + '</small></span>'
                    '<span class="need need-' + need.lower() + '">'
                    + safe(NEED_LABELS.get(need, "—")) + '</span></summary>'
                    '<div class="requirement-detail">' + body + '</div></details>')
    return ('<div class="ledger-heading"><span>Nhiệm vụ / Thực thi</span><span>Mức cần thiết</span></div>'
            '<div class="requirement-ledger">' + ''.join(rows) + '</div>'
            '<p class="ledger-note">Mức độ cần thiết và trạng thái thực thi được theo dõi riêng.</p>')


def trace_timeline(state):
    rows = []
    for group in timeline_groups(state):
        first, last = group[0], group[-1]
        agent = first.agent
        title = event_description(first)
        result = next((event for event in group if event.kind == "AGENT_RESULT"), None)
        status = STATUS_LABELS.get(result.detail, "Đã nhận phản hồi") if result else ""
        status_key = result.detail if result else ""
        if first.kind == "FINALIZE":
            status = STATUS_LABELS.get(first.detail, first.detail)
            status_key = first.detail
        outcome = ('<span class="timeline-status tone-' + tone(status_key) + '">' + safe(status) + '</span>') if status else ''
        actions = []
        for event in group[1:]:
            if event.kind in ("REVISION", "REROUTE", "ASK_USER", "AGENT_FAILED", "TOOL_FAILED", "TOOL_BLOCKED", "TOOL_RETRY"):
                actions.append('<p class="timeline-action action-' + safe(event.kind.lower()) + '">' + safe(event_description(event)) + '</p>')
        tools = [event for event in group if event.kind == "TOOL_CALL"]
        if tools:
            actions.append('<p class="timeline-tools">Công cụ: ' + safe(", ".join(dict.fromkeys(TOOL_LABELS.get(event.detail, "Công cụ khác") for event in tools))) + '</p>')
        raw = ''.join('<li><span>' + safe(str(event.step)) + ' / ' + safe(event.kind) + '</span><p>'
                      + safe(event.agent) + (': ' + safe(event.detail) if event.detail else '') + '</p></li>' for event in group)
        steps = str(first.step) if first.step == last.step else f'{first.step}–{last.step}'
        kind = "is-agent" if first.kind == "DELEGATE" else ("is-key" if first.kind in ("FINALIZE", "POLICY_BLOCK", "ASK_USER", "ANALYZE") else "is-system")
        rows.append('<li class="timeline-group ' + kind + '"><div class="timeline-identity">' + ticket(first.step)
                    + icon(AGENT_ICONS.get(agent, "coordinator")) + '<span>' + safe(AGENT_LABELS.get(agent, agent))
                    + '</span><small>Bước ' + steps + '</small></div><div class="timeline-heading"><h3>'
                    + safe(title) + '</h3>' + outcome + '</div>' + ''.join(actions)
                    + '<details class="event-disclosure"><summary>' + str(len(group))
                    + ' sự kiện gốc</summary><ol>' + raw + '</ol></details></li>')
    overview = ''.join('<span><b>' + str(count) + '</b> ' + label + '</span>' for count, label in collaboration_counts(state))
    return ('<p class="timeline-note">Các sự kiện đã ghi nhận, theo thứ tự xử lý</p>'
            '<div class="collaboration-summary">' + overview + '</div>'
            '<ol class="trace-timeline">' + ''.join(rows) + '</ol>')


EVENT_LABELS.update({
    "RESEARCH_PLAN": "Kế hoạch nghiên cứu", "RESEARCH_SEARCH_DECISION": "Quyết định tìm kiếm",
    "RESEARCH_QUERY": "Truy vấn nghiên cứu", "RESEARCH_QUERY_SKIPPED": "Bỏ qua truy vấn",
    "RESEARCH_RESULTS": "Số kết quả tìm kiếm", "RESEARCH_EVIDENCE": "Chọn bằng chứng",
    "RESEARCH_REFINEMENT": "Điều chỉnh truy vấn", "RESEARCH_BUDGET": "Ngân sách nghiên cứu",
    "RESEARCH_STOP": "Dừng nghiên cứu", "RESEARCH_LIMITATIONS": "Giới hạn nghiên cứu",
    "RESEARCH_HANDOFF": "Bàn giao nghiên cứu",
})

TOOL_LABELS = {"search": "Tìm kiếm", "image": "Tạo hình ảnh", "sum_budget": "Tính ngân sách"}
EVENT_LABELS.update({
    'EXECUTION_POLICY':'Cấu hình thực thi', 'SPECIALIST_REPORT':'Quyết định & tự đánh giá',
    'SPECIALIST_REFINEMENT':'Hiệu chỉnh chuyên môn', 'SPECIALIST_STOP':'Dừng chuyên môn',
    'SPECIALIST_RECOVERY':'Giữ bản nháp hợp lệ', 'LEGACY_RESULT':'Kết quả tương thích cũ',
    'MECHANISM_DISABLED':'Cơ chế đã tắt trong thí nghiệm', 'IMAGE_PARTIAL':'Giữ nội dung khi ảnh lỗi',
    'TURN_STOP':'Kết thúc lượt xử lý',
})


def event_description(event):
    boxes = [BOX_LABELS[box] for box in Box if box.value in event.detail.split(",")]
    tasks = ", ".join(boxes)
    if event.kind == "DELEGATE":
        return "Được giao: " + (tasks or "Nhiệm vụ chuyên môn")
    if event.kind == "REVISION":
        return "Yêu cầu chỉnh sửa: " + (tasks or "Kết quả trước đó")
    if event.kind == "REROUTE":
        return "Phối hợp bổ trợ: " + (tasks or "Nhiệm vụ liên quan")
    return EVENT_LABELS.get(event.kind, "Sự kiện hệ thống")


def timeline_groups(state):
    """Group only adjacent records; every original event remains in chronological order."""
    groups = []
    assignment_open = False
    for event in state.events:
        if event.kind == "DELEGATE":
            groups.append([event])
            assignment_open = True
        elif (assignment_open and event.agent == groups[-1][0].agent
              and (event.kind in {"TOOL_CALL", "TOOL_RESULT", "TOOL_FAILED", "TOOL_RETRY", "TOOL_BLOCKED", "AGENT_RESULT", "REVISION", "REROUTE", "AGENT_FAILED", "ASK_USER"}
                   or event.kind.startswith(("RESEARCH_", "SPECIALIST_")) or event.kind == 'LEGACY_RESULT')):
            groups[-1].append(event)
        elif groups and event.kind == "ANALYSIS_READY" and groups[-1][0].kind == "ANALYZE":
            groups[-1].append(event)
        else:
            groups.append([event])
            assignment_open = False
    return groups
