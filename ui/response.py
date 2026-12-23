"""Streamlit views over immutable agent results, without execution decisions.

The chat shows only the answer: banner (except when COMPLETE), questions, the answer,
itemised budget, risks and conditions, and the poster with its own download button.
Everything technical is rendered in the right panel by render_technical().
"""
from html import escape
from pathlib import Path

import streamlit as st

from marketing_team import pricing
from marketing_team.live_config import stop_message
from marketing_team.owner_answer import owner_headline, owner_order, owner_sources, owner_status, owner_view
from ui.presentation import (
    budget_summary, display_text, poster_card, result_facts, result_heading, status_banner, unique_results,
)

TECHNICAL = "Xem dữ liệu kỹ thuật · "
CATEGORY_LABELS = {
    'structured_output': 'mô hình trả về JSON không đúng cấu trúc', 'schema': 'nhà cung cấp từ chối schema hoặc không sinh được JSON hợp lệ',
    'rate_limit': 'vượt hạn mức tốc độ (429)', 'quota': 'hết hạn mức trong ngày', 'authentication': 'key không hợp lệ',
    'unsupported_model': 'model không có hoặc không hỗ trợ', 'network': 'lỗi mạng hoặc hết thời gian chờ',
    'server': 'máy chủ nhà cung cấp lỗi', 'request': 'yêu cầu không hợp lệ', 'response': 'phản hồi không đọc được',
    'pacing_limit': 'một yêu cầu vượt hạn mức token mỗi phút', 'deadline': 'hết thời gian của lượt',
}


def _plain(items):
    return '<ul>' + ''.join('<li>' + escape(display_text(item)) + '</li>' for item in items) + '</ul>'


def render_response(state, key):
    product = getattr(state, 'product', None) or {}
    if state.outcome != 'COMPLETE':
        st.html(status_banner(state, owner_headline(state) if product.get('owner_view') else None))
    notice = stop_message(state)
    if notice:
        st.warning(notice)
    if product.get('pending') and state.outcome == 'WAITING':
        st.html('<section class="product-questions"><h3>Đội ngũ cần bạn cho biết thêm</h3><ol>'
                + ''.join('<li>' + escape(q) + '</li>' for q in product.get('questions', [])) + '</ol>'
                '<p>Trả lời ngay trong ô chat. Nếu chưa có số liệu, hãy trả lời “không có số liệu”.</p></section>')
    if not state.results:
        if not (product.get('pending') and state.outcome == 'WAITING'):
            st.write(display_text(state.response))
        return

    # Live synthesis remains prose. Only the engine's explicit appendix delimiter is split.
    separator = "\n\n--- Chi tiết và căn cứ từ đội ngũ ---\n"
    if separator in state.response:
        st.write(display_text(state.response.split(separator, 1)[0]))

    # Product turns show the owner's version; the untouched text is in the right panel.
    owner = bool(product.get('owner_view'))
    if owner and owner_status(state):
        st.write(display_text(owner_status(state).replace('\n', '\n\n')))

    draft = product.get('pending') and state.outcome == 'WAITING'
    if draft:
        st.html('<p class="draft-label">Bản nháp kế hoạch, <b>chưa được duyệt</b>. Poster sẽ được tạo sau khi bạn trả lời.</p>')
    summary = budget_summary(state)
    if summary:
        st.html(summary)
    reserve = _reserve(state)
    if reserve:
        st.html('<p class="budget-reserve">Dự phòng chưa phân bổ: <b>' + escape(pricing.format_vnd(reserve)) + '</b></p>')
    posters, notes_shown = [], False
    groups = unique_results(state)
    for index, (boxes, result) in enumerate(owner_order(groups) if owner else groups):
        if owner:
            if result.research and not notes_shown:
                _render_notes(state, product)  # Conditions and open points belong to the plan, before the research behind it.
                notes_shown = True
            result = owner_view(result, state)
        with st.container(key=f"result_{key}_{index}"):
            st.html(result_heading(boxes))
            if result.text:
                st.write(display_text(result.text))
            facts = result_facts(result)
            if facts:
                st.html(facts)
        if result.artifact_path and result.artifact_path not in posters:
            posters.append(result.artifact_path)
    if not notes_shown:
        _render_notes(state, product)
    for index, path in enumerate(posters):
        card = poster_card(path, state.mode)
        if card:
            st.html(card)
            file = Path(path)
            st.download_button("Tải hình ảnh", file.read_bytes(), file.name, "image/png",
                               key=f"poster_{key}_{index}", icon=":material/download:")
    sources = owner_sources(state) if owner else state.evidence
    if sources:
        with st.expander("Nguồn tham khảo"):
            for ref, evidence in sources.items():
                st.write(f"{ref}: {evidence.get('title', '')}")
                st.write(evidence.get("url", ""))
    if state.analysis and state.analysis.scope == "MIXED":
        st.info("Chỉ xử lý phần tư vấn được phép; không thực hiện hành động bên ngoài.")


