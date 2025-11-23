# tests/test_llm_client.py
from agent.llm_client import LLM

def test_chat_basic():
    a = LLM()
    resp = a.chat("Ask me one interview question.")
    assert isinstance(resp, str)
    assert len(resp) > 0