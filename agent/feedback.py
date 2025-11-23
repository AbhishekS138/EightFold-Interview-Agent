# agent/feedback.py
from typing import List, Dict
import textwrap

def score_answer_simple(answer: str) -> Dict:
    """
    Simple heuristic scoring for one answer.
    Returns dict with communication, structure, examples, notes.
    """
    words = len(answer.split())
    low = answer.lower()
    score = {
        "communication": 3,
        "structure": 3,
        "examples": False,
        "notes": []
    }

    # communication boosts for length (rough)
    if words >= 100:
        score["communication"] = 5
    elif words >= 60:
        score["communication"] = 4
    elif words >= 25:
        score["communication"] = 3
    else:
        score["communication"] = 2

    # structure: presence of STAR words
    if any(k in low for k in ["situation", "task", "action", "result", "example"]):
        score["structure"] = min(5, score["structure"] + 1)
        score["examples"] = True

    # notes: quick heuristics
    if len(answer.strip()) == 0:
        score["notes"].append("No answer provided.")
    if words < 15:
        score["notes"].append("Answer too short — add details and a concrete example.")
    if "i think" in low or "maybe" in low:
        score["notes"].append("Hesitant language detected — use confident phrasing.")

    return score

def generate_feedback_report(questions: List[str], answers: List[str]) -> str:
    """
    Produce a concise feedback report using simple heuristics.
    Also prepares a summary the demo can show.
    """
    per_q = []
    comm_scores = []
    struct_scores = []
    for q, a in zip(questions, answers):
        s = score_answer_simple(a)
        per_q.append((q, a, s))
        comm_scores.append(s["communication"])
        struct_scores.append(s["structure"])

    avg_comm = round(sum(comm_scores) / len(comm_scores), 2) if comm_scores else 0
    avg_struct = round(sum(struct_scores) / len(struct_scores), 2) if struct_scores else 0

    lines = []
    lines.append("Interview Feedback Report")
    lines.append("-" * 30)
    lines.append(f"Average communication score: {avg_comm} / 5")
    lines.append(f"Average structure score: {avg_struct} / 5")
    lines.append("")

    for idx, (q, a, s) in enumerate(per_q, start=1):
        lines.append(f"Q{idx}: {q}")
        lines.append(f"A{idx}: {textwrap.shorten(a, width=300)}")
        lines.append(f"  - Communication: {s['communication']}/5")
        lines.append(f"  - Structure: {s['structure']}/5")
        lines.append(f"  - Examples present: {'Yes' if s['examples'] else 'No'}")
        if s['notes']:
            for note in s['notes']:
                lines.append(f"    * {note}")
        lines.append("")

    # action items
    lines.append("Top Action Items:")
    if avg_comm < 3:
        lines.append(" - Practice clearer, more structured answers (use STAR: Situation, Task, Action, Result).")
    if avg_struct < 3:
        lines.append(" - Provide concrete examples and measurable results for technical questions.")
    lines.append(" - Practice concise storytelling; aim for 45–90 second STAR answers.")
    return "\n".join(lines)
