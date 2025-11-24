# agent/planner.py
# Decide the next action based on signals and memory.
# Coded by Abhishek Sahoo
#
# Short, clear comments; tolerant handling for single-word menu responses
# (example / switch) so the user can type 'example' and not accidentally trigger
# a topic switch. Added explicit handling for 'is_invalid' and improved
# confusion escalation using memory.confusion_count_last_question().

import json
from typing import Dict, Any, Optional
from agent.llm_client import LLM

class Planner:
    def __init__(self, llm: Optional[LLM] = None):
        self.llm = llm or LLM()
        # deterministic rule order
        self.rule_actions = [
            ("contradiction", "ask_clarify"),
            ("is_empty", "ask_clarify"),
            ("needs_followup", "ask_followup"),
            ("is_short", "ask_followup")
        ]

    def plan(self, signals: Dict[str, Any], memory, last_question: str, last_answer: str, round_num: int = 0) -> Dict[str, Any]:
        """
        Decide an action based on signals + memory.
        Now honors menu signals with a tolerant check: accept if memory.menu_active
        or memory.is_menu_active(round_num) is True.
        Provides escalation for confusion: first confusion -> ask_clarify,
        repeated confusion -> provide_feedback (coaching).
        Handles invalid inputs (punctuation-only / digits-only) by asking for clarification/feedback.
        """
        # NEW: handle pure interrogative/interjection replies from the candidate
        if signals.get("is_question"):
            return {
                "type": "handle_interjection",
                "payload": {"reason": "user_asked_back"},
                "confidence": 0.98
            }

        # handle personal off-topic
        label = signals.get("off_topic_label", "uncertain")
        conf = signals.get("off_topic_confidence", 0.0)

        if label == "off_topic_personal" and conf > 0.4:
            return {"type": "handle_personal_offtopic", "payload": {"reason": "personal_pref"}, "confidence": 0.98}

        if label == "off_topic_question" and conf > 0.4:
            return {"type": "handle_interjection", "payload": {"reason": "user_asked_back"}, "confidence": 0.98}

        if label == "joke" and conf > 0.5:
            return {"type": "handle_joke", "payload": {"reason": "user_joked"}, "confidence": 0.9}

        # --- TOLERANT MENU HANDLING ---
        # Accept if either memory.menu_active (a recent offering) is True OR
        # memory.is_menu_active(round_num) reports active.
        if signals.get("menu_example"):
            try:
                menu_ok = getattr(memory, "menu_active", False) or memory.is_menu_active(round_num)
            except Exception:
                menu_ok = getattr(memory, "menu_active", False)
            if menu_ok:
                memory.clear_menu()
                memory.reset_feedback_suppression()
                memory.clear_interjections()
                return {
                    "type": "show_example",
                    "payload": {"reason": "user_requested_example"},
                    "confidence": 1.0
                }

        if signals.get("menu_switch"):
            try:
                menu_ok = getattr(memory, "menu_active", False) or memory.is_menu_active(round_num)
            except Exception:
                menu_ok = getattr(memory, "menu_active", False)
            if menu_ok:
                memory.clear_menu()
                memory.reset_feedback_suppression()
                memory.clear_interjections()
                return {
                    "type": "switch_topic",
                    "payload": {"reason": "user_requested_switch"},
                    "confidence": 1.0
                }

        # --- INVALID INPUT HANDLING (edge cases like "!!!", "123") ---
        if signals.get("is_invalid"):
            # ask a short clarifying question first; if repeated, escalate to feedback
            memory.record_confusion(round_num, last_answer)
            count = memory.confusion_count_last_question(round_num)
            if count <= 1:
                return {"type": "ask_clarify", "payload": {"reason": "invalid_input"}, "confidence": 0.95}
            else:
                return {"type": "provide_feedback", "payload": {"reason": "invalid_input_repeated", "tone": "constructive"}, "confidence": 0.9}

        # Refusal / idk detection
        if signals.get("refusal"):
            r = signals["refusal"]
            payload = {"reason": "refusal_strong", "tone": "negative"} if r == "strong" else {"reason": "refusal_soft", "tone": "negative"}
            return {"type": "provide_feedback", "payload": payload, "confidence": 0.98}

        if signals.get("idk"):
            payload = {"reason": "idk", "tone": "negative"}
            return {"type": "provide_feedback", "payload": payload, "confidence": 0.98}

        # --- CONFUSION HANDLING ---
        if signals.get("confused"):
            # record confusion in memory and check history to decide escalation
            try:
                memory.record_confusion(round_num, last_answer)
            except Exception:
                pass
            count = memory.confusion_count_last_question(round_num)
            # first confusion -> ask clarifying question
            if count <= 1:
                return {"type": "ask_clarify", "payload": {"reason": "confusion_detected"}, "confidence": 0.95}
            # repeated confusion -> provide short coaching + menu (offer example/switch)
            else:
                payload = {"reason": "confusion_persistent", "tone": "constructive"}
                return {"type": "provide_feedback", "payload": payload, "confidence": 0.92}

        # deterministic rules
        for sig, action in self.rule_actions:
            if signals.get(sig):
                payload = {"reason": sig}
                return {"type": action, "payload": payload, "confidence": 0.95}

        # occasional coaching for filler / missing depth
        if (signals.get("filler_ratio", 0.0) > 0.12 or signals.get("missing_depth")) and not memory.last_feedback_was_similar("depth_or_filler"):
            if round_num % 2 == 0:
                return {"type": "provide_feedback", "payload": {"reason": "missing_depth_or_filler", "tone": "constructive"}, "confidence": 0.82}

        # if many followups used, switch topic
        last_q_idx = memory.last_q_index()
        if last_q_idx >= 0 and memory.qas and memory.qas[last_q_idx].get("followups_used", 0) >= 2:
            return {"type": "switch_topic", "payload": {"reason": "too_many_followups"}, "confidence": 0.9}

        # hybrid: ask LLM planner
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

        # fallback
        return {"type": "ask_new_question", "payload": {}, "confidence": 0.5}

    def _build_planner_prompt(self, last_question: str, last_answer: str, memory) -> str:
        sample = {
            "type": "ask_followup",
            "payload": {"reason": "answer too short"},
            "confidence": 0.9
        }
        prompt = (
            "You are a concise planner for an interviewer. Given the last question and answer plus a short session summary, "
            "return ONLY a JSON object with keys: type, payload, confidence. Allowed types: ask_followup, ask_clarify, ask_new_question, offer_choice, summarize, switch_topic, provide_feedback, show_example, end. "
            "Payload can include small fields like reason or options. Confidence is 0-1.\n\n"
            f"Last question: {last_question}\n"
            f"Last answer: {last_answer}\n"
            f"Session summary (short): name={memory.name}, role={memory.role}, current_topic={memory.get_current_topic()}, keywords={list(memory.keywords.keys())[:8]}\n\n"
            f"Return a single JSON. Example: {json.dumps(sample)}"
        )
        return prompt
