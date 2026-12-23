"""Streamlit workspace. Agent execution remains owned by marketing_team.engine."""

import os
from pathlib import Path

import streamlit as st

from marketing_team.engine import Engine
from ui.presentation import (
    BOX_LABELS, agent_roster, brand_block, brand_footer, budget_brief, display_text, empty_conversation,
    empty_tab, handoff_strip, inspector_explainer, mode_explainer, mode_label, mode_note,
    requirement_ledger, run_summary, starter_card, trace_timeline, workspace_header,
)
from ui.response import render_response, render_technical, turn_cost_html
from ui.live import finish_live_turn, live_settings_html, live_turn_plan, next_turn_html
from ui.recordings import list_recordings, load_recording, recording_banner
from ui.scroll import scroll_to_answer
from ui.theme import BRAND, PERSONA_BY_KEY, asset_path, css_variables

st.set_page_config(
    page_title=BRAND["page_title"], page_icon=str(asset_path(BRAND["mascot"])), layout="wide",
    initial_sidebar_state="auto",
)
st.set_option("client.toolbarMode", "minimal")
# Design tokens (ui/theme.py) as CSS custom properties, then the stylesheet that only uses var(--…).
st.html("<style>" + css_variables() + "</style>")
st.html(Path(__file__).parent / "ui" / "workspace.css")

# (button key suffix — kept for tests and the demo guide, café scenario title, prompt sent, illustration, slug)
PROMPTS = [
    ("Viết nội dung", "Viết bài giới thiệu món mới", "Viết caption giới thiệu cà phê muối", "new-drink", "content"),
    ("Lập kế hoạch", "Kế hoạch tăng khách, 5 triệu", "Lập kế hoạch marketing ngân sách 5 triệu và tạo poster", "plan", "plan"),
    ("Nghiên cứu thị trường", "Tìm hiểu khách quanh quán", "Nghiên cứu thị trường cà phê", "neighbourhood", "research"),
]
COORDINATOR_AVATAR = str(asset_path(PERSONA_BY_KEY["coordinator"]["avatar"]))
COORDINATOR_INTERFACE = globals().get('COORDINATOR_INTERFACE', 'guided-v2')
# Product rules and app Live settings apply only to the supervisor UI.
PRODUCT_RULES = COORDINATOR_INTERFACE == 'supervisor-v2'
MODES = ["Mock (không API)", "Live (API thật)"]
DEFAULT_MODE = 1 if os.environ.get("CAFECREW_DEFAULT_MODE", "").strip().lower() == "live" else 0


def new_session():
    st.session_state["state"] = None
    st.session_state["messages"] = []
    # API spending is tracked for the whole browser session, across conversations.
    st.session_state.setdefault("session_cost_vnd", 0)
    for key in ("pending_query", "scroll_to", "recording"):
        st.session_state.pop(key, None)


def show_recording(path):
    """A saved Live turn as its own conversation. Nothing is sent."""
    recorded = load_recording(path)
    if recorded is None:
        return
    new_session()
    st.session_state.update(state=recorded, recording=str(path), scroll_to=1, messages=[
        {"role": "user", "text": recorded.query},
        {"role": "assistant", "text": recorded.response, "result": recorded, "recording": str(path)}])


def choose_prompt(query):
    st.session_state["pending_query"] = query


@st.dialog("Bản nháp hình ảnh", width="large")
def preview_image(path, mode):
    st.image(str(path), width="stretch")
    st.caption("Ảnh minh họa của chế độ thử (Mock)" if mode == "mock" else "Bản nháp từ AI thật (Live)")