def _render_notes(state, product):
    conditions = _conditions(state)
    if conditions:
        st.html('<section class="product-conditions"><h4>Điều kiện để chấp nhận phương án</h4>' + _plain(conditions) + '</section>')
    if product.get('measure'):
        from marketing_team.product import measure_items
        st.html('<section class="product-conditions"><h4>Cần đo trong lúc chạy thử, vì chưa ai biết trước</h4>' + _plain(measure_items(state)) + '</section>')
    if product.get('unconfirmed'):
        st.html('<section class="product-unconfirmed"><h4>Đang dùng giả định, chưa được xác nhận</h4>'
                + _plain(product['unconfirmed']) + '</section>')


def _reserve(state):
    if not getattr(state, 'product', None):
        return None
    from marketing_team.product import reserve_vnd
    return reserve_vnd(state)


def _conditions(state):
    from marketing_team.product import conditions_text
    text = conditions_text(state)
    return [line[2:] for line in text.splitlines()[1:]] if text else []


def provider_failures(state):
    """Readable provider and validation failures for the technical panel."""
    rows = []
    for index, record in enumerate((state.telemetry or {}).get('provider_records', []), 1):
        if record.get('outcome') == 'valid':
            continue
        diagnostic = record.get('diagnostic') or {}
        validation = record.get('validation') or {}
        category = diagnostic.get('category') or validation.get('category') or record.get('outcome', 'lỗi')
        label = CATEGORY_LABELS.get(category, category)
        details = [diagnostic.get('sanitized_error_message', '')]
        for error in (validation.get('errors') or [])[:3]:
            path = '.'.join(str(part) for part in error.get('path', []))
            details.append((error.get('constraint') or error.get('code') or 'lỗi') + (' tại ' + path if path else ''))
        detail = '; '.join(d for d in details if d)
        rows.append(f"Lần gọi {index} ({record.get('schema', '?')}, {'lần sửa' if record.get('phase') == 'repair' else 'lần đầu'}): "
                    + label + (f" — {detail}" if detail else ''))
    for event in state.events:
        if event.kind.endswith('FAILED') or event.kind in ('IMAGE_PARTIAL', 'FEEDBACK_REJECTED'):
            rows.append(f"Bước {event.step} · {event.kind} · {event.agent}: {event.detail}")
    return rows


def render_technical(state):
    """Everything technical for the latest turn, in the right panel."""
    failures = provider_failures(state)
    if failures:
        with st.expander("Lỗi từ nhà cung cấp & kiểm tra dữ liệu", expanded=False):
            for row in failures:
                st.write(display_text(row))
    for boxes, result in unique_results(state):
        if result.research:
            with st.expander(TECHNICAL + "Nghiên cứu: bằng chứng, giới hạn & bàn giao"):
                st.json(result.research.model_dump(mode='json'), expanded=False)
        for field, label in [('strategy', 'Chiến lược'), ('review', 'Đánh giá rủi ro & chi phí'), ('creative', 'Kế hoạch & bản nháp')]:
            report = getattr(result, field, None)
            if report:
                with st.expander(TECHNICAL + label):
                    st.json(report.model_dump(mode='json'), expanded=False)
    if state.research_plans:
        with st.expander(TECHNICAL + "Kế hoạch nghiên cứu"):
            for plan in state.research_plans:
                st.json(plan.model_dump(mode='json'), expanded=False)
    if state.analysis and state.analysis.assumptions:
        with st.expander("Giả định & giới hạn của yêu cầu"):
            for assumption in state.analysis.assumptions:
                st.write(display_text(assumption))
    with st.expander(TECHNICAL + "Phản hồi gốc", icon=":material/data_object:"):
        st.code((getattr(state, 'product', None) or {}).get('technical_response') or state.response, language=None, wrap_lines=True)
    if state.telemetry:
        with st.expander(TECHNICAL + 'Tài nguyên & điều kiện dừng'):
            st.json(state.telemetry, expanded=False)


def turn_cost_html(cost, session_total=None):
    """API cost of one turn, shown once under the answer; separate from the marketing budget."""
    if cost.get('mock'):
        return '<p class="turn-cost">Chi phí API lượt này: <b>0 đ, không gọi API</b> (chế độ thử).</p>'
    parts = [f"{cost['requests']} lần gọi AI", f"{cost['input_tokens']:,} token vào / {cost['output_tokens']:,} token ra".replace(',', '.'),
             f"{cost['searches']} lần tìm kiếm", f"{cost['images']} ảnh"]
    if cost.get('images_failed_may_be_billed'):
        parts.append(f"{cost['images_failed_may_be_billed']} ảnh lỗi có thể vẫn bị tính phí")
    session = ('; cả phiên: <b>' + escape(pricing.format_vnd(session_total)) + '</b>') if session_total is not None else ''
    return ('<p class="turn-cost">Chi phí API lượt này: <b>' + escape(pricing.format_vnd(cost['total_vnd'])) + '</b>' + session
            + ' (' + escape(cost['label']) + ') · ' + escape(' · '.join(parts)) + '</p>')
