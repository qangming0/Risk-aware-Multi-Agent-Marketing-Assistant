"""Escaped HTML views over existing engine state; no routing or execution logic."""

import base64
from functools import lru_cache
from html import escape
from pathlib import Path
import re
from marketing_team.models import AGENTS, Box
from ui.theme import BOUNDARY, BRAND, MODE_COPY, PERSONA_BY_KEY, PERSONAS, asset_path

BOX_LABELS = {
    Box.RESEARCH: "Nghiên cứu", Box.STRATEGY: "Chiến lược",
    Box.CONTENT: "Nội dung", Box.IMAGE: "Hình ảnh", Box.RISK: "Rủi ro",
    Box.COST: "Chi phí", Box.CLARIFICATION: "Làm rõ yêu cầu",
    Box.DIRECT: "Phản hồi trực tiếp",
}
# (key, initials, English role, one-line role): derived from the persona table in ui/theme.py.
TEAM = [(p["key"], p["name"][:2], p["name"], p["role"]) for p in PERSONAS]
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
# Vietnamese café-crew titles shown first; English role names stay for traces, report and tests.
AGENT_TITLES = {key: persona["title"] for key, persona in PERSONA_BY_KEY.items()}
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



# Each agent owns one colour (CSS class agent-<id>), used for avatar, rail node, chips and result cards.
CHIP_ROLES = {p["key"]: p["role"] for p in PERSONAS}
BANNERS = {
    "COMPLETE": ("Hoàn tất", "Đội ngũ đã hoàn thành các việc cần làm cho yêu cầu này."),
    "PARTIAL": ("Một phần — chưa xem là đã duyệt", "Lượt xử lý chưa hoàn tất. Không xem phương án này là đã được duyệt."),
    "WAITING": ("Cần thêm thông tin", "Đội ngũ cần bạn bổ sung thông tin trước khi tiếp tục."),
    "BLOCKED": ("Đã chặn — ngoài phạm vi", "Hệ thống chỉ tư vấn và tạo bản nháp, nên không thực hiện yêu cầu này."),
    "RUNNING": ("Đang xử lý", ""),
}
SEGMENT_SLOTS = 4  # Validated warm categorical slots; later cost items share one neutral "other" tone.
HERO_ART = asset_path("hero-cafe.svg")


def icon(name):
    return '<span class="role-icon" aria-hidden="true">' + ICON_NAMES.get(name, "hub") + '</span>'


def glyph(name, css="glyph"):
    return '<span class="' + css + '" aria-hidden="true">' + safe(name) + '</span>'


def agent_class(agent):
    return "agent-" + (agent if agent in AGENT_LABELS else "system")


@lru_cache(maxsize=None)
def svg_data_uri(name):
    """Local SVG asset as a data URI (st.html strips inline <svg>; no runtime CDN)."""
    return "data:image/svg+xml;base64," + base64.b64encode(asset_path(name).read_bytes()).decode("ascii")


def avatar(agent, size=""):
    """Crew avatar: the persona's café illustration, or a neutral glyph for the system."""
    persona = PERSONA_BY_KEY.get(agent)
    inner = (('<img src="' + svg_data_uri(persona["avatar"]) + '" alt="" width="40" height="40">')
             if persona and persona["avatar"] else icon(AGENT_ICONS.get(agent, "system")))
    return ('<span class="avatar ' + agent_class(agent) + (' avatar-' + size if size else '')
            + (' avatar-art' if persona and persona["avatar"] else '') + '">' + inner + '</span>')


def crew_name(agent, css="crew-name"):
    """'Thủ quỹ · Risk & Cost': Vietnamese crew title first, English role small and muted."""
    title = AGENT_TITLES.get(agent)
    english = AGENT_LABELS.get(agent, agent)
    if not title or title == english:
        return '<span class="' + css + '"><b>' + safe(english) + '</b></span>'
    return ('<span class="' + css + '"><b>' + safe(title) + '</b><small lang="en">' + safe(english) + '</small></span>')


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


def segment_class(index):
    return "seg-" + (str(index + 1) if index < SEGMENT_SLOTS else "other")