with st.sidebar:
    st.html(brand_block())
    st.button("Cuộc trò chuyện mới", icon=":material/add:", type="primary",
              on_click=new_session, width="stretch", key="new_session")
    st.html('<div class="sidebar-label">Cuộc trò chuyện hiện tại</div>')
    messages = st.session_state.get("messages", [])
    st.caption(messages[0]["text"][:100] if messages else "Chưa có yêu cầu")
    st.html('<div class="sidebar-label">' + ("Đội ngũ trong lượt này" if st.session_state.get("state") else "Đội ngũ của quán") + '</div>')
    st.html(agent_roster(st.session_state.get("state")))
    st.html('<div class="sidebar-note"><strong>Chỉ tư vấn và tạo bản nháp</strong>'
            '<p>Không đăng bài, chạy quảng cáo hoặc chi tiền.</p></div>')
    with st.expander("Chế độ thử là gì?", icon=":material/info:"):
        st.html(mode_explainer())
    with st.expander("Cài đặt nâng cao", expanded=False, icon=":material/tune:"):
        # Option VALUES stay "Mock (không API)" / "Live (API thật)"; only the displayed text is friendlier.
        mode = st.radio("Chạy bằng", MODES, index=DEFAULT_MODE, format_func=mode_label,
                        on_change=new_session)
        recommend = st.checkbox("Làm thêm cả việc nên làm (không bắt buộc)", False,
                                help="Ngoài những việc bắt buộc, đội ngũ làm thêm các việc được đánh giá là nên có. "
                                     "Lượt xử lý sẽ lâu hơn một chút.")
        if PRODUCT_RULES:
            # Readiness and cost limits only; key values are never read into the page.
            st.html(live_settings_html(st.session_state.get("session_cost_vnd", 0)))
    st.html(brand_footer())

if st.session_state.get("mode") != mode:
    new_session()
    st.session_state["mode"] = mode

state = st.session_state.get("state")
with st.container(key="workspace_top"):
    title, view = st.columns([4, 1], gap="small", vertical_alignment="center")
    with title:
        st.html(workspace_header(mode, state))
    with view:
        show_inspector = st.toggle("Xem đội ngũ làm gì", value=False, key="show_inspector")

# The technical panel is always rendered (tests read its tabs, image and table); when the
# toggle is off CSS hides its column and the conversation takes the full width.
conversation, inspector = st.columns([1.6, 1] if state else [2.2, 1], gap="large")
if not show_inspector:
    st.html("<style>div[data-testid='stColumn']:has(.st-key-inspector){display:none}"
            "div[data-testid='stColumn']:has(.st-key-conversation){flex:1 1 100%;width:100%;max-width:100%}</style>")
with conversation:
    with st.container(key="conversation"):
        messages = st.session_state.get("messages", [])
        if not messages:
            # Empty state flows with the page: no fixed-height scroller, hero fully visible on load.
            with st.container(key="welcome"):
                st.html(empty_conversation())
                for column, (key, title, prompt, art, slug) in zip(st.columns(3, gap="small"), PROMPTS):
                    with column:
                        with st.container(key="card_" + slug):
                            st.html(starter_card(title, prompt, art))
                            st.button("Thử ngay →", help=prompt, on_click=choose_prompt,
                                      args=(prompt,), width="stretch", key="prompt_" + key)
                if PRODUCT_RULES:
                    recorded_turns = list_recordings()
                    if recorded_turns:
                        with st.expander("Xem bản ghi các lượt chạy AI thật (không gọi API)", icon=":material/history:"):
                            for number, (title, path) in enumerate(recorded_turns):
                                st.button(title, on_click=show_recording, args=(path,), key=f"recording_{number}", width="stretch")
        else:
            # Only a conversation scrolls; its height is set in CSS (calc on 100dvh) and Streamlit keeps it at the newest turn.
            with st.container(key="message_history", height=520, border=False):
                for index, message in enumerate(messages):
                    is_user = message["role"] == "user"
                    with st.container(key=f"answer_{index}"), st.chat_message(
                            message["role"], avatar=":material/person:" if is_user else COORDINATOR_AVATAR):
                        st.html('<div class="message-author">' + ("Bạn" if is_user else "Quản lý quán tổng hợp") + '</div>')
                        if message.get("recording"):
                            st.html(recording_banner(message["recording"]))
                        if not is_user and message.get("result"):
                            render_response(message["result"], str(index))
                            if message.get("cost") is not None:
                                st.html(turn_cost_html(message["cost"], message.get("session_cost_vnd")))
                        elif not is_user and message.get("notice"):
                            st.warning(message["text"])
                        else:
                            st.write(message["text"] if is_user else display_text(message["text"]))
            newest = st.session_state.pop("scroll_to", None)
            if newest is not None:
                scroll_to_answer(newest)
        st.html('<div class="composer-label" id="composer-label">Bạn cần đội ngũ làm gì?</div>')
        query = st.chat_input("Ví dụ: Lập kế hoạch tăng khách buổi chiều, ngân sách 5 triệu…", key="composer")
        st.html(mode_note(mode))
        if PRODUCT_RULES and mode.startswith("Live"):
            st.html(next_turn_html())

