# agent/llm_client.py
# Thin wrapper over HuggingFace InferenceClient with name safety.
# Coded by Abhishek Sahoo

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
        self.history = []
        self.system_prompt = {
            "role": "system",
            "content": "You are a helpful interview assistant. Ask concise interview questions and follow up when needed."
        }
        self.history.append(self.system_prompt)

    def chat(self, user_input: str):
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
        One-off chat that does not mutate session history.
        IMPORTANT: If address_name is None we add a system instruction telling the model
        NOT to invent or use any names. This prevents hallucinated names like 'John' when no name was provided.
        """
        messages = []
        if system_override:
            messages.append({"role": "system", "content": system_override})
        else:
            messages.append(self.system_prompt)

        if address_name:
            name_instr = (
                f"Address the candidate by their first name '{address_name.split()[0]}', "
                "but do NOT use their name as the interviewer's name."
            )
            messages.append({"role": "system", "content": name_instr})
        else:
            # explicit instruction: do not invent names if none provided
            messages.append({"role": "system", "content": "Do NOT invent or use any personal names in your response if no candidate name is provided."})

        messages.append({"role": "user", "content": prompt})

        completion = self.client.chat.completions.create(
            model=self.model,
            messages=messages
        )
        reply = completion.choices[0].message.content
        return reply

    def reset(self):
        self.history = [self.system_prompt]