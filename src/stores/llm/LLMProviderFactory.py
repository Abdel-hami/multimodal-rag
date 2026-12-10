from .providers import OPENAIProvider, CoHereProvider
from .LLMEnum import LLMEnum

class LLMProviderFactory:

    def __init__(self, setting:dict):
        self.config = setting

    def create(self,provider:str):
        provider = provider.lower()
        key = self.config.OPENAI_API_KEY if provider == "openai" else self.config.COHERE_API_KEY
        if not key:
            raise ValueError(f"Configure {provider.upper()}_API_KEY in the project .env file")
        if provider == LLMEnum.OPENAI.value:
            return OPENAIProvider(
                api_key = self.config.OPENAI_API_KEY,
                api_url = self.config.OPENAI_API_URL,
                default_max_input_characters=self.config.INPUT_DAFAULT_MAX_CHARACTERS,
                default_generation_max_output_tokens=self.config.GENERATION_DAFAULT_MAX_TOKENS,
                default_temperature=self.config.GENERATION_DAFAULT_TEMPERATURE
            )

        if provider == LLMEnum.COHERE.value:
            return CoHereProvider(
                api_key = self.config.COHERE_API_KEY,
                default_max_input_characters=self.config.INPUT_DAFAULT_MAX_CHARACTERS,
                default_generation_max_output_tokens=self.config.GENERATION_DAFAULT_MAX_TOKENS,
                default_temperature=self.config.GENERATION_DAFAULT_TEMPERATURE
            )

        raise ValueError(f"Unsupported LLM provider: {provider}")
