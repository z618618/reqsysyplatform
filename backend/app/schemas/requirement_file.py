from typing import Optional
from pydantic import BaseModel
from datetime import datetime

class RequirementFileBase(BaseModel):
    filename: str
    project_id: int

class RequirementFileCreate(RequirementFileBase):
    pass

class RequirementFile(RequirementFileBase):
    id: int
    file_path: str
    parsed_content: Optional[str] = None
    uploaded_at: datetime
    status: str
    project_name: Optional[str] = None

    class Config:
        from_attributes = True
