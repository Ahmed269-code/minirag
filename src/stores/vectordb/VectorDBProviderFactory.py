from .VectorDBEnums import VectorDBEnums, DistanceMethodEnums
from controllers.BaseController import BaseController
from sqlalchemy.orm import sessionmaker
from .provides import QdrantDB, PGVectorProvider

class VectorDBProviderFactory:

    def __init__(self, config: dict, db_client: sessionmaker) -> None:
        self.config = config
        self.db_client = db_client
        self.base_controller = BaseController()

    def create(self, provider: str):
        if provider == VectorDBEnums.QDRANT.value :
            qdrant_db_client = self.base_controller.get_database_path(db_name=self.config.VECTOR_DB_PATH)
            return QdrantDB(
                db_client=qdrant_db_client,
                distance_method=self.config.VECTOR_DB_DISTANCE_METHOD,
                default_vector_size=self.config.EMBEDDING_MODEL_SIZE,
                index_threshold=self.config.VECTOR_DB_PGVEC_INDEX_THRESHOLD
            )

        if provider == VectorDBEnums.PGVECTOR.value :
            return PGVectorProvider(
                db_client=self.db_client,
                distance_method=self.config.VECTOR_DB_DISTANCE_METHOD,
                default_vector_size=self.config.EMBEDDING_MODEL_SIZE,
                index_threshold=self.config.VECTOR_DB_PGVEC_INDEX_THRESHOLD
            )

        return None
