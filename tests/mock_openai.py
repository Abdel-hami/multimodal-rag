"""Deterministic OpenAI wire-format test service. Never used in production."""
import hashlib
import math
import re
from fastapi import FastAPI

app = FastAPI(title="Test-only LLM stub")


@app.get("/health")
def health():
    return {"status": "ok", "test_only": True}


@app.post("/v1/embeddings")
def embeddings(body: dict):
    texts = body["input"]
    if isinstance(texts, str):
        texts = [texts]
    vectors = []
    for text in texts:
        vector = [0.0] * 8
        for word in re.findall(r"\w+", text.lower()):
            vector[hashlib.sha256(word.encode()).digest()[0] % 8] += 1
        if not any(vector):
            vector[0] = 1
        norm = math.sqrt(sum(v * v for v in vector))
        vectors.append([v / norm for v in vector])
    return {"object": "list", "model": body["model"], "data": [
        {"object": "embedding", "index": i, "embedding": vector} for i, vector in enumerate(vectors)
    ], "usage": {"prompt_tokens": len(texts), "total_tokens": len(texts)}}


@app.post("/v1/chat/completions")
def chat(body: dict):
    prompt = body["messages"][-1]["content"]
    answer = "ORCHID reference number 42 appears in the supplied documents." if "ORCHID" in prompt.upper() else "No matching fact in the supplied context."
    return {"id": "chatcmpl-local-test", "object": "chat.completion", "created": 0,
            "model": body["model"], "choices": [{"index": 0, "message": {
                "role": "assistant", "content": answer}, "finish_reason": "stop"}],
            "usage": {"prompt_tokens": 1, "completion_tokens": 1, "total_tokens": 2}}
