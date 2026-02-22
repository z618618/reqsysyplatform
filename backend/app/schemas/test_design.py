from typing import List, Optional
from pydantic import BaseModel

class TestCaseBase(BaseModel):
    title: str
    priority: str = "P1"
    precondition: Optional[str] = None
    steps: str
    expected_result: str
    source: str = "MANUAL"

class TestCaseCreate(TestCaseBase):
    pass

class TestCaseUpdate(BaseModel):
    title: Optional[str] = None
    priority: Optional[str] = None
    precondition: Optional[str] = None
    steps: Optional[str] = None
    expected_result: Optional[str] = None

class TestCase(TestCaseBase):
    id: int
    test_point_id: int
    class Config:
        from_attributes = True

class TestCaseWithDetails(TestCase):
    point_description: Optional[str] = None
    item_content: Optional[str] = None
    requirement_title: Optional[str] = None

class TestPointBase(BaseModel):
    description: str
    dimension: str = "功能测试"
    source: str = "MANUAL"

class TestPointCreate(TestPointBase):
    pass

class TestPoint(TestPointBase):
    id: int
    requirement_item_id: int
    cases: List[TestCase] = []
    class Config:
        from_attributes = True

class TestCaseExport(BaseModel):
    case_ids: Optional[List[int]] = None
    keyword: Optional[str] = None
    priority: Optional[str] = None
    requirement_id: Optional[int] = None
