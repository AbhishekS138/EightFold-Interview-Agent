# agent/executor.py
# Turn planned actions into text the interviewer speaks.
# Coded by Abhishek Sahoo
#
# Added: ensure memory.set_menu_active(...) is called whenever the agent offers
# the user the single-word menu options ('example'/'switch'). Uses a safe fallback
# for round_num (memory.last_q_index()) if needed.

from typing import Dict, Any
import textwrap

def execute_action(action: Dict[str, Any], llm, memory, last_question: str, last_answer: str, round_num: int = 0) -> str:
    """
    Execute an action decided by the planner and return the assistant text.
    """
    t = action.get("type")
    payload = action.get("payload", {})

    # helper: safe menu activation with fallback round
    def ensure_menu_active_for_next_round(valid_for_rounds: int = 1):
        cur = round_num
        try:
            if not isinstance(cur, int) or cur < 0:
                cur = memory.last_q_index()
                if cur is None:
                    cur = 0
        except Exception:
            cur = memory.last_q_index() if hasattr(memory, "last_q_index") else 0
        # set menu active for the round we just executed (so next user single-word reply is honored)
        memory.set_menu_active(current_round=cur, valid_for_rounds=valid_for_rounds)

    # handle a single-turn interjection (user asked back)
    if t == "handle_interjection":
        memory.record_interjection(round_num, last_answer)
        name = memory.name.split()[0] if memory.name else ""

        prompt = f"""
The candidate responded with an interjection instead of answering the interview question.

IMPORTANT:
- If no candidate name is provided, do NOT invent or use any name.
- Do NOT connect the interjection to work.
- Do NOT ask follow-ups about the hobby.

Task:
1) Acknowledge the interjection in one short sentence.
2) (Optional) Give a one-sentence friendly reply only for harmless "Do you like X?" type questions.
3) Immediately redirect back to the original question and ask the candidate to answer it verbatim.

Original question: "{last_question}"
Candidate interjection: "{last_answer}"
"""
        # do not activate menu here; this is a gentle redirect
        return llm.chat_once(prompt, address_name=name if name else None)

    # persistent interjection -> firm redirect + offer menu
    if t == "persistent_interjection":
        name = memory.name.split()[0] if memory.name else ""
        prompt = f"""
The candidate repeatedly avoided answering questions and gave unrelated personal comments.

Instructions:
- Be firm but professional.
- Point out the pattern and why it matters.
- Restate the ORIGINAL question and ask for a direct answer.
- Offer 'switch' as an option.

Original question: "{last_question}"
"""
        # make the single-word menu active so 'switch' or 'example' will be honored next
        ensure_menu_active_for_next_round(valid_for_rounds=1)
        return llm.chat_once(prompt, address_name=name if name else None)

    if t == "handle_personal_offtopic":
        memory.record_interjection(round_num, last_answer)
        name = memory.name.split()[0] if memory.name else ""

        prompt = f"""
The candidate gave a personal comment unrelated to the interview.

IMPORTANT:
- Do NOT turn the personal comment into a work example.
- Do NOT invent scenarios or causes.
- If name is not provided, do NOT use any name.

Task:
1) Briefly acknowledge.
2) Redirect and repeat the original question exactly.

Original question: "{last_question}"
Candidate comment: "{last_answer}"
"""
        # gentle redirect; do not active menu here (keep it simple)
        return llm.chat_once(prompt, address_name=name if name else None)

    # ask follow-up for short / weak answers
    if t == "ask_followup":
        prompt = (
            f"The candidate answered: \"{last_answer}\". Create one concise follow-up that asks for a specific example, "
            "the candidate's role, and the measurable result. Keep it short and friendly."
        )
        return llm.chat_once(prompt, address_name=memory.name if memory.name else None)

    # clarify unclear or contradictory answers
    if t == "ask_clarify":
        prompt = (
            f"The candidate's last answer seemed unclear: \"{last_answer}\". Ask a short clarifying question pointing to the unclear part."
        )
        return llm.chat_once(prompt, address_name=memory.name if memory.name else None)

    # switch interview topic and present starter
    if t == "switch_topic":
        new_topic = memory.next_topic()
        mapping = {
            "sales": "Tell me about a time you persuaded a hesitant customer to try your solution.",
            "communication": "Describe a time you explained a technical idea to a non-technical person.",
            "closing": "How do you approach closing a deal once the prospect shows interest?",
            "objections": "How do you handle objections when a prospect raises doubts about price?"
        }
        starter = mapping.get(new_topic, "Tell me about a time you solved a problem with limited resources.")
        return llm.chat_once(starter, address_name=memory.name if memory.name else None)

    # provide coaching / corrective feedback (and offer menu)
    if t == "provide_feedback":
        reason = payload.get("reason", "general")
        tone = payload.get("tone", "constructive")
        name = memory.name.split()[0] if memory.name else ""

        # build a concise feedback message
        prompt = f"""
You are a concise interview coach. The candidate's last answer: "{last_answer}".
Provide a short feedback paragraph addressing: tone={tone}, reason={reason}.
Then suggest either 'switch' or 'example' as an option the candidate may type to continue.
Keep it constructive and concise (2-4 sentences).
"""
        # set menu active so a following single-word reply like 'example' or 'switch' is honoured
        ensure_menu_active_for_next_round(valid_for_rounds=1)
        return llm.chat_once(prompt, address_name=name if name else None)

    # show a sample/model example answer (does not advance round)
    if t == "show_example":
        name = memory.name.split()[0] if memory.name else ""
        prompt = f"""
Provide a short model answer (40-80 words) for the last question: "{last_question}".
Label it clearly as a sample answer and keep it actionable and concrete.
"""
        return llm.chat_once(prompt, address_name=name if name else None)

    # default: ask a new question
    if t == "ask_new_question":
        prompt = "Create a short, college-level interview question related to software engineering project experience."
        return llm.chat_once(prompt, address_name=memory.name if memory.name else None)

    # fallback safe return
    return ""
