from src.config import LLM_TIMEOUT_SECONDS
from src.llm.gemini_provider import GeminiProvider
from src.llm.openai_provider import OpenAIProvider


def test_every_provider_client_has_a_timeout():
    assert OpenAIProvider("k")._client.timeout == LLM_TIMEOUT_SECONDS
    http_options = GeminiProvider("k")._client._api_client._http_options
    assert http_options.timeout == LLM_TIMEOUT_SECONDS * 1000
