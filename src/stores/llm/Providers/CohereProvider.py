from ..LLMInterface import LLMInterface
from ..LLMEnums import CoHereEnums, DocumentTypeEnum
import cohere
import logging
import time
from typing import List

class CohereProvider(LLMInterface):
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

        self.client = cohere.Client(api_key= self.api_key)

        self.enums = CoHereEnums
        self.logger = logging.getLogger(__name__)

    def set_generation_model(self, model_id: str):
        self.generation_model_id = model_id

    def set_embedding_model(self, model_id: str, embedding_size: int):
        self.embedding_model_id = model_id
        self.embedding_size = embedding_size 

    # helper function do not put in interface
    def process_text(self, text: str) -> str:
        return text[:self.default_input_max_characters].strip()

    def generate_text(self, prompt: str, chat_history: list=[], max_output_tokens: int=None,
                      temperature: float=None):
        
        if not self.client:
            self.logger.error("Cohere client not initialized.")
            return None  
        
        if not self.generation_model_id:
            self.logger.error("Cohere generation model not set. Call set_generation_model() first.")
            return None    
        
        max_output_tokens = max_output_tokens if max_output_tokens else self.default_generation_max_output_tokens
        temperature = temperature if temperature else self.default_generation_temperature

        response = self.client.chat(
            model = self.generation_model_id,
            chat_history = chat_history,
            message = self.process_text(prompt),
            temperature = temperature,
            max_tokens = max_output_tokens
        )

        if not response or not response.text:
            self.logger.error("Cohere API call failed or returned empty response.")
            return None
        
        return response.text
    

    def embed_text(self, text: str, document_type: str = None) -> list:
        return self.embed_texts(texts=[text], document_type=document_type)[0]

    def embed_texts(self, texts: List[str], document_type: str = None) -> List[list]:
        if not self.client:
            self.logger.error("Cohere client not initialized.")
            return None  
        
        if not self.embedding_model_id:
            self.logger.error("Cohere embedding model not set. Call set_embedding_model() first.")
            return None 
        
        input_type = CoHereEnums.DOCUMENT
        if document_type == DocumentTypeEnum.QUERY.value:
            input_type = CoHereEnums.QUERY

        processed_texts = [self.process_text(text) for text in texts]
        embeddings = []
        batch_size = 64
        max_retries = 3

        for i in range(0, len(processed_texts), batch_size):
            batch_texts = processed_texts[i:i + batch_size]

            for attempt in range(max_retries):
                try:
                    response = self.client.embed(
                        model=self.embedding_model_id,
                        texts=batch_texts,
                        input_type=input_type,
                        embedding_types=["float"],
                    )
                    break
                except Exception as e:
                    if "429" not in str(e) or attempt == max_retries - 1:
                        raise

                    wait_seconds = min(2 ** attempt, 10)
                    self.logger.warning(
                        f"Cohere embedding rate limit hit. Retrying in {wait_seconds}s."
                    )
                    time.sleep(wait_seconds)

            if not response or not response.embeddings or not response.embeddings.float:
                self.logger.error("Cohere embedding API call failed or returned empty response.")
                return None

            embeddings.extend(response.embeddings.float)
        
        return embeddings


    def construct_prompt(self, prompt: str, role: str) -> str:
        return {
            "role": role,
            "text": self.process_text(prompt)
        }       
