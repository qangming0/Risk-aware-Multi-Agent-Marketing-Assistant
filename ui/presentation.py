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
              "clarification": "help_outline", "direct_response": "reply", "coordinator": "hub"}
AGENT_ICONS = {"coordinator": "coordinator", "research": "research", "strategy": "strategy",
               "creative": "content", "risk_cost": "risk", "system": "coordinator"}


def icon(name):
    return '<span class="role-icon" aria-hidden="true">' + ICON_NAMES.get(name, "hub") + '</span>'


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


def budget_summary(state):
    if not state:
        return ""
    # Strategy is the canonical allocation; never add its costs to a duplicate review.
    result = state.results.get(Box.STRATEGY) or state.results.get(Box.COST)
    if not result or not result.costs or any(format_vnd(cost.amount_vnd) == "Chưa xác định" for cost in result.costs):
        return ""
    total = sum(cost.amount_vnd for cost in result.costs)
    budget = state.analysis.budget_vnd if state.analysis else None
    cells = '<div><span>Tổng đề xuất</span><strong>' + format_vnd(total) + '</strong></div>'
    if format_vnd(budget) != "Chưa xác định":
        cells = '<div><span>Ngân sách tham chiếu</span><strong>' + format_vnd(budget) + '</strong></div>' + cells
        balance = budget - total
        cells += '<div><span>' + ("Chưa phân bổ" if balance >= 0 else "Vượt ngân sách") + '</span><strong>' + format_vnd(abs(balance)) + '</strong></div>'
    return ('<section class="budget-summary" aria-label="Tóm tắt ngân sách"><h3>Ngân sách đề xuất</h3>'
            '<div class="budget-figures">' + cells + '</div>'
            '<p>Phương án tư vấn, không phải khoản tiền đã chi. Căn cứ từng khoản được ghi bên dưới.</p></section>')


def result_heading(boxes):
    agent = AGENTS[boxes[0]]
    title = " & ".join(BOX_LABELS[box] for box in boxes)
    if boxes == [Box.STRATEGY]:
        title = "Đề xuất chiến lược"
    return ('<div class="result-heading">' + icon(AGENT_ICONS[agent]) + '<h3>'
            + safe(title) + '</h3><span>'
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
    return ('<header class="workspace-header"><div class="workspace-path">'
            '<span>Workspace</span><span aria-hidden="true">/</span>'
            '<h1>Marketing</h1></div><div class="workspace-meta">'
            '<span class="mode-tag">' + ("Mock" if mode.startswith("Mock") else "Live")
            + '</span><span>Chỉ tư vấn</span></div></header>')


def empty_conversation():
    return ('<div class="empty-conversation"><h2>Marketing cho<br>quán cà phê của bạn</h2>'
            '<p>Một yêu cầu. Đội ngũ phân tích, lập kế hoạch và tạo bản nháp.</p></div>')


def agent_roster(state):
    used = {event.agent for event in state.events} if state else set()
    rows = []
    for agent, initials, name, description in TEAM:
        active = agent in used
        rows.append('<li><span class="agent-avatar">' + icon(AGENT_ICONS[agent]) + '</span>'
                    '<div class="agent-name">' + name + '<span>' + description + '</span></div>'
                    '<span class="agent-state" title="' + ("Đã tham gia lượt này" if active else "Chưa tham gia")
                    + '">' + ("Đã tham gia" if active else "Chưa tham gia") + '</span></li>')
    return '<ul class="agent-roster">' + ''.join(rows) + '</ul>'


def run_summary(state):
    if not state:
        return ('<div class="run-summary"><span class="run-status">Chưa có lượt xử lý</span>'
                '<p>Gửi yêu cầu để xem cách đội ngũ phối hợp.</p></div>')
    outcome = value(state.outcome)
    goal = state.analysis.goal if state.analysis else state.query
    return ('<div class="run-summary"><span class="run-status state-' + outcome.lower() + '">'
            + safe(STATUS_LABELS.get(outcome, outcome)) + '</span><p>' + safe(goal)
            + '</p><span class="run-count">' + str(len(state.events)) + ' sự kiện được ghi nhận</span></div>')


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
                    + '<small class="execution-status execution-' + safe(status.lower()) + '">'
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
        if first.kind == "FINALIZE":
            status = STATUS_LABELS.get(first.detail, first.detail)
        outcome = '<span class="timeline-status">' + safe(status) + '</span>' if status else ''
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
        rows.append('<li class="timeline-group"><div class="timeline-identity">'
                    + icon(AGENT_ICONS.get(agent, "coordinator")) + '<span>' + safe(AGENT_LABELS.get(agent, agent))
                    + '</span><small>Bước ' + steps + '</small></div><div class="timeline-heading"><h3>'
                    + safe(title) + '</h3>' + outcome + '</div>' + ''.join(actions)
                    + '<details class="event-disclosure"><summary>' + str(len(group))
                    + ' sự kiện gốc</summary><ol>' + raw + '</ol></details></li>')
    counts = [("DELEGATE", "lượt giao việc"), ("REVISION", "lần yêu cầu sửa"), ("REROUTE", "lần phối hợp bổ trợ")]
    overview = ''.join('<span>' + str(count) + ' ' + label + '</span>' for kind, label in counts
                       if (count := sum(event.kind == kind for event in state.events)))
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
