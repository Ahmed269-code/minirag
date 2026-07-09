from pydantic import BaseModel, Field
from typing import Optional

class PushRequest(BaseModel):
    do_reset: Optional[int] = 0
    model_config = {
        "populate_by_name": True,
    }

class SearchRequest(BaseModel):
    text: str = Field(..., description="The query text to search for.")
    limit: Optional[int] = 5