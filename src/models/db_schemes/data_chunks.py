from pydantic import BaseModel, Field, validator
from typing import Optional, Union
from bson.objectid import ObjectId

class DataChunk(BaseModel):
    id: Optional[str] = Field(None, alias="_id")
    chunk_text: str = Field(..., min_length=1)
    chunk_metadata: Optional[dict] = None
    chunk_order: int = Field(..., gt=0)
    chunk_project_id: Union[str, ObjectId]
    chunk_asset_id: str

    class Config:
        arbitrary_types_allowed = True 

    @classmethod
    def get_indexes(cls):
        return [
            {
                "key":[("chunk_project_id", 1)],
                "name":"chunk_project_id_index_1",
                "unique": False
            }
        ]        
    
class RetrievedDocument(BaseModel):
    text: str
    score: Optional[float] = None