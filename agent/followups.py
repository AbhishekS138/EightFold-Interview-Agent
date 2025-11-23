# agent/followups.py
from typing import Optional

def needs_followup(answer_text: str) -> bool:
    """
    Heuristic checks whether an answer likely needs a follow-up:
    - empty answer
    - very short (< 15 words)
    - missing STAR-like keywords
    """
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
    """
    Use the LLM to craft a concise follow-up question.
    This uses llm.chat_once to avoid polluting session history.
    If `address_name` is set, the follow-up will address the candidate by name.
    """
    role_text = f"for a {role} position" if role else ""
    prompt = (
        f"You are an interviewer {role_text}. The candidate answered:\n\n"
        f"\"{last_answer}\"\n\n"
        "Create one concise follow-up interview question that asks for a concrete example, "
        "the candidate's role in the example, and the measurable result. Keep it short and clear."
    )

    # Use chat_once so the assistant does not permanently adopt context
    try:
        return llm.chat_once(prompt, address_name=address_name)
    except Exception:
        # Fallback static follow-up
        return "Can you expand on that with a concrete example, your role, and the result?"
