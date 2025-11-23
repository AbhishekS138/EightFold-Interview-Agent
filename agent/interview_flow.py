# agent/interview_flow.py
# Orchestrate monitor -> planner -> executor for the interview session.
# Coded by Abhishek Sahoo

from typing import Optional
from agent.llm_client import LLM
from agent.context_tracker import ContextTracker
from agent.monitor import analyze_answer
from agent.memory import Memory
from agent.planner import Planner
from agent.executor import execute_action
from agent.conversation_style import build_interviewer_system_prompt

QUESTION_ACTIONS = {"ask_new_question", "ask_followup", "ask_clarify", "switch_topic"}

class InterviewSession:
    """Control interview flow, memory, planner, and execution."""
    DEFAULT_MAX_ROUNDS = 8

    def __init__(self, role: str = "software_engineer", difficulty: str = "college"):
        self.role = role
        self.difficulty = difficulty
        self.llm = LLM()
        self.context = ContextTracker()
        self.memory = Memory()
        self.planner = Planner(self.llm)
        self.round = 0
        self.max_rounds = self.DEFAULT_MAX_ROUNDS

        # initialize memory and system prompt
        self.memory.set_persona(name="", role=self.role)
        system_prompt = build_interviewer_system_prompt(self.role)
        self.llm.reset()
        self.llm.history.insert(0, {"role": "system", "content": system_prompt})

    def set_user_name(self, name: str):
        """Store user's name and refresh system prompt so LLM can use it appropriately."""
        self.memory.name = name.strip()
        system_prompt = build_interviewer_system_prompt(self.role, self.memory.name)
        self.llm.reset()
        self.llm.history.insert(0, {"role": "system", "content": system_prompt})

    def record_answer(self, answer: str):
        """Record user's answer in memory and context."""
        answer = answer.strip()
        last_q = self._last_question_text()
        self.memory.add_qa(last_q, answer)
        self.context.add_answer(answer)

    def _last_question_text(self) -> str:
        """Return the most recent assistant message (last question)."""
        hist = [m for m in self.llm.history if m["role"] == "assistant"]
        return hist[-1]["content"] if hist else ""

    def generate_intro(self) -> str:
        """
        Build a short dynamic intro.
        - If a name is provided, REQUIRE the model to start with 'Hello <Name>,'
        - If no name is provided, explicitly forbid inventing or using names.
        This prevents the model from hallucinating random names.
        """
        name_text = self.memory.name.split()[0] if self.memory.name else ""
        role_text = self.role.replace("_", " ")

        if name_text:
            # demand a greeting that includes the given name
            prompt = (
            f"Start the introduction with exactly: 'Hello {name_text},'\n"
            f"You are the interviewer. The candidate is {name_text}. The candidate is applying for the {role_text} role.\n"
            "Write one short sentence welcoming the candidate to the mock interview for that role.\n"
            "Write a second short sentence ending with 'Are you ready?'\n"
            "You must NOT imply that the candidate is the interviewer.\n"
            )

            # pass address_name for extra safety too
            try:
                intro = self.llm.chat_once(prompt, address_name=name_text)
                # ensure the produced intro starts with the name greeting
                if not intro.strip().startswith(f"Hello {name_text},"):
                    # fallback to a deterministic local intro if model ignored instruction
                    return f"Hello {name_text}, welcome to the {role_text} mock interview. Are you ready?"
                return intro.strip()
            except Exception:
                return f"Hello {name_text}, welcome to the {role_text} mock interview. Are you ready?"

        else:
            # explicit no-name instruction to avoid invented names
            prompt = (
                f"Introduce a short mock interview for the {role_text} role.\n"
                "IMPORTANT: Do NOT invent or use any personal names. If no name is provided, do not address the candidate by name.\n"
                "Write two short sentences and end with 'Are you ready?'."
            )
            try:
                intro = self.llm.chat_once(prompt, address_name=None)
                # If model still inserts a name, fallback to safe static intro
                low = intro.lower()
                if any(title in low for title in ["hello mr.", "hello ms.", "hello mrs.", "hello dr.", "hello "]) or any(name_token in intro for name_token in [",", "john", "sarah", "emily", "michael"]):
                    return f"Hello, welcome to the {role_text} mock interview. Are you ready?"
                return intro.strip()
            except Exception:
                return f"Hello, welcome to the {role_text} mock interview. Are you ready?"

    def next_question(self, last_answer: Optional[str] = None) -> str:
        """
        Run one monitor->planner->executor cycle and return the assistant text.
        Note: The caller should call record_answer(answer) before invoking next_question().
        """
        # initial starter question consumes the first round
        if self.round == 0:
            starter_q = self.llm.chat_once(
                f"Create one short, college-level starter question for a {self.role} role. Keep it simple and answerable by project experience.",
                address_name=self.memory.name if self.memory.name else None
            )
            self.llm.history.append({"role": "assistant", "content": starter_q})
            self.round += 1
            return starter_q

        # analyze last answer
        signals = analyze_answer(last_answer or "", self.context)

        # planner decides next action
        action = self.planner.plan(signals, self.memory, self._last_question_text(), last_answer or "", round_num=self.round)

        # log planner trace
        trace = {
            "round": self.round,
            "action": action,
            "signals": signals,
            "last_q": self._last_question_text(),
            "last_a": last_answer
        }
        self.memory.add_trace(trace)

        # execute action
        out_text = execute_action(action, self.llm, self.memory, self._last_question_text(), last_answer or "", round_num=self.round)

        # fallback if executor returned nothing
        if out_text is None or (isinstance(out_text, str) and out_text.strip() == ""):
            action = {"type": "ask_new_question", "payload": {}, "confidence": 0.5}
            out_text = execute_action(action, self.llm, self.memory, self._last_question_text(), last_answer or "", round_num=self.round)

        # record coaching feedback text into memory if applicable
        if action.get("type") == "provide_feedback" and out_text:
            reason = action.get("payload", {}).get("reason", "general")
            self.memory.record_feedback(self.round, reason, out_text)

        # record followup usage
        if action.get("type") in ("ask_followup", "ask_clarify"):
            parent_idx = self.memory.last_q_index()
            self.memory.increment_followup(parent_idx)

        # append assistant message to history
        if out_text:
            self.llm.history.append({"role": "assistant", "content": out_text})

        # advance round only for question-like actions
        action_type = action.get("type", "")
        if action_type in QUESTION_ACTIONS:
            self.round += 1

        return out_text

    def finished(self) -> bool:
        """
        Interview finishes when max rounds reached and no active menu.
        Keep session alive while a menu is active to allow 'switch'/'example'.
        """
        if self.memory.is_menu_active(self.round):
            return False
        return self.round >= self.max_rounds

    def summary(self):
        """Return collected Q/A and meta for feedback generation."""
        questions = [q["q"] for q in self.memory.qas]
        answers = [q["a"] for q in self.memory.qas]
        return {"questions": questions, "answers": answers, "meta": self.memory.summary()}