def budget_meter(costs, budget, legend=False):
    """Proposed allocation against a known, positive reference budget; segments are real cost items."""
    total = sum(cost.amount_vnd for cost in costs)
    scale = max(budget, total)
    over = total > budget
    shown = [(index, cost) for index, cost in enumerate(costs) if cost.amount_vnd > 0]
    segments = ''.join(
        '<span class="meter-segment ' + segment_class(index) + '" style="width:' + f"{cost.amount_vnd * 100 / scale:.2f}"
        + '%" title="' + safe(display_text(cost.item)) + ': ' + format_vnd(cost.amount_vnd) + '"></span>'
        for index, cost in shown)
    marker = ('<span class="meter-limit" style="left:' + f"{budget * 100 / scale:.2f}" + '%"></span>') if over else ''
    share = round(total * 100 / budget)
    caption = (f"Vượt {share - 100}% so với ngân sách tham chiếu" if over
               else f"Đề xuất dùng {share}% ngân sách tham chiếu")
    keys = ''
    if legend and shown:
        keys = ('<ul class="meter-legend">' + ''.join(
            '<li><span class="swatch ' + segment_class(index) + '" aria-hidden="true"></span><span>'
            + safe(display_text(cost.item)) + '</span><b>' + format_vnd(cost.amount_vnd) + '</b></li>'
            for index, cost in shown) + '</ul>')
    return ('<div class="meter' + (' meter-over' if over else '') + '" role="meter" aria-valuemin="0" aria-valuemax="'
            + str(budget) + '" aria-valuenow="' + str(total) + '" aria-label="Tỷ lệ phân bổ ngân sách" aria-valuetext="'
            + safe(caption) + '">' + segments + marker + '</div><p class="meter-caption">'
            + (glyph("warning") if over else '') + safe(caption) + '</p>' + keys)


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
    cells = '<div class="figure figure-main"><span>Đề xuất phân bổ</span><strong>' + format_vnd(total) + '</strong></div>'
    meter = ''
    if format_vnd(budget) != "Chưa xác định":
        cells = '<div class="figure"><span>Ngân sách tham chiếu</span><strong>' + format_vnd(budget) + '</strong></div>' + cells
        balance = budget - total
        cells += ('<div class="figure' + ('' if balance >= 0 else ' figure-over') + '"><span>'
                  + ("Còn lại" if balance >= 0 else "Vượt ngân sách") + '</span><strong>' + format_vnd(abs(balance)) + '</strong></div>')
        if budget > 0:
            meter = budget_meter(result.costs, budget, legend=True)
        else:
            meter = '<p class="meter-caption">Ngân sách tham chiếu là 0 ₫, nên không có tỷ lệ để vẽ.</p>'
    else:
        meter = '<p class="meter-caption">Bạn chưa nêu ngân sách tham chiếu, nên chưa so sánh được.</p>'
    return ('<section class="budget-summary" aria-label="Tóm tắt ngân sách"><div class="card-title">'
            + glyph("account_balance_wallet") + '<h3>Ngân sách đề xuất</h3><span>Strategy đề xuất · Risk &amp; Cost rà soát</span></div>'
            '<div class="budget-figures">' + cells + '</div>' + meter +
            '<p class="budget-note">Phương án tư vấn, không phải khoản tiền đã chi. Căn cứ từng khoản được ghi bên dưới.</p></section>')


def result_heading(boxes):
    agent = AGENTS[boxes[0]]
    title = " & ".join(BOX_LABELS[box] for box in boxes)
    if boxes == [Box.STRATEGY]:
        title = "Đề xuất chiến lược"
    return ('<div class="result-heading ' + agent_class(agent) + '">' + avatar(agent, "sm") + '<h3>'
            + safe(title) + '</h3><span class="agent-chip ' + agent_class(agent) + '">'
            + safe(AGENT_TITLES.get(agent, "")) + ' · <span lang="en">' + safe(AGENT_LABELS[agent]) + '</span></span></div>')


