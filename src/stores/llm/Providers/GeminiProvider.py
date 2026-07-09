from click import prompt

from ..LLMInterface import LLMInterface
from ..LLMEnums import DocumentTypeEnum, GeminiEnums
from google import genai
from google.genai import types
from typing import List

import logging


class GeminiProvider(LLMInterface):
    def __init__(self, api_key: str,
                 default_input_max_characters: int = 1000,
                 default_generation_max_output_tokens: int = 1000,
                 default_generation_temperature: float = 0.1):

        self.api_key = api_key

        self.default_input_max_characters = default_input_max_characters
        self.default_generation_max_output_tokens = default_generation_max_output_tokens
        self.default_generation_temperature = default_generation_temperature

        self.generation_model_id = None

        self.embedding_model_id = None
        self.embedding_size = None

        self.client = genai.Client(
            api_key=self.api_key
        )

        self.enums = GeminiEnums
        self.logger = logging.getLogger(__name__)

    def set_generation_model(self, model_id: str):
        self.generation_model_id = model_id

    def set_embedding_model(self, model_id: str, embedding_size: int):
        self.embedding_model_id = model_id
        self.embedding_size = embedding_size

    def process_text(self, text: str) -> str:
        text = str(text)
        return text[:self.default_input_max_characters].strip()

    def _normalize_role(self, role: str) -> str:
        role = str(role).lower()

        if role == GeminiEnums.ASSISTANT.value:
            return "model"

        if role == GeminiEnums.SYSTEM.value:
            return "user"

        return "user"

    def generate_text(self, prompt: str, chat_history: list = None, max_output_tokens: int = None,
                      temperature: float = None):

        if not self.client:
            self.logger.error("Gemini client not initialized.")
            return None

        if not self.generation_model_id:
            self.logger.error("Generation model not set. Call set_generation_model() first.")
            return None

        max_output_tokens = max_output_tokens if max_output_tokens else self.default_generation_max_output_tokens
        temperature = temperature if temperature else self.default_generation_temperature

        formatted_contents = []

        if chat_history:
            for message in chat_history:
                if isinstance(message, types.Content):
                    formatted_contents.append(message)
                    continue

                if isinstance(message, dict):
                    role = message.get("role", "user")
                    text = message.get("text", message.get("content", ""))

                    formatted_contents.append(
                        self.construct_prompt(prompt=text, role=role)
                    )
                    continue

                formatted_contents.append(
                    self.construct_prompt(prompt=message, role=GeminiEnums.USER.value)
                )

        formatted_contents.append(
            self.construct_prompt(prompt=prompt, role=GeminiEnums.USER.value)
        )

        response = self.client.models.generate_content(
            model=self.generation_model_id,
            contents=formatted_contents,
            config=types.GenerateContentConfig(
                temperature=temperature,
                max_output_tokens=max_output_tokens
            )
        )

        if not response or not response.text:
            self.logger.error("No response or empty response from Gemini API.")
            return None

        return response.text

    def embed_text(self, text: str, document_type: str = None) -> list:
        return self.embed_texts(texts=[text], document_type=document_type)[0]

    def embed_texts(self, texts: List[str], document_type: str = None) -> List[list]:

        if not self.client:
            self.logger.error("Gemini client not initialized.")
            return None

        if not self.embedding_model_id:
            self.logger.error("Embedding model not set. Call set_embedding_model() first.")
            return None

        input_type = GeminiEnums.DOCUMENT
        if document_type == DocumentTypeEnum.QUERY.value:
            input_type = GeminiEnums.QUERY

        response = self.client.models.embed_content(
            model=self.embedding_model_id,
            contents=[self.process_text(text) for text in texts],
            config=types.EmbedContentConfig(
                task_type=input_type.value,
            )
        )

        if not response or not response.embeddings or len(response.embeddings) == 0:
            self.logger.error("No embedding data returned from Gemini API.")
            return None

        return [embedding.values for embedding in response.embeddings]
    
    def construct_prompt(self, prompt: str, role: str = "user") -> types.Content:
        return types.Content(
            role=self._normalize_role(role),
            parts=[types.Part.from_text(text=self.process_text(prompt))]
        )
