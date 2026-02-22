from sqlalchemy import Column, Integer, String, Text, ForeignKey, DateTime
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.db.session import Base
from app.core.utils import get_now

class RequirementFile(Base):
    __tablename__ = "requirement_files"

    id = Column(Integer, primary_key=True, index=True)
    filename = Column(String, index=True)
    file_path = Column(String)
    parsed_content = Column(Text) # Text content extracted from the file
    project_id = Column(Integer, ForeignKey("projects.id"))
    uploaded_at = Column(DateTime(timezone=True), default=get_now)
    status = Column(String, default="已上传") # "已上传", "已生成"
    
    project = relationship("app.models.project.Project", back_populates="files")
