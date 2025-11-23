# agent/interview_flow.py

from typing import Optional
from agent.llm_client import LLM
from agent.followups import needs_followup, generate_llm_followup
from agent.conversation_style import build_interviewer_system_prompt
from agent.context_tracker import ContextTracker

class InterviewSession:
    def __init__(self, role: str = "software_engineer", difficulty: str = "college"):
        self.role = role
        self.difficulty = difficulty  # new: difficulty level
        self.llm = LLM()
        self.context = ContextTracker()
        self.user_name: Optional[str] = None
        self.round = 0
        self.max_rounds = 6

        # Build system prompt tuned for conversational quality and adaptiveness
        system_prompt = build_interviewer_system_prompt(role)
        self.llm.reset()
        self.llm.history.insert(0, {"role": "system", "content": system_prompt})


    def set_user_name(self, name: str):
        self.user_name = name.strip()

        # Rebuild system prompt with name-awareness
        system_prompt = build_interviewer_system_prompt(self.role, self.user_name)
        self.llm.reset()
        self.llm.history.insert(0, {"role": "system", "content": system_prompt})

    def generate_intro(self):
        prompt = (
            f"Introduce the interview session to the candidate "
            f"{self.user_name if self.user_name else ''} in 2–3 concise sentences. "
            f"Explain what the interview will cover and ask if they are ready."
        )
        return self.llm.chat_once(prompt, address_name=self.user_name)

    def generate_first_question(self):
        if self.difficulty == "college":
            # simple LLM hint that keeps the question short and accessible
            prompt = (
                f"Create one short, college-level interview question for a {self.role} role. "
                "The question should be easy to answer using a coursework/project example. "
                "Avoid large system-design or production-scale wording. Keep it upto 2-3 sentences."
            )
            # Use chat_once to avoid polluting history
            q = self.llm.chat_once(prompt, address_name=self.user_name if self.user_name else None)
            # fallback static templates if LLM returns something too advanced
            if q and isinstance(q, str) and len(q.split()) <= 40:
                return q.strip()
            # fallback pool (safe)
            fallback_pool = [
                "Tell me about a small project where you fixed a bug or performance issue.",
                "Describe one project you worked on and what you learned.",
                "Explain a time you tested and debugged a piece of code — what steps did you take?",
            ]
            # rotate by round index for variety
            return fallback_pool[self.round % len(fallback_pool)]
        else:
            # keep the original (intermediate / senior) behavior
            prompt = (
                f"Generate a high-quality interview question for a {self.role} role at {self.difficulty} level. "
                "Make it insightful but appropriate for the level requested."
            )
            return self.llm.chat(prompt)


    def record_answer(self, answer: str):
        answer = answer.strip()
        if answer:
            self.context.add_answer(answer)


    def next_question(self, answer: Optional[str] = None):
        if self.round == 0:
            self.round += 1
            return self.generate_first_question()

        if answer:
            self.context.add_answer(answer)

            # Contradiction detection
            if self.context.detect_contradiction(answer):
                return self.llm.chat_once(
                    f"The candidate said: {answer}\n"
                    "This seems inconsistent with previous answers. Ask for clarification.",
                    address_name=self.user_name
                )

            # Missing depth
            if self.context.missing_depth(answer):
                return self.llm.chat_once(
                    f"The candidate answered: {answer}\n"
                    "Ask a deeper probing question requiring reasoning, causality, or root-cause explanation.",
                    address_name=self.user_name
                )

            # Follow-up rules
        if needs_followup(answer):
            # choose follow-up style depending on difficulty
            if self.difficulty == "college":
                # produce a single short follow-up asking for a concrete example or clarification
                follow_prompt = (
                    f"The candidate answered: \"{answer}\". "
                    "Generate one concise, college-level follow-up question that asks for a concrete example "
                    "or clarifies the candidate's actions. Keep it short and easy to answer."
                )
                follow = self.llm.chat_once(follow_prompt, address_name=self.user_name if self.user_name else None)
                if follow and len(follow.split()) <= 40:
                    return follow.strip()
                # fallback static
                return "Can you give a simple example of what you did and what the result was?"
            else:
                # existing LLM follow-up logic for higher difficulty
                return generate_llm_followup(self.llm, answer, self.role, self.user_name)


        # Otherwise, ask a new adaptive question
        self.round += 1
        return self.llm.chat_once(
            f"Based on the candidate's earlier answers: {self.context.answers[-1] if self.context.answers else ''}\n"
            f"Ask a new high-quality, context-aware interview question for a {self.role} role.",
            address_name=self.user_name
        )

    def finished(self):
        return self.round >= self.max_rounds

    def summary(self):
        return {
            "questions": [entry["content"] for entry in self.llm.history if entry["role"] == "assistant"],
            "answers": self.context.answers
        }
