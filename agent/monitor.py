# agent/monitor.py
# Small signal extractor for the interview session.
# Coded by Abhishek Sahoo

from typing import Dict, Any
from agent.followups import needs_followup
from agent.llm_client import LLM
import re
import json

llm = LLM()

def analyze_answer(answer: str, context_tracker) -> Dict[str, Any]:
    """
    Return signals about the last user answer for the planner.
    """
    signals = {
        "is_empty": False,
        "is_short": False,
        "needs_followup": False,
        "missing_depth": False,
        "contradiction": False,
        "filler_ratio": 0.0,
        "refusal": False,
        "idk": False,
        "menu_example": False,
        "menu_switch": False,
        "off_topic_label": "uncertain",
        "off_topic_confidence": 0.0,
        "declarative_interjection": False
    }

    if not answer or not answer.strip():
        signals["is_empty"] = True
        signals["needs_followup"] = True
        return signals

    low = answer.lower().strip()

    # refusal phrases (strong / soft)
    strong_refusal = [
        "i refuse to answer", "i refuse", "i won't answer", "i wont answer",
        "i am not going to answer", "i'm not going to answer", "i do not wish to answer",
        "i am not comfortable answering that", "i'm not comfortable answering that",
        "i do not feel comfortable answering that"
    ]
    soft_refusal = [
        "no", "nope", "nah", "not answering this question", "i don't want to answer",
        "i dont want to answer", "i don't want to talk about this", "no more",
        "let's move on", "let us move on", "change the subject", "change the topic",
        "i would like to skip", "i would like to switch", "i won't", "i wont"
    ]

    for p in strong_refusal:
        if p in low:
            signals["refusal"] = "strong"
            signals["needs_followup"] = False
            return signals

    for p in soft_refusal:
        if p in low:
            signals["refusal"] = "soft"
            signals["needs_followup"] = False
            return signals

    # mark declarative personal statements only when classifier says personal and we see a personal phrase
    # this reduces false positives on "I like coding..."
    personal_markers = ["i like ", "i love ", "i enjoy ", "my favorite "]
    # classifier will set off_topic_label below; we check that later after calling classifier

    # detect "I don't know"
    idk_phrases = ["i don't know", "i dont know", "not sure", "i'm not sure", "no idea"]
    if any(p in low for p in idk_phrases):
        signals["idk"] = True
        signals["needs_followup"] = False
        return signals

    # menu single-word replies
    if low == "example":
        signals["menu_example"] = True
    if low == "switch":
        signals["menu_switch"] = True

    # detect short interrogative interjections
    is_question = False
    if "?" in answer:
        is_question = True
    else:
        if re.match(r"^(do|does|did|are|is|was|were|have|had|can|could|would|should|why|what|how|when|where)\b", low):
            if len(answer.split()) <= 8:
                is_question = True
    signals["is_question"] = is_question

    # short / filler / depth heuristics
    words = answer.strip().split()
    signals["is_short"] = len(words) < 15
    signals["needs_followup"] = needs_followup(answer)
    depth_indicators = ["because", "so that", "therefore", "root cause", "bottleneck", "optimise", "optimize", "result"]
    signals["missing_depth"] = not any(k in low for k in depth_indicators)
    signals["contradiction"] = context_tracker.detect_contradiction(answer)
    filler_words = {"um", "uh", "like", "basically", "you know", "i guess", "maybe"}
    filler_count = sum(1 for w in words if w.lower().strip(".,!?") in filler_words)
    signals["filler_ratio"] = filler_count / max(1, len(words))

    # LLM classifier to check on/off-topic vs joke vs interjection
    def _llm_offtopic_classifier(llm: LLM, question: str, answer: str) -> Dict[str, object]:
        prompt = f"""
Classify whether the Answer is relevant to the Question. Return JSON only.

Question: "{question}"
Answer: "{answer}"

Labels:
- on_topic
- off_topic_personal
- off_topic_question
- joke
- refusal
- uncertain

Return exactly: {{ "label": "<label>", "confidence": 0.0NN }}
"""
        raw = llm.chat_once(prompt)
        try:
            json_start = raw.find("{")
            jtxt = raw[json_start:] if json_start != -1 else raw
            data = json.loads(jtxt)
            return {"label": data.get("label", "uncertain"), "confidence": float(data.get("confidence", 0.0))}
        except Exception:
            return {"label": "uncertain", "confidence": 0.0}

    # call classifier and set signals
    try:
        q = context_tracker.last_question()
        cls = _llm_offtopic_classifier(llm, q, answer)
        label = cls.get("label", "uncertain")
        signals["off_topic_label"] = label
        signals["off_topic_confidence"] = cls.get("confidence", 0.0)

        # If classifier says personal AND answer has a personal phrase, mark declarative interjection
        if label == "off_topic_personal" and any(phrase in low for phrase in personal_markers):
            signals["declarative_interjection"] = True
    except Exception:
        signals["off_topic_label"] = "uncertain"
        signals["off_topic_confidence"] = 0.0

    return signals