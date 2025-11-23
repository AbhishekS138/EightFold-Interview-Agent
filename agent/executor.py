# agent/executor.py
# Turn planned actions into text the interviewer speaks.
# Coded by Abhishek Sahoo

from typing import Dict, Any
import textwrap

def execute_action(action: Dict[str, Any], llm, memory, last_question: str, last_answer: str, round_num: int = 0) -> str:
    """
    Execute an action decided by the planner and return the assistant text.
    """
    t = action.get("type")
    payload = action.get("payload", {})

    if t == "handle_interjection":
        # record the interjection for history and gentle handling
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
        return llm.chat_once(prompt, address_name=name if name else None)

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
        memory.set_menu_active(round_num, valid_for_rounds=1)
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
        return llm.chat_once(prompt, address_name=name if name else None)

    # ask follow-up for short/weak answers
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
            "objections": "Give an example of how you addressed pricing objections from a client."
        }
        starter = mapping.get(new_topic, f"Tell me about your experience related to {new_topic}.")
        name = memory.name.split()[0] if memory.name else ""
        preface = f"Okay — let's switch topics to {new_topic}." if not name else f"Okay {name} — let's switch topics to {new_topic}."
        memory.reset_feedback_suppression()
        memory.clear_interjections()
        return f"{preface}\n\nInterviewer: {starter}"

    # show model example answer
    if t == "show_example":
        prompt = textwrap.dedent(f"""
        The last question was: '{last_question}'.
        Provide a model example answer that is strong, complete, 3–5 sentences,
        and appropriate for a college-level candidate.
        """).strip()
        memory.reset_feedback_suppression()
        memory.clear_interjections()
        return llm.chat_once(prompt, address_name=memory.name if memory.name else None)

    # generate coach feedback
    if t == "provide_feedback":
        reason = payload.get("reason", "general")
        tone = payload.get("tone", "constructive")
        if memory.last_feedback_was_similar(reason):
            return ""

        if tone == "negative":
            coaching_style = "Be honest and direct. Point out the issue and one corrective action."
        else:
            coaching_style = "Be constructive. Note a strength and one improvement."

        short_prompt = textwrap.dedent(f"""
        You are an interview coach. The candidate answered: "{last_answer}" to: "{last_question}".
        Style: {coaching_style}
        Provide a concise 2-3 sentence coaching message.
        """).strip()

        fb = llm.chat_once(short_prompt, address_name=memory.name if memory.name else None)
        next_line = "\n\nIf you'd like, we can switch topics or I can give a quick example. Type 'switch' or 'example'."
        memory.set_menu_active(current_round=round_num, valid_for_rounds=1)
        return fb + next_line

    # offer choice to candidate
    if t == "offer_choice":
        opts = payload.get("options", ["deeper", "move_on"])
        memory.set_menu_active(current_round=round_num, valid_for_rounds=1)
        return f"Would you like a deeper technical follow-up or should we move to another topic? (type 'deeper' or 'move on')"

    # summarize recent answers
    if t == "summarize":
        prompt = (
            "Summarize the candidate's recent answers in 2-3 concise sentences and mention 2 quick action items for improvement."
        )
        return llm.chat_once(prompt, address_name=memory.name if memory.name else None)

    # ask any new role-appropriate question
    if t == "ask_new_question":
        prompt = (
            f"Generate one short, role-appropriate interview question for a {memory.role} role. "
            "Keep it clear and answerable by a college-level candidate."
        )
        return llm.chat_once(prompt, address_name=memory.name if memory.name else None)

    # handle joke replies
    if t == "handle_joke":
        name = memory.name.split()[0] if memory.name else ""
        return (f"Ha — good one{(' ' + name) if name else ''}. Let's get back on track: "
                f"Could you answer: \"{last_question}\" when you're ready?")

    # fallback response
    return "Okay — let's continue. Ask me the next question when ready."