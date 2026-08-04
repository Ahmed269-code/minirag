from models.BaseDataModel import BaseDataModel
from models.db_schemes import DataChunk
from sqlalchemy import select, delete, func
from typing import List, Union
import uuid

class ChunkModel(BaseDataModel):
    def __init__(self, db_client):
        super().__init__(db_client=db_client) # db_client is AsyncSession
        self.db_client = db_client

    @classmethod
    async def create_instance(cls, db_client):
        instance = cls(db_client=db_client)
        return instance

    async def create_chunk(self, chunk: DataChunk):
        try:
            self.db_client.add(chunk)
            await self.db_client.commit()
            await self.db_client.refresh(chunk)
            return chunk
        except Exception:
            await self.db_client.rollback()
            raise

    async def get_chunk(self, chunk_id: Union[str, uuid.UUID]):
        chunk_uuid = uuid.UUID(chunk_id) if isinstance(chunk_id, str) else chunk_id
        stmt = select(DataChunk).where(DataChunk.chunk_uuid == chunk_uuid)
        result = await self.db_client.execute(stmt)
        return result.scalar_one_or_none()

    async def insert_many_chunks(self, chunks: List[DataChunk], batch_size: int = 100):
        """
        Inserts chunks in batches using add_all() and a single atomic commit at the end.
        """
        if not chunks:
            return 0

        try:
            for i in range(0, len(chunks), batch_size):
                batch = chunks[i:i + batch_size]
                self.db_client.add_all(batch)
                await self.db_client.flush()  # Flushes SQL batch to DB without closing atomic transaction

            await self.db_client.commit()
            return len(chunks)
        except Exception:
            await self.db_client.rollback()
            raise

    async def delete_chunks_by_project_id(self, project_id: Union[str, uuid.UUID]):
        try:
            project_uuid = uuid.UUID(project_id) if isinstance(project_id, str) else project_id
            stmt = delete(DataChunk).where(DataChunk.chunk_project_id == project_uuid)
            result = await self.db_client.execute(stmt)
            await self.db_client.commit()
            return result.rowcount
        except Exception:
            await self.db_client.rollback()
            raise

    async def get_project_chunks(self, project_id: Union[str, uuid.UUID], page_no: int = 1, page_size: int = 50) -> List[DataChunk]:
        project_uuid = uuid.UUID(project_id) if isinstance(project_id, str) else project_id
        stmt = (
            select(DataChunk)
            .where(DataChunk.chunk_project_id == project_uuid)
            .order_by(DataChunk.chunk_order.asc(), DataChunk.created_at.desc())
            .offset((page_no - 1) * page_size)
            .limit(page_size)
        )
        result = await self.db_client.execute(stmt)
        return list(result.scalars().all())

    async def get_total_chunks_count(self, project_id: Union[str, uuid.UUID]) -> int:
        project_uuid = uuid.UUID(project_id) if isinstance(project_id, str) else project_id
        stmt = (
            select(func.count(DataChunk.chunk_id))
            .where(DataChunk.chunk_project_id == project_uuid)
        )
        result = await self.db_client.execute(stmt)
        return result.scalar() or 0