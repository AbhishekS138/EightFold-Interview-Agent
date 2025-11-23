# agent/llm_client.py
import os
from dotenv import load_dotenv
from huggingface_hub import InferenceClient

load_dotenv()

HF_TOKEN = os.getenv("HF_API_TOKEN")
if not HF_TOKEN:
    raise RuntimeError("HF_API_TOKEN missing. Add it to .env or environment variables.")

DEFAULT_MODEL = "meta-llama/Llama-3.1-8B-Instruct"

class LLM:
    def __init__(self, model_name: str = DEFAULT_MODEL):
        self.model = model_name
        self.client = InferenceClient(token=HF_TOKEN)
        # stored chat history used for context-aware calls via self.chat()
        self.history = []
        self.system_prompt = {
            "role": "system",
            "content": "You are a helpful interview assistant. Ask concise interview questions and follow up when answers are short or lack examples."
        }
        self.history.append(self.system_prompt)

    def chat(self, user_input: str):
        """
        Stateful chat: append the user input to history, call the chat completion,
        then append assistant response to history (keeps conversation state).
        """
        self.history.append({"role": "user", "content": user_input})
        completion = self.client.chat.completions.create(
            model=self.model,
            messages=self.history
        )
        reply = completion.choices[0].message.content
        self.history.append({"role": "assistant", "content": reply})
        return reply

    def chat_once(self, prompt: str, system_override: str = None, address_name: str = None, max_tokens: int = 512):
        """
        One-off chat completion that does NOT modify `self.history`.
        Useful for generating follow-ups, intros, and name-addressing lines without polluting state.

        - `system_override`: optional system message string to use for this single call.
        - `address_name`: if provided, we hint to the model to address the candidate by name where appropriate.
        """
        messages = []
        if system_override:
            messages.append({"role": "system", "content": system_override})
        else:
            # include a minimal system instruction to keep the assistant focused
            messages.append(self.system_prompt)

        # If we want the model to address the user by name, include a small instruction
        if address_name:
            # Keep this instruction short and explicit to prevent the model from assuming identity
            name_instr = (
                f"Address the candidate by their first name '{address_name.split()[0]}', "
                "but do NOT use their name as the interviewer's name or say 'I'm <name>'."
            )
            messages.append({"role": "system", "content": name_instr})

        messages.append({"role": "user", "content": prompt})

        completion = self.client.chat.completions.create(
            model=self.model,
            messages=messages
        )
        reply = completion.choices[0].message.content
        return reply

    def reset(self):
        """Reset history to only the system prompt (useful to restart a session)."""
        self.history = [self.system_prompt]
