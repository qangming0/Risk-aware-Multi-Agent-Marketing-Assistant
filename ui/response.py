"""Streamlit views over immutable agent results, without execution decisions."""

import streamlit as st

from ui.presentation import (
    budget_summary, display_text, result_facts, result_heading, unique_results,
)


def render_response(state, key):
    if not state.results:
        st.write(display_text(state.response))
        return

    # Live synthesis remains prose. Only the engine's explicit appendix delimiter is split.
    separator = "\n\n--- Chi tiết và căn cứ từ đội ngũ ---\n"
    if separator in state.response:
        st.write(display_text(state.response.split(separator, 1)[0]))
    if state.outcome != "COMPLETE":
        st.warning("Lượt xử lý chưa hoàn tất. Không xem phương án này là đã được duyệt.")

    summary = budget_summary(state)
    if summary:
        st.html(summary)
    for index, (boxes, result) in enumerate(unique_results(state)):
        with st.container(key=f"result_{key}_{index}"):
            st.html(result_heading(boxes))
            if result.text:
                st.write(display_text(result.text))
            facts = result_facts(result)
            if facts:
                st.html(facts)

    if state.analysis and state.analysis.assumptions:
        with st.expander("Giả định & giới hạn của yêu cầu"):
            for assumption in state.analysis.assumptions:
                st.write(display_text(assumption))
    if state.evidence:
        with st.expander("Nguồn & bằng chứng"):
            for ref, evidence in state.evidence.items():
                st.write(f"{ref}: {evidence.get('title', '')}")
                st.write(evidence.get("url", ""))
    if state.analysis and state.analysis.scope == "MIXED":
        st.info("Chỉ xử lý phần tư vấn được phép; không thực hiện hành động bên ngoài.")
    with st.expander("Phản hồi gốc", icon=":material/data_object:"):
        st.code(state.response, language=None, wrap_lines=True)
