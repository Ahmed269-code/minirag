from .VectorDBEnums import VectorDBEnums, DistanceMethodEnums
from src.controllers.BaseController import BaseController

class VectorDBProviderFactory:

    def __init__(self, config: dict) -> None:
        self.config = config
        self.base_controller = BaseController()

    def create(self, provider: str):
        if provider == VectorDBEnums.QDRANT.value :
            from .provides.QdrantDBProvider import QdrantDB

            return QdrantDB(db_path=self.config.VECTOR_DB_PATH,
                            distance_method=self.config.VECTOR_DB_DISTANCE_METHOD)
        else:
            raise ValueError(f"Unsupported vector database provider: {provider}")
