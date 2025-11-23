# agent/feedback.py
# Create final feedback report.
# Coded by Abhishek Sahoo

from typing import Dict, List
import textwrap

def heuristic_analysis(questions: List[str], answers: List[str]) -> Dict[str, any]:
    short = sum(1 for a in answers if len(a.split()) < 15)
    refusals = sum(1 for a in answers if any(p in a.lower() for p in ["i don't want", "i dont want", "prefer not", "i'm done", "no more", "skip"]))
    idk = sum(1 for a in answers if any(p in a.lower() for p in ["i don't know", "i dont know", "not sure", "no idea"]))
    total = max(1, len(answers))
    shallow_ratio = short / total
    tone = "neutral"
    if refusals > 0 or idk > 0 or shallow_ratio > 0.5:
        tone = "negative"
    elif shallow_ratio > 0.25:
        tone = "constructive"
    else:
        tone = "positive"
    return {"short": short, "refusals": refusals, "idk": idk, "shallow_ratio": shallow_ratio, "tone": tone}

def generate_feedback_report(session_summary: Dict[str, any], llm) -> str:
    questions = session_summary.get("questions", [])
    answers = session_summary.get("answers", [])
    meta = session_summary.get("meta", {})
    heur = heuristic_analysis(questions, answers)
    tone = heur["tone"]

    if tone == "negative":
        style = "Be direct and honest. Point out main weaknesses and give 3 concrete improvement actions."
    elif tone == "constructive":
        style = "Be constructive and specific. Note strengths and 3 concrete actions."
    else:
        style = "Be positive and summarise strengths, then give 2-3 suggestions."

    snippet_lines = []
    for i, (q, a) in enumerate(zip(questions, answers), start=1):
        snippet_lines.append(f"Q{i}: {q}")
        snippet_lines.append(f"A{i}: {a[:300]}")
    snippet = "\n".join(snippet_lines)

    prompt = textwrap.dedent(f"""
    You are an expert interview coach. Based on the transcript produce a final feedback report.
    Style instruction: {style}

    Candidate name (if available): {meta.get('name','')}, Role: {meta.get('role','')}.
    Transcript (recent Q/A):
    {snippet}

    Also provide a short 1-paragraph STAR script the candidate can use to answer a similar question.
    Keep the whole report under 300 words.
    """).strip()

    try:
        final = llm.chat_once(prompt, address_name=meta.get("name") if meta.get("name") else None)
        return final
    except Exception:
        lines = []
        lines.append("Final feedback (fallback):")
        lines.append(f"Tone: {tone}")
        lines.append(f"Short answers: {heur['short']}, refusals: {heur['refusals']}, idk: {heur['idk']}")
        lines.append("Suggested actions: practice STAR, include metrics, be ready to answer or redirect politely.")
        return "\n".join(lines)