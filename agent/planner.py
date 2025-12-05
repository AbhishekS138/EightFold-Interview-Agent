# agent/planner.py
# Decide the next action based on signals and memory.
# Coded by Abhishek Sahoo

import json
from typing import Dict, Any, Optional
from agent.llm_client import LLM

class Planner:
    def __init__(self, llm: Optional[LLM] = None):
        self.llm = llm or LLM()
        self.rule_actions = [
            ("contradiction", "ask_clarify"),
            ("is_empty", "ask_clarify"),
            ("needs_followup", "ask_followup"),
            ("is_short", "ask_followup")
        ]

    def plan(self, signals: Dict[str, Any], memory, last_question: str, last_answer: str, round_num: int = 0) -> Dict[str, Any]:
        """
        Return an action dict: {type, payload, confidence}.
        """
        # detect question-like interjections
        is_interjection = False
        interjection_type = None

        if signals.get("is_question"):
            is_interjection = True
            interjection_type = "question"
        elif signals.get("off_topic_label") == "off_topic_personal" and signals.get("off_topic_confidence", 0.0) > 0.35:
            is_interjection = True
            interjection_type = "personal"

        if is_interjection:
            try:
                count_recent = memory.interjection_count_for_last_question(None)
            except Exception:
                count_recent = 0
            ESCALATE_AFTER = 2
            if count_recent >= ESCALATE_AFTER:
                return {
                    "type": "persistent_interjection",
                    "payload": {"reason": "persistent_interjection", "tone": "negative"},
                    "confidence": 1.0
                }
            return {
                "type": "handle_interjection" if interjection_type == "question" else "handle_personal_offtopic",
                "payload": {"reason": interjection_type},
                "confidence": 0.95
            }

        # declarative personal statements handling
        if signals.get("declarative_interjection"):
            try:
                count_recent = memory.interjection_count_for_last_question(None)
            except Exception:
                count_recent = 0
            ESCALATE_AFTER = 2
            if count_recent >= ESCALATE_AFTER:
                return {
                    "type": "persistent_interjection",
                    "payload": {"reason": "persistent_interjection", "tone": "negative"},
                    "confidence": 1.0
                }
            return {
                "type": "handle_personal_offtopic",
                "payload": {"reason": "personal_statement"},
                "confidence": 0.95
            }

        # handle richer off-topic labels
        label = signals.get("off_topic_label", "uncertain")
        conf = signals.get("off_topic_confidence", 0.0)
        if label == "off_topic_personal" and conf > 0.4:
            return {"type": "handle_personal_offtopic", "payload": {"reason": "personal_pref"}, "confidence": 0.98}
        if label == "off_topic_question" and conf > 0.4:
            return {"type": "handle_interjection", "payload": {"reason": "user_asked_back"}, "confidence": 0.98}
        if label == "joke" and conf > 0.5:
            return {"type": "handle_joke", "payload": {"reason": "user_joked"}, "confidence": 0.9}

        # honor menu choices when active
        if signals.get("menu_example") and memory.is_menu_active(round_num):
            memory.clear_menu()
            memory.reset_feedback_suppression()
            memory.clear_interjections()
            return {"type": "show_example", "payload": {"reason": "user_requested_example"}, "confidence": 1.0}

        if signals.get("menu_switch") and memory.is_menu_active(round_num):
            memory.clear_menu()
            memory.reset_feedback_suppression()
            memory.clear_interjections()
            return {"type": "switch_topic", "payload": {"reason": "user_requested_switch"}, "confidence": 1.0}

        # refusal / idk handling
        if signals.get("refusal"):
            r = signals["refusal"]
            payload = {"reason": "refusal_strong", "tone": "negative"} if r == "strong" else {"reason": "refusal_soft", "tone": "negative"}
            return {"type": "provide_feedback", "payload": payload, "confidence": 0.98}
        if signals.get("idk"):
            return {"type": "provide_feedback", "payload": {"reason": "idk", "tone": "negative"}, "confidence": 0.98}

        # deterministic rules (clarify / follow-up)
        for sig, action in self.rule_actions:
            if signals.get(sig):
                return {"type": action, "payload": {"reason": sig}, "confidence": 0.95}

        # occasional coaching for filler/depth
        if (signals.get("filler_ratio", 0.0) > 0.12 or signals.get("missing_depth")) and not memory.last_feedback_was_similar("depth_or_filler"):
            if round_num % 2 == 0:
                return {"type": "provide_feedback", "payload": {"reason": "missing_depth_or_filler", "tone": "constructive"}, "confidence": 0.82}

        # too many follow-ups -> move on
        last_q_idx = memory.last_q_index()
        if last_q_idx >= 0 and memory.qas and memory.qas[last_q_idx].get("followups_used", 0) >= 2:
            return {"type": "switch_topic", "payload": {"reason": "too_many_followups"}, "confidence": 0.9}

        # hybrid: ask the LLM planner for a suggestion if none of the rules fired
        try:
            planner_prompt = self._build_planner_prompt(last_question, last_answer, memory)
            raw = self.llm.chat_once(planner_prompt, address_name=memory.name if memory.name else None)
            json_start = raw.find("{")
            json_text = raw[json_start:] if json_start != -1 else raw
            action = json.loads(json_text)
            if "type" in action:
                action.setdefault("payload", {})
                action.setdefault("confidence", 0.6)
                return action
        except Exception:
            pass

        # default: ask a new question
        return {"type": "ask_new_question", "payload": {}, "confidence": 0.5}

    def _build_planner_prompt(self, last_question: str, last_answer: str, memory) -> str:
        sample = {"type": "ask_followup", "payload": {"reason": "answer too short"}, "confidence": 0.9}
        prompt = (
            "You are a concise planner for an interviewer. Given the last question and answer plus a short session summary, "
            "return ONLY a JSON object with keys: type, payload, confidence.\n\n"
            f"Last question: {last_question}\n"
            f"Last answer: {last_answer}\n"
            f"Session summary: name={memory.name}, role={memory.role}, current_topic={memory.get_current_topic()}, keywords={list(memory.keywords.keys())[:8]}\n\n"
            f"Example: {json.dumps(sample)}"
        )
        return prompt