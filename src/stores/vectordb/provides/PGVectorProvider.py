import json
import logging
from typing import Any, Dict, List, Optional

from sqlalchemy.sql import text as sql_text

from models.db_schemes import RetrievedDocument

from ..VectorDBEnums import (
    DistanceMethodEnums,
    PgVectorDistanceMetricEnums,
    PgVectorIndexTypeEnums,
    PgVectorTableSchemaEnums,
)
from ..VectorDBInterface import VectorDBInterface


class PGVectorProvider(VectorDBInterface):

    def __init__(self, db_client, distance_method: Optional[str] = None, default_vector_size: int = 786, index_threshold: int=100):

        self.db_client = db_client
        self.default_vector_size = default_vector_size
        self.index_threshold = index_threshold

        if distance_method == DistanceMethodEnums.COSINE.value:
            self.distance_method = PgVectorDistanceMetricEnums.COSINE.value
        elif distance_method == DistanceMethodEnums.DOT.value:
            self.distance_method = PgVectorDistanceMetricEnums.DOT.value
        else:
            self.distance_method = PgVectorDistanceMetricEnums.COSINE.value

        self.pgvector_table_prefix = PgVectorTableSchemaEnums._PREFIX.value
        
        self.logger = logging.getLogger("uvicorn")
        self.last_error = None

        self.default_index_name = lambda collection_name: f"{collection_name}_vector_idx" # to create an index name for the collection

    async def connect(self):
        async with self.db_client() as session:
            async with session.begin():
                await session.execute(sql_text("CREATE EXTENSION IF NOT EXISTS vector"))

    async def disconnect(self):
        pass

    async def is_collection_existed(self, collection_name: str) -> bool:
        async with self.db_client() as session:
            stmt = sql_text("""
                SELECT EXISTS (
                    SELECT 1
                    FROM pg_tables
                    WHERE schemaname = 'public'
                    AND tablename = :collection_name
                )
            """)
            result = await session.execute(stmt, {"collection_name": collection_name})
        return bool(result.scalar())

    async def list_all_collections(self) -> List[str]:
        async with self.db_client() as session:
            stmt = sql_text("""
                SELECT tablename
                FROM pg_tables
                WHERE schemaname = 'public'
                AND tablename LIKE :prefix
            """)
            result = await session.execute(
                stmt, {"prefix": f"{self.pgvector_table_prefix}%"}
            )
        return result.scalars().all()

    async def get_collection_info(self, collection_name: str) -> Optional[Dict]:
        async with self.db_client() as session:
            table_stmt = sql_text("""
                SELECT schemaname, tablename, tableowner, tablespace, hasindexes 
                FROM pg_tables
                WHERE schemaname = 'public'
                AND tablename = :collection_name
            """)

            # 1. Query table metadata first
            table_result = await session.execute(
                table_stmt, {"collection_name": collection_name}
            )
            table_info = table_result.mappings().first()

            # 2. If table does not exist, return None safely without crashing
            if not table_info:
                return None

            # 3. Query record count safely using formatted table name
            count_stmt = sql_text(f"""
                SELECT COUNT(*)
                FROM "{collection_name}"
            """)
            record_result = await session.execute(count_stmt)
            record_count = record_result.scalar_one()

            return {
                "collection_name": collection_name,
                "table_info": dict(table_info),
                "record_count": record_count,
            }

    async def get_collection_vector_size(self, collection_name: str) -> Optional[int]:
        if not await self.is_collection_existed(collection_name):
            return None

        async with self.db_client() as session:
            stmt = sql_text("""
                SELECT atttypmod 
                FROM pg_attribute 
                WHERE attrelid = :collection_name::regclass 
                AND attname = 'vector'
            """)
            try:
                result = await session.execute(stmt, {"collection_name": collection_name})
                size = result.scalar()
                if size and size > 0:
                    return size
            except Exception:
                pass
        return self.default_vector_size

    async def delete_collection(self, collection_name: str) -> bool:
        async with self.db_client() as session:
            async with session.begin():
                self.logger.info(f'Deleting collection "{collection_name}"')
                delete_stmt = sql_text(f'DROP TABLE IF EXISTS "{collection_name}"')
                await session.execute(delete_stmt)
        return True

    async def create_collection(
        self, collection_name: str, embedding_size: int, do_reset: bool = False
    ) -> bool:
        if do_reset:
            await self.delete_collection(collection_name=collection_name)

        self.logger.info(f'Creating collection "{collection_name}"')
        async with self.db_client() as session:
            async with session.begin():
                if embedding_size <= 0:
                    raise ValueError("embedding_size must be greater than zero")

                create_stmt = sql_text(f"""
                    CREATE TABLE IF NOT EXISTS "{collection_name}" (
                        {PgVectorTableSchemaEnums.ID.value} bigserial PRIMARY KEY,
                        {PgVectorTableSchemaEnums.TEXT.value} TEXT,
                        {PgVectorTableSchemaEnums.VECTOR.value} VECTOR({embedding_size}),
                        {PgVectorTableSchemaEnums.METADATA.value} JSONB DEFAULT '{{}}'::jsonb,
                        {PgVectorTableSchemaEnums.CHUNK_ID.value} INTEGER,
                        FOREIGN KEY ({PgVectorTableSchemaEnums.CHUNK_ID.value}) REFERENCES chunks({PgVectorTableSchemaEnums.CHUNK_ID.value})
                    );
                """)
                await session.execute(create_stmt)
        return True

    async def is_index_existed(self, collection_name: str) -> bool:    
        index_name = self.default_index_name(collection_name)
        async with self.db_client() as session:
            async with session.begin():
                check_index_stmt = sql_text(f"""
                    SELECT EXISTS (
                        SELECT 1
                        FROM pg_indexes
                        WHERE tablename = :collection_name
                        AND indexname = :index_name
                    );
                """)
                result = await session.execute(
                    check_index_stmt, 
                    {
                        "collection_name": collection_name, 
                        "index_name": index_name
                    }
                )
                return bool(result.scalar_one_or_none())

    async def create_vector_index(self, collection_name: str, index_type: str = PgVectorIndexTypeEnums.HNSW.value):
        is_index_existed = await self.is_index_existed(collection_name)
        if is_index_existed:
            self.logger.info(f"Vector index for collection: {collection_name} already exists. Skipping.")
            return False

        async with self.db_client() as session:
            async with session.begin():
                count_stmt = sql_text(f"""
                    SELECT COUNT(*)
                    FROM "{collection_name}"
                """)
                records_count = await session.execute(count_stmt)
                records_count = records_count.scalar_one()

                if records_count < self.index_threshold:
                    self.logger.info(f"Vector index for collection: {collection_name} has less than {self.index_threshold} records. Skipping.")
                    return False

                self.logger.info(f"START: Creating vector index for collection: {collection_name}")
                create_index_stmt = sql_text(f"""
                    CREATE INDEX "{self.default_index_name(collection_name)}" 
                    ON "{collection_name}" 
                    USING {index_type}
                    (
                        {PgVectorTableSchemaEnums.VECTOR.value}
                        {self.distance_method}
                    );
                """)
                await session.execute(create_index_stmt)
                self.logger.info(f"END: Creating vector index for collection: {collection_name}")
                return True


    async def insert_one(
        self,
        collection_name: str,
        text: str,
        vector: List[float],
        metadata: Optional[Dict] = None,
        record_id: Optional[str] = None,
    ) -> bool:
        self.last_error = None
        is_collection_existed = await self.is_collection_existed(collection_name)
        if not is_collection_existed:
            self.last_error = f"Collection {collection_name} does not exist"
            self.logger.warning(self.last_error)
            return False

        if not record_id:
            self.last_error = "Record ID is required, cannot create chunk"
            self.logger.warning(self.last_error)
            return False

        async with self.db_client() as session:
            async with session.begin():
                insert_stmt = sql_text(f"""
                    INSERT INTO "{collection_name}"
                    (
                        {PgVectorTableSchemaEnums.TEXT.value},
                        {PgVectorTableSchemaEnums.VECTOR.value},
                        {PgVectorTableSchemaEnums.METADATA.value},
                        {PgVectorTableSchemaEnums.CHUNK_ID.value}
                    ) VALUES (
                        :text,
                        :vector,
                        :metadata,
                        :chunk_id
                    )
                """)

                metadata_json = json.dumps(metadata or {}, ensure_ascii=False)
                vector_str = "[" + ",".join(map(str, vector)) + "]"
                await session.execute(
                    insert_stmt,
                    {
                        "text": text,
                        "vector": vector_str,
                        "metadata": metadata_json,
                        "chunk_id": record_id,
                    },
                )

        await self.create_vector_index(collection_name)
        return True

    async def reset_vector_index(self, collection_name: str, index_type: str = PgVectorIndexTypeEnums.HNSW.value) -> bool:    
        try:
            index_name = self.default_index_name(collection_name)
            async with self.db_client() as session:
                async with session.begin():
                    drop_index_stmt = sql_text(f"DROP INDEX IF EXISTS {index_name}")
                    await session.execute(drop_index_stmt)
            self.logger.info(f"Successfully dropped vector index for collection: {collection_name}")
            return await self.create_vector_index(collection_name, index_type)
            
        except Exception as e:
            self.last_error = str(e)
            self.logger.error(self.last_error)
            return False

    async def insert_many(
        self,
        collection_name: str,
        texts: List[str],
        vectors: List[List[float]],
        metadatas: Optional[List[Dict]] = None,
        record_ids: Optional[List[str]] = None,
        batch_size: int = 50,
    ) -> bool:
        self.last_error = None

        # Validate collection
        if not await self.is_collection_existed(collection_name):
            self.last_error = f'Collection "{collection_name}" does not exist'
            self.logger.warning(self.last_error)
            return False

        # Validate inputs
        if record_ids is None:
            self.last_error = "record_ids is required"
            self.logger.error(self.last_error)
            return False

        if len(texts) != len(vectors) or len(texts) != len(record_ids):
            self.last_error = "texts, vectors and record_ids must have the same length"
            self.logger.error(self.last_error)
            return False

        if metadatas is None:
            metadatas = [{} for _ in texts]

        if len(metadatas) != len(texts):
            self.last_error = "metadatas must have the same length as texts"
            self.logger.error(self.last_error)
            return False

        insert_stmt = sql_text(f"""
            INSERT INTO "{collection_name}"
            (
                {PgVectorTableSchemaEnums.TEXT.value},
                {PgVectorTableSchemaEnums.VECTOR.value},
                {PgVectorTableSchemaEnums.METADATA.value},
                {PgVectorTableSchemaEnums.CHUNK_ID.value}
            )
            VALUES
            (
                :text,
                :vector,
                :metadata,
                :chunk_id
            )
        """)

        try:
            async with self.db_client() as session:
                async with session.begin():
                    for i in range(0, len(texts), batch_size):
                        params = []
                        for text, vector, metadata, record_id in zip(
                            texts[i : i + batch_size],
                            vectors[i : i + batch_size],
                            metadatas[i : i + batch_size],
                            record_ids[i : i + batch_size],
                        ):
                            params.append(
                                {
                                    "text": text,
                                    "vector": "[" + ",".join(map(str, vector)) + "]",
                                    "metadata": json.dumps(metadata, ensure_ascii=False),
                                    "chunk_id": record_id,
                                }
                            )

                        await session.execute(insert_stmt, params)

            await self.create_vector_index(collection_name)
            return True

        except Exception as e:
            self.last_error = f"Failed to insert vectors: {e}"
            self.logger.exception(self.last_error)
            return False

    async def search_by_vector(self, collection_name: str, vector: list, limit: int):
        self.last_error = None
        is_collection_existed = await self.is_collection_existed(collection_name)
        if not is_collection_existed:
            self.last_error = f"Collection {collection_name} does not exist"
            self.logger.warning(self.last_error)
            return None

        if self.distance_method == PgVectorDistanceMetricEnums.COSINE.value:
            score_expr = f"(1 - ({PgVectorTableSchemaEnums.VECTOR.value} <=> :query_vector))"
        elif self.distance_method == PgVectorDistanceMetricEnums.DOT.value:
            score_expr = f"(- ({PgVectorTableSchemaEnums.VECTOR.value} <#> :query_vector))"
        else:
            score_expr = f"(1 - ({PgVectorTableSchemaEnums.VECTOR.value} <=> :query_vector))"

        async with self.db_client() as session:
            async with session.begin():
                search_stmt = sql_text(f"""
                    SELECT
                        {PgVectorTableSchemaEnums.TEXT.value} as text,
                        {score_expr} as similarity_score
                    FROM "{collection_name}"
                    ORDER BY similarity_score DESC
                    LIMIT :limit;
                """)

                query_vector_str = "[" + ",".join(map(str, vector)) + "]"

                result = await session.execute(
                    search_stmt, {"query_vector": query_vector_str, "limit": limit}
                )

                return [
                    RetrievedDocument(
                        text=record.text,
                        score=record.similarity_score,
                    )
                    for record in result.fetchall()
                ]
