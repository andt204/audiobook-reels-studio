from typing import Generic, TypeVar, List, Optional
from pydantic import BaseModel, ConfigDict

T = TypeVar("T")

class PaginatedResponse(BaseModel, Generic[T]):
    model_config = ConfigDict(from_attributes=True)
    items: List[T]
    total: int
    page: int
    page_size: int

class ErrorResponse(BaseModel):
    code: str
    message: str
    details: Optional[str] = None
