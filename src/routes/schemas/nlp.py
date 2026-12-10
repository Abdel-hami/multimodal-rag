from pydantic import BaseModel, Field


class NLPPushRequest(BaseModel):
    do_reset: bool = False


class SearchRequest(BaseModel):
    text: str = Field(min_length=1)
    limit: int = Field(default=5, ge=1, le=100)
