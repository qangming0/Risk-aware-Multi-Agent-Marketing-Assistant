import streamlit as st
from marketing_team.engine import Engine
from marketing_team.providers import MockProvider,LiveProvider
from marketing_team.models import Box

st.set_page_config(page_title='CS311 AI Marketing Team',layout='wide')
st.title('AI Marketing Team')
st.caption('CS311 · Advisory-only · Requirement-driven routing')
mode=st.sidebar.radio('Chế độ',['Mock (không API)','Live (API thật)'])
recommend=st.sidebar.checkbox('Cho phép nhu cầu RECOMMENDED',False)
if st.sidebar.button('Phiên mới') or st.session_state.get('mode')!=mode:
    st.session_state['state']=None;st.session_state['messages']=[];st.session_state['mode']=mode
st.sidebar.info('Mock: phân loại theo fixture/rule, nguồn và ảnh minh họa, không phải kết quả AI thực. Live: cần OPENAI_API_KEY; research cần TAVILY_API_KEY.')
for m in st.session_state.get('messages',[]):
    with st.chat_message(m['role']):st.write(m['text'])
if q:=st.chat_input('Bạn cần hỗ trợ marketing gì?'):
    engine=Engine(LiveProvider() if mode.startswith('Live') else MockProvider(),include_recommended=recommend)
    with st.spinner('Đội ngũ đang xử lý yêu cầu...'):
        s=engine.run(q,st.session_state.get('state'))
    st.session_state['state']=s
    st.session_state['messages'] += [{'role':'user','text':s.query},{'role':'assistant','text':s.response}]
    st.rerun()
s=st.session_state.get('state')
if s:
    st.subheader(f'Execution monitor · {s.outcome}')
    if s.analysis:
        st.write('**Mục tiêu:**',s.analysis.goal)
        cols=st.columns(4)
        for i,r in enumerate(s.analysis.boxes):
            with cols[i%4]:
                st.markdown(f'**{r.box.value}**');st.write(r.necessity.value);st.caption(str(s.statuses.get(r.box,'-')))
        with st.expander('Query analysis / assumptions'):
            st.json(s.analysis.model_dump(mode='json'))
    st.dataframe([e.model_dump() for e in s.events],use_container_width=True,hide_index=True)
    shown=set()
    for r in s.results.values():
        if r.artifact_path and r.artifact_path not in shown:
            st.image(r.artifact_path,caption='Draft artifact – '+s.mode);shown.add(r.artifact_path)
    st.download_button('Tải execution trace JSON',s.model_dump_json(indent=2),'execution.json','application/json')
