# python_service/app.py
# FastAPI wrapper for the InterviewSession Python agent.
# Added /feedback endpoint to return feedback without ending the session.
# Coded by Abhishek Sahoo

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import uvicorn
import traceback

from agent.interview_flow import InterviewSession
from agent.feedback import generate_feedback_report

app = FastAPI(title="Interview Agent Service")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

class StartRequest(BaseModel):
    role: str = "software_engineer"
    name: str | None = None

class AnswerRequest(BaseModel):
    answer: str

SERVICE_STATE = {"session": None}

def get_session():
    s = SERVICE_STATE.get("session")
    if s is None:
        raise RuntimeError("No active session. Call /start first.")
    return s

@app.post("/start")
def start_session(req: StartRequest):
    try:
        sess = InterviewSession(role=req.role)
        if req.name:
            sess.set_user_name(req.name)
        SERVICE_STATE["session"] = sess
        intro = sess.generate_intro()
        first_q = sess.next_question(last_answer="")
        return {"intro": intro, "question": first_q}
    except Exception as e:
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"Failed to start session: {e}")

@app.post("/answer")
def post_answer(req: AnswerRequest):
    try:
        sess = get_session()
        sess.record_answer(req.answer)
        next_text = sess.next_question(req.answer)
        return {"next": next_text, "round": sess.round}
    except Exception as e:
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"Failed to process answer: {e}")

@app.post("/feedback")
def feedback():
    """
    Return a feedback report without ending or clearing the session.
    """
    try:
        sess = get_session()
        data = sess.summary()
        report = generate_feedback_report(data, sess.llm)
        return {"report": report}
    except Exception as e:
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"Failed to generate feedback: {e}")

@app.post("/end")
def end_session():
    try:
        sess = get_session()
        data = sess.summary()
        report = generate_feedback_report(data, sess.llm)
        SERVICE_STATE["session"] = None
        return {"report": report}
    except Exception as e:
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"Failed to end session: {e}")

if __name__ == "__main__":
    uvicorn.run("python_service.app:app", host="127.0.0.1", port=8000, reload=True)
