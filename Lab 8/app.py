import asyncio
import os
from pathlib import Path
import streamlit as st
from agents.exceptions import InputGuardrailTripwireTriggered
from lab_starter import generate, ask

st.set_page_config(page_title='StudyBuddy | Learning workspace', page_icon='📘', layout='wide')
st.markdown('<style>'+ (Path(__file__).parent/'studio.css').read_text()+'</style>', unsafe_allow_html=True)
for k,v in {'study':None,'chat':[],'error':None}.items():
    if k not in st.session_state: st.session_state[k]=v
with st.sidebar:
    st.title('StudyBuddy')
    # st.caption('LEARNING WORKSPACE / 08')
    st.divider()
    mode = st.radio('Workflow', ['Parallel pipeline','Manager (bonus)'])
    st.caption('Pipeline: explicit orchestration. Manager: AI delegates to tools.')
    st.divider()
    st.write('API configuration')
    if os.getenv('OPENAI_API_KEY'): 
        print(os.getenv('OPENAI_API_KEY'))
        st.success('API key configured')
    else: st.warning('Add OPENAI_API_KEY to your local .env file.')
    st.caption('Notes and tutor history are stored locally. Topic and chat content are sent to the model API.')
    st.link_button('Open trace dashboard','https://platform.openai.com/traces')
st.caption('STUDY STUDIO  /  MULTI-AGENT AI')
st.title('Make learning click.')
st.write('One topic. Three clear explanations. A quiz to make it stick.')
with st.container(border=True):
    with st.form('topic_form'):
        topic=st.text_input('What would you like to learn?', placeholder='Explain how HTTP works', max_chars=500)
        submitted=st.form_submit_button('Generate study notes',type='primary',use_container_width=True)
    st.caption('Try: Database normalization, neural networks, or HTTP.')
if submitted:
    st.session_state.error=None
    if not topic.strip(): st.error('Enter a study topic first.')
    elif not os.getenv('OPENAI_API_KEY'): st.error('Configure your API key in .env, then restart the app.')
    else:
        with st.status('Building your study guide',expanded=True) as status:
            try:
                study=asyncio.run(generate(topic, status.write, 'manager' if mode.startswith('Manager') else 'pipeline'))
                st.session_state.study=study
                st.session_state.chat=[]
                status.update(label='Study guide ready',state='complete')
            except InputGuardrailTripwireTriggered:
                status.update(label='Topic rejected before planning',state='error')
                st.warning('Choose an educational topic rather than an unrelated request.')
            except Exception as exc:
                status.update(label='Generation failed',state='error')
                st.error(f'Could not complete the request ({type(exc).__name__}). Check API configuration and connection, then retry.')
if st.session_state.study:
    sid,notes,trace_id=st.session_state.study
    st.divider()
    st.header(notes.title)
    a,b,c=st.columns(3)
    a.metric('Study sections',len(notes.sections)); b.metric('Quiz questions',len(notes.quiz)); c.metric('Tutor memory','Ready')
    st.download_button('Download Markdown notes', notes.markdown(), 'notes.md', 'text/markdown')
    st.caption('Trace ID: '+trace_id)
    notes_tab,quiz_tab,tutor_tab=st.tabs(['Study notes','Practice quiz','AI tutor'])
    with notes_tab:
        for i,section in enumerate(notes.sections,1):
            with st.container(border=True):
                st.subheader(f'{i:02d} / {section.title}')
                st.markdown(section.explanation)
    with quiz_tab:
        st.caption('Recall the answer first, then reveal the answer key.')
        for i,q in enumerate(notes.quiz,1):
            st.write(f'**Question {i}** — {q.question}')
            st.text_area(f'Your answer {i}',key=f'{sid}-quiz-{i}',height=90)
            with st.expander('Reveal answer '+str(i)): st.write(q.answer)
    with tutor_tab:
        st.caption('Your tutor remembers this study guide and previous questions.')
        for role,message in st.session_state.chat:
            with st.chat_message(role): st.markdown(message)
        with st.form('followup',clear_on_submit=True):
            question=st.text_input('Ask a follow-up',placeholder='Explain the second part again',max_chars=1000)
            send=st.form_submit_button('Ask tutor',type='primary')
        if send and question.strip():
            try:
                with st.spinner('Tutor is preparing an explanation...'):
                    answer=asyncio.run(ask(sid,question))
                st.session_state.chat.extend([('user',question),('assistant',answer)])
                st.rerun()
            except Exception as exc: st.error(f'Tutor request failed ({type(exc).__name__}). Please retry.')
else:
    st.divider()
    st.subheader('Your study guide starts here')
    st.write('Enter a topic above to create notes, practice questions and a tutor conversation.')
    for n,t,d in [('01','Check & plan','Validate the topic and divide it into three parts.'),('02','Explain & write','Run explainers in parallel and save the guide.'),('03','Practice & discuss','Test your understanding and ask follow-up questions.')]:
        with st.container(border=True):
            st.markdown(f'**{n} / {t}**'); st.write(d)
