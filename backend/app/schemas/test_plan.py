from typing import List, Optional
from pydantic import BaseModel
from datetime import datetime

class TestPlanBase(BaseModel):
    title: str
    content: str

class TestPlanCreate(TestPlanBase):
    case_ids: List[int]

class TestPlanGenerate(BaseModel):
    case_ids: List[int]

class TestPlanUpdate(BaseModel):
    title: Optional[str] = None
    content: Optional[str] = None
    case_ids: Optional[List[int]] = None

from app.schemas.test_design import TestCase

class TestPlan(TestPlanBase):
    id: int
    created_at: datetime
    created_by: Optional[int] = None
    creator_name: Optional[str] = None
    case_ids: List[int] = []
    cases: List[TestCase] = []
    
    class Config:
        from_attributes = True
