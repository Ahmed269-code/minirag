from abc import ABC, abstractmethod
from typing import Any, Dict, List, Optional, Tuple, Union
from src.models.db_schemes.data_chunks import RetrievedDocument


class VectorDBInterface(ABC):

    @abstractmethod
    def connect(self):
        pass

    @abstractmethod
    def disconnect(self):
        pass

    @abstractmethod
    def is_collection_existed(self, collection_name: str) -> bool:
        pass

    @abstractmethod
    def list_all_collections(self) -> List:
        pass

    @abstractmethod
    def get_collection_info(self, collection_name: str) -> Optional[Dict]:
        pass

    @abstractmethod
    def get_collection_vector_size(self, collection_name: str) -> Optional[int]:
        pass

    @abstractmethod
    def delete_collection(self, collection_name: str):
        pass

    @abstractmethod
    def create_collection(self, collection_name: str,
                           embedding_size: int,
                           do_reset: bool = False):
        pass

    @abstractmethod
    def insert_one(self, collection_name: str, text: str, vector: float,
                    metadata: Optional[Dict] = None,
                    record_id: str = None):
        pass

    @abstractmethod
    def insert_many(self, collection_name: str, texts: List[str],
                    vectors: List[float], metadatas: Optional[List[Dict]] = None,
                    record_ids: Optional[List[str]] = None, batch_size: int = 50):
        pass

    @abstractmethod
    def search_by_vector(self, collection_name: str, vector: list, limit: int):
        pass