if inspector is not None:
    with inspector, st.container(key="inspector"):
        st.html('<div class="region-heading"><h2>Đội ngũ đã làm gì</h2></div>')
        if state:
            st.html(run_summary(state))
            overview = handoff_strip(state) + budget_brief(state)
            if overview:
                st.html(overview)
            render_technical(state)
        else:
            st.html(inspector_explainer())
        requirements, activity, artifacts = st.tabs(["Yêu cầu", "Tiến trình", "Sản phẩm"])
        with requirements:
            if state and state.analysis:
                st.html(requirement_ledger(state))
                with st.expander("Xem dữ liệu kỹ thuật · phân tích & giả định", icon=":material/data_object:"):
                    st.json(state.analysis.model_dump(mode="json"), expanded=False)
            elif state:
                st.html(empty_tab("Yêu cầu dừng trước bước phân tích, nên chưa có việc nào được giao."))
            else:
                st.html(empty_tab("Các việc đội ngũ cần làm sẽ hiện ở đây."))
        with activity:
            if state and state.events:
                st.html(trace_timeline(state))
                with st.expander("Nhật ký đầy đủ", icon=":material/table_rows:"):
                    st.dataframe([event.model_dump() for event in state.events],
                                 width="stretch", hide_index=True)
            else:
                st.html(empty_tab("Từng bước bàn giao giữa các trợ lý sẽ hiện ở đây."))
        with artifacts:
            shown = set()
            if state:
                for result in state.results.values():
                    if result.artifact_path and result.artifact_path not in shown:
                        path = Path(result.artifact_path)
                        st.markdown("### Bản nháp hình ảnh")
                        st.image(str(path), width="stretch")
                        st.caption("Ảnh minh họa của chế độ thử (Mock)" if state.mode == "mock" else "Bản nháp từ AI thật (Live)")
                        st.button("Phóng to hình ảnh", icon=":material/open_in_full:",
                                  on_click=preview_image, args=(path, state.mode),
                                  key="preview_" + str(len(shown)), width="stretch")
                        if path.is_file():
                            st.download_button("Tải hình ảnh", path.read_bytes(), path.name,
                                               "image/png", key="artifact_" + str(len(shown)),
                                               icon=":material/download:", width="stretch")
                        shown.add(result.artifact_path)
                for box, result in state.results.items():
                    if result.text:
                        with st.expander("Kết quả: " + BOX_LABELS[box]):
                            st.write(display_text(result.text))
            if not shown:
                st.html(empty_tab("Poster và file tải về sẽ hiện ở đây khi bạn yêu cầu tạo poster."))
        if state:
            st.download_button("Tải execution trace JSON", state.model_dump_json(indent=2),
                               "execution.json", "application/json", icon=":material/download:",
                               width="stretch", key="trace_download")

query = query or st.session_state.pop("pending_query", None)
if query:
    if st.session_state.get("recording"):
        new_session()  # A new request never continues a recorded conversation.
    live = mode.startswith("Live")
    plan = live_turn_plan(live, PRODUCT_RULES, st.session_state.get("session_cost_vnd", 0))
    if plan.get("blocked"):
        # Not sent: missing key or the session spending limit would be exceeded.
        st.session_state["messages"] += [{"role": "user", "text": query},
                                         {"role": "assistant", "text": plan["blocked"], "notice": True}]
        st.session_state["scroll_to"] = len(st.session_state["messages"]) - 1
        st.rerun()
    with conversation:
        wait_box = st.empty()
        provider, extra = plan["setup"](lambda seconds: wait_box.info(plan["wait_message"].format(seconds=seconds)))
        engine = Engine(provider, include_recommended=recommend, coordinator_prompt=COORDINATOR_INTERFACE, **extra)
        with st.spinner("Đội ngũ đang xử lý yêu cầu…"):
            result = engine.run(query, st.session_state.get("state"))
        wait_box.empty()
    cost, session_total = finish_live_turn(result, extra.get("image_provider"), st.session_state.get("session_cost_vnd", 0), plan)
    st.session_state["session_cost_vnd"] = session_total
    st.session_state["state"] = result
    st.session_state["messages"] += [
        {"role": "user", "text": result.query},
        {"role": "assistant", "text": result.response, "result": result, "cost": cost, "session_cost_vnd": session_total},
    ]
    st.session_state["scroll_to"] = len(st.session_state["messages"]) - 1
    st.rerun()
