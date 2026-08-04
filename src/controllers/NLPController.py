from .BaseController import BaseController
from models.db_schemes import Project, DataChunk
from stores.llm.LLMEnums import DocumentTypeEnum
from typing import List, Dict, Optional, Union
from google.genai.errors import ClientError
import json
import logging

class NLPController(BaseController):

    def __init__(self, vectordb_client, generation_client, embedding_client, template_parser=None) -> None:
        super().__init__()
        self.vectordb_client = vectordb_client
        self.generation_client = generation_client
        self.embedding_client = embedding_client
        self.template_parser = template_parser

        self.logger = logging.getLogger(__name__)

    def _provider_name(self, client) -> str:
        return client.__class__.__name__.replace("Provider", "").upper()

    def create_collection_name(self, project_id: Union[str, int]) -> str:
        return f"collection_{self.vectordb_client.default_vector_size}_{project_id}".strip()

    async def reset_vector_db_collection(self, project: Project):
        collection_name = self.create_collection_name(project_id=project.project_id)
        return await self.vectordb_client.delete_collection(
            collection_name=collection_name
        )
    
    async def get_vector_db_collection_info(self, project: Project):
        collection_name = self.create_collection_name(project_id=project.project_id)
        collection_info = await self.vectordb_client.get_collection_info(
            collection_name=collection_name
        )
        if not collection_info:
            return None
        return json.loads(
            json.dumps(collection_info, default=lambda x: x.__dict__)
        )
    
    async def index_info_vector_db(self, project: Project, chunks: List[DataChunk],
                             chunk_ids: List[int] = None,
                             do_reset: bool = False):
        embedding_backend = self._provider_name(self.embedding_client)
        vectordb_backend = self._provider_name(self.vectordb_client)
        
        # step1: get collection name
        collection_name = self.create_collection_name(project_id=project.project_id)

        #step2: mange items in collection
        texts = [chunk.chunk_text for chunk in chunks]
        metadata = [chunk.chunk_metadata for chunk in chunks]

        try:
            vectors = self.embedding_client.embed_texts(
                texts=texts,
                document_type=DocumentTypeEnum.DOCUMENT.value
            )
        except ClientError as e:
            error_message = f"Embedding request failed using {embedding_backend}: {e}"
            self.logger.error(f"{error_message} for project {project.project_id}")
            return {
                "success": False,
                "error": error_message,
                "stage": "embedding"
            }
        except Exception as e:
            error_message = f"Unexpected embedding error using {embedding_backend}: {e}"
            self.logger.error(f"{error_message} for project {project.project_id}")
            return {
                "success": False,
                "error": error_message,
                "stage": "embedding"
            }

        if not vectors or not vectors[0]:
            error_message = f"No vectors generated using {embedding_backend}."
            self.logger.error(f"{error_message} Project {project.project_id}")
            return {
                "success": False,
                "error": error_message,
                "stage": "embedding"
            }

        actual_embedding_size = len(vectors[0])
        self.embedding_client.embedding_size = actual_embedding_size

        existing_vector_size = await self.vectordb_client.get_collection_vector_size(
            collection_name=collection_name
        )

        if existing_vector_size and existing_vector_size != actual_embedding_size:
            if do_reset:
                self.logger.warning(
                    f"Resetting collection {collection_name} because vector size changed "
                    f"from {existing_vector_size} to {actual_embedding_size}"
                )
            else:
                error_message = (
                    f"Collection {collection_name} in {vectordb_backend} expects vector size "
                    f"{existing_vector_size}, but {embedding_backend} returned {actual_embedding_size}. "
                    f"Re-run with do_reset=1."
                )
                self.logger.error(
                    f"Collection {collection_name} expects vector size {existing_vector_size}, "
                    f"but embedding provider returned {actual_embedding_size}. Re-run with do_reset=1."
                )
                return {
                    "success": False,
                    "error": error_message,
                    "stage": "collection_validation"
                }

        #step3: create collection if not exists
        _ = await self.vectordb_client.create_collection(
            collection_name=collection_name,
            embedding_size=actual_embedding_size,
            do_reset=do_reset
        )

        #step4: insert items into collection
        is_inserted = await self.vectordb_client.insert_many(
            collection_name=collection_name,
            texts=texts,
            vectors=vectors,
            metadatas=metadata,
            record_ids=chunk_ids
        )

        if not is_inserted:
            error_message = getattr(
                self.vectordb_client,
                "last_error",
                f"Unknown insert error in {vectordb_backend}."
            )
            return {
                "success": False,
                "error": error_message,
                "stage": "vectordb_insert"
            }

        return {
            "success": True,
            "error": None,
            "stage": None
        }
    
    async def search_vector_db_collection(self, project: Project, text: str, limit: int = 5):
        embedding_backend = self._provider_name(self.embedding_client)

        # step1: get collection name
        collection_name = self.create_collection_name(project_id=project.project_id)
        
        # step2: embedding query text
        try:
            query_vector = self.embedding_client.embed_text(
                text=text,
                document_type=DocumentTypeEnum.QUERY.value
            )
        except ClientError as e:
            error_message = f"Embedding request failed using {embedding_backend}: {e}"
            self.logger.error(f"{error_message} for project {project.project_id}")
            return {
                "success": False,
                "error": error_message,
                "stage": "embedding"
            }
        except Exception as e:
            error_message = f"Unexpected embedding error using {embedding_backend}: {e}"
            self.logger.error(f"{error_message} for project {project.project_id}")
            return {
                "success": False,
                "error": error_message,
                "stage": "embedding"
            }

        if not query_vector:
            error_message = f"No vector generated for query using {embedding_backend}."
            self.logger.error(f"{error_message} Project {project.project_id}")
            return {
                "success": False,
                "error": error_message,
                "stage": "embedding"
            }
        
        # step3: search by vector
        search_results = await self.vectordb_client.search_by_vector(
            collection_name=collection_name,
            vector=query_vector,
            limit=limit
        )

        if search_results is None:
            error_message = getattr(
                self.vectordb_client,
                "last_error",
                "Unknown search error."
            )
            return {
                "success": False,
                "error": self.vectordb_client.last_error,
                "stage": "vectordb_search"
            }

        return {
            "success": True,
            "error": None,
            "stage": None,
            
            #"results": json.loads(
             #   json.dumps(search_results, default=lambda x: x.__dict__)
            #) here we did json.dumps and json.loads to convert list of pydantic model to list of dict,
            #  which is easier for FastAPI to return as JSON response. 
            # We can also directly return list of pydantic model,
            #  but we need to set response_model in route handler and FastAPI will do the conversion for us.

            "results": [doc.model_dump() for doc in search_results]
            # عملنا برضه model_dump() عشان نحول ل dict من pydantic model
            # now return text and score only as dict
        }
    
    async def answer_rag_question(self, project: Project, text: str, limit: int = 5):

        #step1: search relevant documents in vector database
        # مععملناش try/except هنا عشان search_vector_db_collection method already has error handling and returns error info in dict format,
        retrieved_documents = await self.search_vector_db_collection(
            project=project,
            text=text,
            limit=limit     
        )
        
        if not retrieved_documents.get("success"):
            return retrieved_documents # if search failed, return the error info
        
        documents_list = retrieved_documents.get("results", [])

        # step2 : llm prompt
        system_prompt = self.template_parser.get(
            group="rag",
            key="system_prompt"
        )

        documents_prompts = [
                self.template_parser.get(
                    group="rag",
                    key="document_prompt",
                    vars={
                        "doc_num": idx + 1  ,
                        "chunk_text": self.generation_client.process_text(doc.get("text", "")) # splited chunks not the full text of document (chunk level not document level)
                    }
                )

            for idx, doc in enumerate(documents_list)
            
        ]

        footer_prompt = self.template_parser.get(
            group="rag",
            key="footer_prompt"
        )

        chat_history = self.generation_client.construct_prompt(
            prompt = system_prompt,
            role = self.generation_client.enums.SYSTEM.value
        )

        documents_joined = "\n\n".join(documents_prompts)

        full_prompt = f"{documents_joined}\n\n{footer_prompt}\nUser Question: {text}"

        # step3: Generate Answer
        answer = self.generation_client.generate_text(
            prompt = full_prompt,
            chat_history = [chat_history]
        )

        return answer, full_prompt, chat_history
