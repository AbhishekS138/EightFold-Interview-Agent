# agent/memory.py
# Small session memory for Q/A and state.
# Coded by Abhishek Sahoo

from typing import List, Dict, Any

class Memory:
    def __init__(self):
        self.name: str = ""
        self.role: str = ""
        self.qas: List[Dict[str, Any]] = []
        self.keywords: Dict[str, int] = {}
        self.planner_trace: List[Dict[str, Any]] = []

        # topics and coaching state
        self.topics: List[str] = ["sales", "communication", "closing", "objections"]
        self.current_topic_index: int = 0
        self.feedback_history: List[Dict[str, Any]] = []

        # menu and interjection history
        self.menu_active: bool = False
        self.menu_expected_round: int = -1
        self.menu_valid_for_rounds: int = 1
        self.interjection_history: List[Dict[str, Any]] = []

        # confusion tracking (for escalation if repeated)
        self.confusion_history: List[Dict[str, Any]] = []

    def set_persona(self, name: str, role: str):
        self.name = name or ""
        self.role = role or ""

    def add_qa(self, question: str, answer: str):
        self.qas.append({"q": question, "a": answer, "followups_used": 0})
        for w in answer.split():
            k = w.lower().strip(".,!?()")
            if len(k) > 3:
                self.keywords[k] = self.keywords.get(k, 0) + 1

    def increment_followup(self, q_index: int):
        if 0 <= q_index < len(self.qas):
            self.qas[q_index]["followups_used"] += 1

    def last_q_index(self) -> int:
        return len(self.qas) - 1

    def add_trace(self, entry: Dict[str, Any]):
        self.planner_trace.append(entry)

    def summary(self) -> Dict[str, Any]:
        return {
            "name": self.name,
            "role": self.role,
            "topics": self.topics,
            "current_topic": self.topics[self.current_topic_index] if self.topics else "",
            "qas": self.qas,
            "keywords": sorted(self.keywords.items(), key=lambda x: -x[1])
        }

    def next_topic(self) -> str:
        if not self.topics:
            return ""
        self.current_topic_index = (self.current_topic_index + 1) % len(self.topics)
        return self.topics[self.current_topic_index]

    def get_current_topic(self) -> str:
        return self.topics[self.current_topic_index] if self.topics else ""

    def record_feedback(self, round_idx: int, reason: str, text: str):
        self.feedback_history.append({"round": round_idx, "reason": reason, "feedback": text})

    def last_feedback_was_similar(self, reason: str) -> bool:
        if not self.feedback_history:
            return False
        return self.feedback_history[-1]["reason"] == reason

    # menu helpers
    def set_menu_active(self, current_round: int, valid_for_rounds: int = None):
        self.menu_active = True
        self.menu_expected_round = current_round
        if valid_for_rounds is not None:
            self.menu_valid_for_rounds = valid_for_rounds

    def clear_menu(self):
        self.menu_active = False
        self.menu_expected_round = -1

    def is_menu_active(self, current_round: int) -> bool:
        if not self.menu_active:
            return False
        if current_round - self.menu_expected_round <= self.menu_valid_for_rounds:
            return True
        self.clear_menu()
        return False

    # feedback suppression
    def reset_feedback_suppression(self):
        self.feedback_history = []

    # interjection trackers
    def record_interjection(self, round_idx: int, text: str):
        self.interjection_history.append({"round": round_idx, "text": text})

    def interjection_count_for_last_question(self, last_question_round: int = None) -> int:
        if last_question_round is None:
            threshold_round = max(0, self.interjection_history[-1]["round"] - 3) if self.interjection_history else 0
            return sum(1 for itm in self.interjection_history if itm["round"] >= threshold_round)
        else:
            return sum(1 for itm in self.interjection_history if itm["round"] == last_question_round)

    def clear_interjections(self):
        self.interjection_history = []

    # confusion trackers
    def record_confusion(self, round_idx: int, text: str):
        """Record that the candidate was confused for this round."""
        self.confusion_history.append({"round": round_idx, "text": text})

    def confusion_count_last_question(self, last_question_round: int = None) -> int:
        """
        Count confusion events for the last question window.
        If last_question_round is None, consider recent window (last 3 rounds).
        """
        if not self.confusion_history:
            return 0
        if last_question_round is None:
            threshold_round = max(0, self.confusion_history[-1]["round"] - 3)
            return sum(1 for itm in self.confusion_history if itm["round"] >= threshold_round)
        else:
            return sum(1 for itm in self.confusion_history if itm["round"] == last_question_round)

    def clear_confusion(self):
        self.confusion_history = []
