# ui/streamlit_app.py
import streamlit as st
from agent.llm_client import LLM
from agent.interview_flow import InterviewFlow
from agent.followups import needs_followup

st.title("Interview Practice Partner — Demo")

role = st.selectbox("Role", ["software_engineer", "sales", "retail_associate"])
persona = st.selectbox("Persona", ["friendly", "strict", "efficient", "chatty"])

if "session" not in st.session_state:
    st.session_state.session = {
        "flow": InterviewFlow(role=role, persona=persona),
        "agent": LLM()
    }

if st.button("Ask starter question"):
    q = st.session_state.session["flow"].starter_question()
    st.session_state.last_question = q
    st.write("**Interviewer:**", q)

user_reply = st.text_area("Your answer", key="answer_box")
if st.button("Submit answer"):
    reply = user_reply.strip()
    # simple followup check
    if needs_followup(reply):
        st.write("**Interviewer (follow-up):** Can you give a concrete example or explain the result?")
    else:
        st.write("**Interviewer:** Good. Here's another question:")
        next_q = st.session_state.session["flow"].next(reply)
        st.write("**Interviewer:**", next_q)