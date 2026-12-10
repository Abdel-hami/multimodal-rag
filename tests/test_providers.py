from types import SimpleNamespace
from unittest.mock import Mock
import httpx
from openai import OpenAI
from stores.llm.providers.OPENAIProvider import OPENAIProvider
from stores.llm.providers.CoHereProvider import CoHereProvider
from helpers.config import Config


def test_openai_custom_endpoint_and_prompt_history():
    provider = OPENAIProvider(api_key="test-only", api_url="http://local-test/v1")
    assert str(provider.client.base_url) == "http://local-test/v1/"
    requests = []
    def respond(request):
        import json
        requests.append(json.loads(request.content))
        return httpx.Response(200, json={"id": "test", "object": "chat.completion", "created": 0,
            "model": "test-model", "choices": [{"index": 0, "finish_reason": "stop",
            "message": {"role": "assistant", "content": "answer"}}]})
    provider.client = OpenAI(api_key="test-only", base_url="http://local-test/v1", http_client=httpx.Client(transport=httpx.MockTransport(respond)))
    provider.set_generation_model("test-model")
    history = [{"role": "system", "content": "use documents"}]
    assert provider.generate_text("first", chat_history=history, temperature=0) == "answer"
    provider.generate_text("second")
    assert len(history) == 1
    assert len(requests[0]["messages"]) == 2 and len(requests[1]["messages"]) == 1
    assert requests[0]["temperature"] == 0
    provider.client.close()


def test_cohere_preserves_system_prompt():
    provider = CoHereProvider(api_key="test-only")
    provider.set_generation_model("test-model")
    provider.client = SimpleNamespace(chat=Mock(return_value=SimpleNamespace(message=SimpleNamespace(content=[SimpleNamespace(type="text", text="answer")]))))
    history = [{"role": "system", "content": "use only documents"}]
    assert provider.generate_text("question", chat_history=history) == "answer"
    assert provider.client.chat.call_args.kwargs["messages"][0] == history[0]
    assert len(history) == 1


def test_database_url_quotes_password_and_normalizes_provider_names():
    config = Config(_env_file=None, POSTGRES_PASSWORD="p@ss:/%word", VECTOR_DB_BACKEND="PGVECTOR")
    assert config.postgres_url().password == "p@ss:/%word"
    assert config.VECTOR_DB_BACKEND == "pgvector"
