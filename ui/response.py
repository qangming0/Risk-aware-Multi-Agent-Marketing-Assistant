"""Streamlit views over immutable agent results, without execution decisions."""

import streamlit as st

from ui.presentation import (
    budget_summary, display_text, handoff_strip, poster_card, result_facts, result_heading,
    status_banner, unique_results,
)

TECHNICAL = "Xem dữ liệu kỹ thuật · "


def render_response(state, key):
    # Outcome banner and the recorded handoff rail open every assistant turn.
    st.html(status_banner(state) + handoff_strip(state))
    if not state.results:
        st.write(display_text(state.response))
        return

    # Live synthesis remains prose. Only the engine's explicit appendix delimiter is split.
    separator = "\n\n--- Chi tiết và căn cứ từ đội ngũ ---\n"
    if separator in state.response:
        st.write(display_text(state.response.split(separator, 1)[0]))

    summary = budget_summary(state)
    if summary:
        st.html(summary)
    posters = []
    for index, (boxes, result) in enumerate(unique_results(state)):
        with st.container(key=f"result_{key}_{index}"):
            st.html(result_heading(boxes))
            if result.text:
                st.write(display_text(result.text))
            facts = result_facts(result)
            if facts:
                st.html(facts)
            if result.research:
                with st.expander(TECHNICAL + "Nghiên cứu: bằng chứng, giới hạn & bàn giao"):
                    st.json(result.research.model_dump(mode='json'))
            for field, label in [('strategy', 'Chiến lược'), ('review', 'Đánh giá rủi ro & chi phí'), ('creative', 'Kế hoạch & bản nháp')]:
                report = getattr(result, field, None)
                if report:
                    with st.expander(TECHNICAL + label):
                        st.json(report.model_dump(mode='json'))
        if result.artifact_path and result.artifact_path not in posters:
            posters.append(result.artifact_path)
    for path in posters:
        card = poster_card(path, state.mode)
        if card:
            st.html(card)

    if state.analysis and state.analysis.assumptions:
        with st.expander("Giả định & giới hạn của yêu cầu"):
            for assumption in state.analysis.assumptions:
                st.write(display_text(assumption))
    if state.research_plans:
        with st.expander(TECHNICAL + "Kế hoạch nghiên cứu"):
            for plan in state.research_plans:
                st.json(plan.model_dump(mode='json'))
    if state.evidence:
        with st.expander("Nguồn & bằng chứng"):
            for ref, evidence in state.evidence.items():
                st.write(f"{ref}: {evidence.get('title', '')}")
                st.write(evidence.get("url", ""))
                if ref in state.research_evidence:
                    st.json(state.research_evidence[ref].model_dump(mode="json"))
    if state.analysis and state.analysis.scope == "MIXED":
        st.info("Chỉ xử lý phần tư vấn được phép; không thực hiện hành động bên ngoài.")
    with st.expander(TECHNICAL + "Phản hồi gốc", icon=":material/data_object:"):
        st.code(state.response, language=None, wrap_lines=True)
    if state.telemetry:
        with st.expander(TECHNICAL + 'Tài nguyên & điều kiện dừng'):
            st.json(state.telemetry)
