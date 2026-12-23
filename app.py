"""Streamlit workspace. Agent execution remains owned by marketing_team.engine."""

from pathlib import Path

import streamlit as st

from marketing_team.engine import Engine
from marketing_team.providers import create_provider, MockProvider
from ui.presentation import (
    BOX_LABELS, agent_roster, budget_brief, display_text, empty_conversation, empty_tab,
    handoff_strip, inspector_explainer, requirement_ledger, run_summary, starter_card,
    trace_timeline, workspace_header,
)
from ui.response import render_response

st.set_page_config(
    page_title="AI Marketing Team | Quán cà phê", layout="wide",
    initial_sidebar_state="auto",
)
st.set_option("client.toolbarMode", "minimal")
st.html(Path(__file__).parent / "ui" / "workspace.css")

PROMPTS = [
    ("Viết nội dung", "Viết caption giới thiệu cà phê muối", "edit_note", "content"),
    ("Lập kế hoạch", "Lập kế hoạch marketing ngân sách 5 triệu và tạo poster", "checklist", "plan"),
    ("Nghiên cứu thị trường", "Nghiên cứu thị trường cà phê", "search", "research"),
]


def new_session():
    st.session_state["state"] = None
    st.session_state["messages"] = []
    st.session_state.pop("pending_query", None)


def choose_prompt(query):
    st.session_state["pending_query"] = query


@st.dialog("Bản nháp hình ảnh", width="large")
def preview_image(path, mode):
    st.image(str(path), width="stretch")
    st.caption("Ảnh minh họa từ Mock" if mode == "mock" else "Bản nháp từ Live")


with st.sidebar:
    st.html('<div class="brand"><span class="brand-mark" aria-hidden="true">local_cafe</span>'
            '<div>AI Marketing Team<span class="brand-sub">Trợ lý cho quán cà phê</span></div></div>')
    st.button("Cuộc trò chuyện mới", icon=":material/add:", type="primary",
              on_click=new_session, width="stretch", key="new_session")
    st.html('<div class="sidebar-label">Cuộc trò chuyện hiện tại</div>')
    messages = st.session_state.get("messages", [])
    st.caption(messages[0]["text"][:100] if messages else "Chưa có yêu cầu")
    if st.session_state.get("state"):
        st.html('<div class="sidebar-label">Đội ngũ trong lượt này</div>')
        st.html(agent_roster(st.session_state["state"]))
    st.divider()
    with st.expander("Cấu hình phiên", expanded=True, icon=":material/tune:"):
        mode = st.radio("Chế độ", ["Mock (không API)", "Live (API thật)"],
                        on_change=new_session)
        recommend = st.checkbox("Thực thi nhu cầu bổ trợ", False,
                                help="Thực thi cả nhu cầu bổ trợ, bên cạnh các nhu cầu bắt buộc.")
    st.html('<div class="sidebar-note"><strong>Chỉ tư vấn và tạo bản nháp</strong>'
            '<p>Không đăng bài, chạy quảng cáo hoặc chi tiền.</p></div>')
    with st.expander("Thông tin chế độ", icon=":material/info:"):
        st.caption("Mock: phân loại theo fixture/rule, nguồn và ảnh minh họa, "
                   "không phải kết quả AI thực. Live: dùng OpenAI, Groq hoặc Gemini đã cấu hình; "
                   "Research cần Tavily. Chỉ OpenAI hỗ trợ tạo ảnh.")

if st.session_state.get("mode") != mode:
    new_session()
    st.session_state["mode"] = mode

state = st.session_state.get("state")
with st.container(key="workspace_top"):
    title, view = st.columns([5, 1], gap="small", vertical_alignment="center")
    with title:
        st.html(workspace_header(mode, state))
    with view:
        show_inspector = st.toggle("Hiện chi tiết", value=True, key="show_inspector")

if show_inspector:
    # A narrower explainer panel before the first run, a wider inspector once there is a trace.
    conversation, inspector = st.columns([1.6, 1] if state else [2.2, 1], gap="large")
else:
    conversation, inspector = st.container(), None
with conversation:
    with st.container(key="conversation"):
        st.html('<div class="region-heading"><h2>Trò chuyện với đội ngũ</h2>'
                '<span>Marketing cho quán cà phê</span></div>')
        messages = st.session_state.get("messages", [])
        with st.container(key="message_history", height=520, border=False):
            if not messages:
                st.html(empty_conversation())
                for column, (label, prompt, glyph_name, slug) in zip(st.columns(3, gap="small"), PROMPTS):
                    with column:
                        with st.container(key="card_" + slug):
                            st.html(starter_card(label, prompt, glyph_name))
                            st.button("Thử ngay →", help=prompt, on_click=choose_prompt,
                                      args=(prompt,), width="stretch", key="prompt_" + label)
            for index, message in enumerate(messages):
                is_user = message["role"] == "user"
                with st.chat_message(message["role"], avatar=":material/person:" if is_user else ":material/hub:"):
                    st.html('<div class="message-author">' + ("Bạn" if is_user else "Đội ngũ · Coordinator tổng hợp") + '</div>')
                    if not is_user and message.get("result"):
                        render_response(message["result"], str(index))
                    else:
                        st.write(message["text"] if is_user else display_text(message["text"]))
        st.html('<div class="composer-label" id="composer-label">Bạn cần đội ngũ làm gì?</div>')
        query = st.chat_input("Ví dụ: Lập kế hoạch tăng khách buổi chiều, ngân sách 5 triệu…", key="composer")
        st.html('<div class="composer-note">'
                + ("Chế độ Mock: phản hồi mô phỏng, nguồn và ảnh minh họa" if mode.startswith("Mock")
                   else "Chế độ Live: sử dụng API thật, có thể phát sinh phí dịch vụ AI")
                + '</div>')

if inspector is not None:
    with inspector, st.container(key="inspector"):
        st.html('<div class="region-heading"><h2>Đội ngũ đã làm gì</h2></div>')
        if state:
            st.html(run_summary(state))
            overview = handoff_strip(state) + budget_brief(state)
            if overview:
                st.html(overview)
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
                        st.caption("Ảnh minh họa từ Mock" if state.mode == "mock" else "Bản nháp từ Live")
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
    engine = Engine(create_provider() if mode.startswith("Live") else MockProvider(),
                    include_recommended=recommend, coordinator_prompt=globals().get('COORDINATOR_INTERFACE','guided-v2'))
    with conversation:
        with st.spinner("Đội ngũ đang xử lý yêu cầu…"):
            result = engine.run(query, st.session_state.get("state"))
    st.session_state["state"] = result
    st.session_state["messages"] += [
        {"role": "user", "text": result.query},
        {"role": "assistant", "text": result.response, "result": result},
    ]
    st.rerun()
