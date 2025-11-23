# agent/followups.py
# Heuristics to decide if a follow-up is needed.
# Coded by Abhishek Sahoo

from typing import Optional

def needs_followup(answer_text: str) -> bool:
    if not answer_text:
        return True
    words = answer_text.strip().split()
    if len(words) < 15:
        return True
    low = answer_text.lower()
    star_keywords = ["situation", "task", "action", "result", "example", "led", "implemented", "improved"]
    if not any(k in low for k in star_keywords):
        return True
    return False

def generate_llm_followup(llm, last_answer: str, role: Optional[str] = None, address_name: Optional[str] = None) -> str:
    role_text = f"for a {role} position" if role else ""
    prompt = (
        f"You are an interviewer {role_text}. The candidate answered:\n\n"
        f"\"{last_answer}\"\n\n"
        "Create one concise follow-up interview question that asks for a concrete example, "
        "the candidate's role, and the measurable result. Keep it short and clear."
    )
    try:
        return llm.chat_once(prompt, address_name=address_name)
    except Exception:
        return "Can you expand on that with a concrete example, your role, and the result?"