def result_facts(result):
    sections = []
    if result.costs:
        rows = ''.join('<li><div><strong>' + safe(display_text(cost.item)) + '</strong><span>'
                       + safe(BASIS_LABELS.get(cost.basis, cost.basis)) + ' / '
                       + safe(ENUM_LABELS.get(cost.necessity, cost.necessity)) + '</span></div><b>'
                       + format_vnd(cost.amount_vnd) + '</b></li>' for cost in result.costs)
        sections.append('<section class="result-fact"><h4>Chi phí đề xuất</h4><ul class="cost-items">' + rows + '</ul></section>')
    if result.risks:
        rows = []
        for risk in result.risks:
            level = '<span class="risk-level">' + glyph("shield") + safe(RISK_LABELS.get(risk.level, risk.level)) + '</span>'
            issue = '<span class="risk-issue">' + safe(display_text(risk.issue)) + '</span>'
            if risk.mitigation:
                rows.append('<li><details class="risk-chip risk-' + safe(risk.level.lower()) + '"><summary>' + level + issue
                            + '</summary><p class="risk-mitigation"><b>Cách giảm thiểu:</b> ' + safe(display_text(risk.mitigation)) + '</p></details></li>')
            else:
                rows.append('<li><div class="risk-chip risk-' + safe(risk.level.lower()) + '"><div class="risk-row">' + level + issue + '</div></div></li>')
        sections.append('<section class="result-fact"><h4>Rủi ro & cách giảm thiểu</h4><ul class="risk-items">' + ''.join(rows) + '</ul></section>')
    if result.assumptions:
        sections.append('<section class="result-fact assumptions"><h4>Giả định</h4><ul>'
                        + ''.join('<li>' + safe(display_text(item)) + '</li>' for item in result.assumptions) + '</ul></section>')
    if result.assessment:
        sections.append('<section class="result-fact assessment"><h4>Kết luận đánh giá</h4><p>'
                        + safe(ASSESSMENT_LABELS.get(result.assessment, result.assessment)) + '</p></section>')
    if result.feedback:
        sections.append('<section class="result-fact"><h4>Phản hồi của agent</h4><p>' + safe(display_text(result.feedback)) + '</p></section>')
    return '<div class="result-facts">' + ''.join(sections) + '</div>' if sections else ''


