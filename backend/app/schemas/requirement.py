from typing import List, Optional
from pydantic import BaseModel
from datetime import datetime

# Item
class RequirementItemBase(BaseModel):
    content: str
    type: str = "Functional"
    risks: Optional[List[str]] = []
    suggestions: Optional[List[str]] = []
    is_accepted: int = 0
    source: str = "MANUAL"

class RequirementItemCreate(RequirementItemBase):
    pass

class RequirementItem(RequirementItemBase):
    id: int
    requirement_id: int

    class Config:
        from_attributes = True

class RequirementItemPagination(BaseModel):
    items: List[RequirementItem]
    total: int

# Requirement
class RequirementBase(BaseModel):
    title: str
    content: str
    project_id: Optional[int] = None

class RequirementCreate(RequirementBase):
    project_id: int 

class RequirementUpdate(BaseModel):
    title: Optional[str] = None
    content: Optional[str] = None
    status: Optional[str] = None
    project_id: Optional[int] = None

class Requirement(RequirementBase):
    id: int
    status: str
    owner_id: int
    project_id: Optional[int] = None
    project_name: Optional[str] = None
    created_at: datetime

    class Config:
        from_attributes = True

class RequirementDetail(Requirement):
    items: List[RequirementItem] = []

class RequirementPagination(BaseModel):
    items: List[Requirement]
    total: int
