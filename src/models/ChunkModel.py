from src.models.BaseDataModel import BaseDataModel
from src.models.db_schemes.Project import Project
from src.models.db_schemes.data_chunks import DataChunk
from src.models.enums.DataBaseEnum import DataBaseEnum
from bson.objectid import ObjectId 
from pymongo import InsertOne
from typing import List

class ChunkModel(BaseDataModel):
    def __init__(self, db_client):
        super().__init__(db_client=db_client)
        self.collection = self.db_client[DataBaseEnum.COLLECTION_CHUNK_NAME.value]

    @classmethod
    async def create_instance(cls, db_client):
        instance = cls(db_client=db_client)
        await instance.init_collection()
        return instance    

    async def init_collection(self):
        all_collections = await self.db_client.list_collection_names()
        if DataBaseEnum.COLLECTION_CHUNK_NAME.value not in all_collections: 
            self.collection = self.db_client[DataBaseEnum.COLLECTION_CHUNK_NAME.value]
            indexes = DataChunk.get_indexes()
            for index in indexes:
                await self.collection.create_index( # create index for chunk_project_id to improve query performance when retrieving chunks by project_id
                    index["key"],
                    name=index["name"],
                    unique=index["unique"]
                )    

    async def create_chunk(self, chunk: DataChunk):

        result = await self.collection.insert_one(chunk.model_dump(exclude={"id"}))
        chunk.id = result.inserted_id
        return chunk
    
    async def get_chunk(self, chunk_id: str):

        record = await self.collection.find_one({"id": ObjectId(chunk_id)})
        if record is None:
            return None
        record["id"] = record.pop("_id")
        return DataChunk(**record)
    
    async def insert_many_chunks(self, chunks: List[DataChunk], batch_size: int = 100):

        for i in range(0, len(chunks), batch_size):
            batch = chunks[i:i + batch_size]
            operations = [
                InsertOne(chunk.model_dump(exclude={"id"})) for chunk in batch
                ]
            await self.collection.bulk_write(operations)

        return len(chunks)    
    
    async def delete_chunks_by_project_id(self, project_id: ObjectId):
        result = await self.collection.delete_many({"chunk_project_id": project_id})

        return result.deleted_count