def poster_card(path, mode):
    """Inline thumbnail of an artifact file that exists; never a placeholder for a missing file."""
    path = Path(path)
    kinds = {".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".webp": "image/webp"}
    if not path.is_file() or path.suffix.lower() not in kinds:
        return ""
    data = base64.b64encode(path.read_bytes()).decode("ascii")
    note = "Ảnh minh họa của chế độ thử (Mock)" if mode == "mock" else "Bản nháp từ AI thật (Live)"
    return ('<figure class="poster-card"><img src="data:' + kinds[path.suffix.lower()] + ';base64,' + data
            + '" alt="Bản nháp hình ảnh (' + safe(note) + ')" width="160" height="160" loading="lazy">'
            '<figcaption><b>Bản nháp hình ảnh</b><span>' + safe(note) + '</span>'
            '<span class="poster-hint">' + glyph("open_in_full") + 'Phóng to hoặc tải ở tab Sản phẩm (bật “Xem đội ngũ làm gì”)</span>'
            '</figcaption></figure>')


def value(item):
    return item.value if hasattr(item, "value") else str(item)


def safe(item):
    return escape(str(item), quote=True)


def is_mock(mode):
    return str(mode).startswith("Mock")


def mode_pill(mode):
    """Always-visible disclosure: simulated data in Mock, possible API cost in Live."""
    key = "mock" if is_mock(mode) else "live"
    copy = MODE_COPY[key]
    return ('<span class="mode-chip mode-' + key + '">' + glyph("science" if key == "mock" else "bolt")
            + '<span><b>' + safe(copy["pill"]) + '</b> · ' + safe(copy["detail"]) + '</span></span>')


def mode_note(mode):
    """The same disclosure, repeated under the composer."""
    return '<div class="composer-note" role="note">' + mode_pill(mode) + '</div>'


def mode_label(option):
    """format_func for the mode radio: option values stay 'Mock (không API)' / 'Live (API thật)'."""
    return MODE_COPY["mock" if is_mock(option) else "live"]["option"]


def brand_mark(size=40):
    return ('<img class="brand-mark" src="' + svg_data_uri(BRAND["mascot"]) + '" alt="" width="' + str(size)
            + '" height="' + str(size) + '">')


def brand_block():
    """Sidebar brand: mascot, product name and tagline from BRAND."""
    return ('<div class="brand">' + brand_mark() + '<div><span class="brand-name">' + safe(BRAND["name"])
            + '</span><span class="brand-sub">' + safe(BRAND["tagline"]) + '</span></div></div>')


def brand_footer():
    return '<p class="brand-footer">' + safe(BRAND["footer"]) + '</p>'


def mode_explainer():
    return ('<p class="mode-explainer">Chế độ thử dùng dữ liệu, nguồn và ảnh minh họa có sẵn để bạn xem cách đội ngũ làm việc; '
            'câu chữ là mẫu cố định nên không trả lời riêng cho yêu cầu của bạn; '
            'đây không phải kết quả AI thật và không tốn phí. Khi chọn AI thật, ứng dụng gọi OpenAI, Groq hoặc Gemini '
            'đã cấu hình (khảo sát cần Tavily, chỉ OpenAI tạo được ảnh) và có thể phát sinh phí.</p>')


def workspace_header(mode, state):
    """Slim top bar: brand, mode disclosure and the advisory boundary. Not a heading."""
    return ('<header class="top-bar"><span class="top-brand">' + brand_mark(28) + '<span>' + safe(BRAND["name"]) + '</span></span>'
            '<div class="workspace-meta">' + mode_pill(mode) + '<p class="boundary">' + glyph("verified_user")
            + '<span>' + safe(BOUNDARY) + '</span></p></div></header>')


def hero_art():
    return ('<img class="hero-art" src="' + svg_data_uri("hero-cafe.svg") + '" width="420" height="220" '
            'alt="Minh họa: quầy quán cà phê với bảng menu, chậu cây và đội 5 trợ lý hình tách cà phê">')


def team_chips():
    return ('<ul class="team-chips" aria-label="Đội ngũ của quán">' + ''.join(
        '<li class="team-chip ' + agent_class(agent) + '">' + avatar(agent) + '<span class="team-chip-text">'
        + crew_name(agent) + '<span class="team-chip-role">' + safe(CHIP_ROLES[agent]) + '</span></span></li>'
        for agent, _, name, _ in TEAM) + '</ul>')


def empty_conversation():
    return ('<div class="empty-conversation"><section class="hero"><div class="hero-text">'
            '<h1>Chào bạn 👋 Hôm nay quán mình cần gì?</h1>'
            '<p>' + safe(BRAND["name"]) + ' là đội 5 trợ lý cùng lên kế hoạch, soát chi phí và rủi ro, '
            'rồi đưa bạn bản nháp để duyệt.</p></div>' + hero_art() + '</section>'
            '<section class="team" aria-label="Đội ngũ của quán"><p class="section-label">Đội ngũ của quán</p>' + team_chips() + '</section>'
            '<p class="section-label starter-label">Hôm nay quán muốn làm gì?</p></div>')


def starter_card(label, prompt, icon_name):
    """Café scenario card. icon_name is a scene illustration in ui/assets/scenes/ or a Material glyph."""
    scene = asset_path("scenes/" + str(icon_name) + ".svg")
    art = (('<img class="starter-art" src="' + svg_data_uri("scenes/" + icon_name + ".svg") + '" alt="" width="56" height="56">')
           if scene.is_file() else '<span class="starter-icon">' + glyph(icon_name) + '</span>')
    return ('<div class="starter-card">' + art + '<div class="starter-text"><h3>' + safe(label) + '</h3>'
            '<p title="' + safe(prompt) + '">“' + safe(prompt) + '”</p></div></div>')


def inspector_explainer():
    steps = [("groups", "Ai đã làm gì", "Từng trợ lý nhận việc gì, bàn giao cho ai, ai yêu cầu sửa lại."),
             ("account_balance_wallet", "Ngân sách được chia thế nào", "Tổng đề xuất so với ngân sách bạn nêu, từng khoản một."),
             ("shield", "Rủi ro cần lưu ý", "Những điểm Thủ quỹ thấy chưa chắc chắn và cách giảm thiểu.")]
    return ('<section class="explainer"><p class="explainer-lead">Sau khi bạn gửi yêu cầu, bảng này cho thấy</p><ol>'
            + ''.join('<li><span class="explainer-icon">' + glyph(name) + '</span><div><b>' + safe(title) + '</b><span>'
                      + safe(text) + '</span></div></li>' for name, title, text in steps)
            + '</ol></section>')


def empty_tab(text):
    return '<p class="empty-tab">' + glyph("hourglass_empty") + safe(text) + '</p>'


def status_banner(state):
    """Outcome banner for one turn: tone, label and counts all read from State."""
    if not state:
        return ""
    outcome = value(state.outcome)
    title, text = BANNERS.get(outcome, (STATUS_LABELS.get(outcome, outcome), ""))
    kind = tone(outcome)
    counts = ' · '.join(f"{count} {label}" for count, label in collaboration_counts(state))
    return ('<section class="status-banner banner-' + kind + '" role="status">' + glyph(TONE_GLYPHS[kind], "glyph banner-glyph")
            + '<div><strong>' + safe(title) + '</strong>' + ('<p>' + safe(text) + '</p>' if text else '')
            + ('<span class="banner-counts">' + safe(counts) + '</span>' if counts else '') + '</div></section>')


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
        rows.append('<li class="' + ("is-active" if active else "is-idle") + ' ' + agent_class(agent) + '">' + avatar(agent, "sm")
                    + '<div class="agent-name"><span class="agent-title">' + safe(AGENT_TITLES[agent]) + '</span> <small lang="en">' + name
                    + '</small><span class="agent-state" title="'
                    + ("Đã tham gia lượt này" if active else "Chưa tham gia") + '">' + safe(note) + '</span></div></li>')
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


HOP_GLYPHS = {"revision": "u_turn_left", "reroute": "alt_route", "end": "flag", "blocked": "block", "waiting": "schedule"}


def handoff_strip(state):
    """Per-turn rail: the real sequence of handoffs, reviews and synthesis, with the outcome."""
    if not state or not state.events:
        return ""
    items = []
    for kind, agent, text, status, step in handoff_hops(state):
        who = AGENT_LABELS.get(agent, agent)
        title = AGENT_TITLES.get(agent, who)
        by = safe(title) + ('' if title == who else ' · <span lang="en">' + safe(who) + '</span>')
        if kind in ("start", "agent"):
            mark = avatar(agent)
            body = crew_name(agent, "hop-who") + '<span class="hop-what">' + safe(text) + '</span>'
        elif kind in ("revision", "reroute"):
            mark = '<span class="avatar avatar-loop">' + glyph(HOP_GLYPHS[kind]) + '</span>'
            body = '<span class="hop-what">' + safe(text) + '</span><span class="hop-by">bởi ' + by + '</span>'
        else:
            mark = '<span class="avatar avatar-' + kind + '">' + glyph(HOP_GLYPHS[kind]) + '</span>'
            body = ('<span class="hop-what">' + safe(text) + '</span>'
                    + ('<span class="hop-by">' + by + '</span>' if kind != "end" else ''))
        badge = ('<span class="hop-status">' + status_badge(status) + '</span>'
                 if status and kind in ("agent", "end") else '<span class="hop-status"></span>')
        items.append('<li class="hop hop-' + kind + ' ' + agent_class(agent) + '">' + ticket(step)
                     + '<span class="hop-mark">' + mark + '</span><span class="hop-body">' + body + '</span>' + badge + '</li>')
    outcome = value(state.outcome)
    return ('<section class="turn-overview" aria-label="Luồng phối hợp"><div class="turn-overview-head">'
            '<h3>Luồng phối hợp · đội ngũ đã phối hợp thế nào</h3>' + status_badge(outcome) + '</div>'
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
        rows.append('<details class="requirement"><summary><span class="requirement-icon ' + agent_class(AGENTS[box]) + '" title="' + f'{index:02}' + '">'
                    + icon(box.value) + '</span><span class="requirement-name">' + BOX_LABELS[box]
                    + '<small class="execution-status execution-' + safe(status.lower()) + ' tone-' + tone(status) + '">'
                    + '<span class="dot" aria-hidden="true"></span>'
                    + safe(STATUS_LABELS.get(status, "Chưa phân tích")) + '</small></span>'
                    '<span class="need need-' + need.lower() + '">'
                    + safe(NEED_LABELS.get(need, "—")) + '</span></summary>'
                    '<div class="requirement-detail">' + body + '</div></details>')
    return ('<div class="ledger-heading"><span>Việc cần làm</span><span>Mức độ cần thiết</span></div>'
            '<div class="requirement-ledger">' + ''.join(rows) + '</div>'
            '<p class="ledger-note">Mức độ cần thiết và trạng thái thực hiện được theo dõi riêng.</p>')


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
        rows.append('<li class="timeline-group ' + kind + ' ' + agent_class(agent) + '"><div class="timeline-identity">' + ticket(first.step)
                    + avatar(agent, "xs") + crew_name(agent, "timeline-who")
                    + '<small>Bước ' + steps + '</small></div><div class="timeline-heading"><h3>'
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
