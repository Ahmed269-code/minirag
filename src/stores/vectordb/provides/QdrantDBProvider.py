from qdrant_client import QdrantClient, models
from ..VectorDBInterface import VectorDBInterface
from ..VectorDBEnums import VectorDBEnums, DistanceMethodEnums
from models.db_schemes import RetrievedDocument
import logging
from typing import Any, Dict, List, Optional, Tuple, Union
import uuid


class QdrantDB(VectorDBInterface):

    async def __init__(self, db_client: str, distance_method: Optional[str] = None, default_vector_size: int = 786, index_threshold: int=100) -> None:
        self.client = None
        self.db_client = db_client
        self.distance_method = distance_method
        self.default_vector_size = default_vector_size
        self.index_threshold = index_threshold
        self.last_error = None

        if self.distance_method == DistanceMethodEnums.COSINE.value:
            self.distance_method = models.Distance.COSINE

        elif self.distance_method == DistanceMethodEnums.DOT.value:
            self.distance_method = models.Distance.DOT

        self.logger = logging.getLogger("uvicorn")    

    async def connect(self):
        self.client = QdrantClient(path=self.db_client)

    async def disconnect(self):
        self.client = None

    async def is_collection_existed(self, collection_name: str) -> bool:
        return self.client.collection_exists(collection_name=collection_name)    

    async def list_all_collections(self) -> List:    
        return self.client.get_collection()

    async def get_collection_info(self, collection_name: str) -> Optional[Any]:
        if not self.is_collection_existed(collection_name=collection_name):
            return None
        return self.client.get_collection(collection_name=collection_name)

    async def get_collection_vector_size(self, collection_name: str) -> Optional[int]:
        if not self.is_collection_existed(collection_name=collection_name):
            return None

        collection_info = self.get_collection_info(collection_name=collection_name)
        vectors_config = collection_info.config.params.vectors

        if hasattr(vectors_config, "size"):
            return vectors_config.size

        return None

    async def delete_collection(self, collection_name: str):
        if self.is_collection_existed(collection_name=collection_name):
            self.logger.info(f"Deleting collection {collection_name}")
            return self.client.delete_collection(collection_name=collection_name)

    async def create_collection(self, collection_name: str, 
                          embedding_size: int,
                          do_reset: bool = False):
        self.logger.info(f"Creating collection {collection_name}")

        if do_reset:
            _ = self.delete_collection(collection_name=collection_name)

        if not self.is_collection_existed(collection_name):
            _ = self.client.create_collection(
                collection_name=collection_name,
                vectors_config=models.VectorParams(
                    size=embedding_size, distance=self.distance_method
                )
            )    

            return True
        
        return False

    async def insert_one(self, collection_name: str, text: str, vector: float,
                   metadata: Optional[Dict] = None,
                   record_id: str = None):
        self.last_error = None
        if not self.is_collection_existed(collection_name=collection_name):
            self.last_error = f"Collection {collection_name} does not exist."
            self.logger.error(self.last_error)
            return False
        
        if not record_id:
            record_id = str(uuid.uuid4())

        try: 
            _ = self.client.upsert(
                collection_name=collection_name,
                points=[
                    models.PointStruct(
                        id=record_id,
                        vector=vector,
                        payload={
                            "metadata": metadata,
                            "text": text
                        }
                    )
                ]
            )
        except Exception as e:
            self.last_error = f"Error inserting record: {e}"
            self.logger.error(self.last_error)
            return False
        
        return True

    async def insert_many(self, collection_name: str, texts: List[str],
                    vectors: List[float], metadatas: Optional[List[Dict]] = None,
                    record_ids: Optional[List[str]] = None, batch_size: int = 50):
        self.last_error = None
        if metadatas is None:
            metadatas = [None] * len(texts)

        if record_ids is None:
            record_ids = [str(uuid.uuid4()) for _ in range(len(texts))]

        for i in range(0, len(texts), batch_size):
            batch_end = i + batch_size
            batch_texts = texts[i:batch_end]
            batch_vectors = vectors[i:batch_end]
            batch_metadatas = metadatas[i:batch_end]
            batch_record_ids = record_ids[i:batch_end]

            batch_points = [
                models.PointStruct(
                    id=batch_record_ids[x],
                    vector=batch_vectors[x],
                    payload={
                        "metadata": batch_metadatas[x],
                        "text": batch_texts[x]
                    }
                )
                for x in range(len(batch_texts))
            ]

            try:
                _ = self.client.upsert(
                    collection_name=collection_name,
                    points=batch_points
                )
            except Exception as e:
                self.last_error = f"Error inserting batch: {e}"
                self.logger.error(self.last_error)
                return False

        return True  

    async def search_by_vector(self, collection_name: str, vector: list, limit: int):
        self.last_error = None

        try:
            response = self.client.query_points(
                collection_name=collection_name,
                query=vector,
                limit=limit,
                with_payload=True,
                with_vectors=False
            )
        except Exception as e:
            self.last_error = f"Error searching collection: {e}"
            self.logger.error(self.last_error)
            return None

        if not response or not response.points:
            return []
        
        return [
            RetrievedDocument(
                text=point.payload.get("text", "") if point.payload else "",
                score=point.score
            )

            for point in response.points
        ]
    
    
