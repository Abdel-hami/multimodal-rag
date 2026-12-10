from ..LLMInterface import LLMInterface
from openai import OpenAI
import logging
from ..LLMEnum import OpenAIRolesEnum
from typing import List, Union
class OPENAIProvider(LLMInterface):

    def __init__(self, api_key: str, api_url:str=None,
                    default_max_input_characters:int=1000,
                    default_generation_max_output_tokens:int=1000,
                    default_temperature:float=0.1):

        self.api_key = api_key
        self.api_url = api_url
        self.default_max_input_characters = default_max_input_characters
        self.default_generation_max_output_tokens = default_generation_max_output_tokens
        self.default_temperature = default_temperature

        self.client = OpenAI(
            api_key=self.api_key,
            base_url=self.api_url or None,
        )

        self.generation_model_id = None

        self.embedding_model_id = None
        self.embedding_size = None

        self.enums = OpenAIRolesEnum
        self.logger = logging.getLogger(__name__)


    def set_generation_model(self, model_id: str):
        self.generation_model_id = model_id

    def set_embedding_model(self, model_id: str, embedding_size: int):
        self.embedding_model_id = model_id
        self.embedding_size = embedding_size

    def generate_text(self, prompt: str, chat_history:list=None,max_output_tokens: int=None, temperature: float = None):

        if not self.client:
            self.logger.error("Client is not initialized")
            return None
        if not self.generation_model_id:
            self.logger.error("Generation model is not set")
            return None

        max_tokens = max_output_tokens if max_output_tokens else self.default_generation_max_output_tokens
        temp = temperature if temperature is not None else self.default_temperature

        chat_history = list(chat_history or [])
        chat_history.append(self.construct_prompt(prompt, OpenAIRolesEnum.USER.value))

        response = self.client.chat.completions.create(
            model=self.generation_model_id,
            messages=chat_history,
            max_completion_tokens=max_tokens,
            temperature=temp
        )

        if not response or not response.choices or len(response.choices) == 0 or not response.choices[0].message.content :
            self.logger.error("Generation failed")
            return None

        return response.choices[0].message.content

    def embed_text(self, text: Union[str, List[str]], document_type: str=None):

        if not self.client:
            self.logger.error("Client is not initialized")
            return None
        if not self.embedding_model_id:
            self.logger.error("Embedding model is not set")
            return None

        if isinstance(text, str):
            text = [text]

        response = self.client.embeddings.create(
            input=text,
            model=self.embedding_model_id,
        )

        if not response or not response.data or len(response.data) == 0 or not response.data[0].embedding :
            self.logger.error("Embedding failed")
            return None

        return [rec.embedding for rec in response.data]

    def process_text(self, text: str):
        return text[:self.default_max_input_characters].strip()

    def construct_prompt(self, prompt: str, role: str):
        return {
            "role": role,
            "content": prompt
            # "content": self.process_text(prompt)
        }



