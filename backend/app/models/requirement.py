from sqlalchemy import Column, Integer, String, Text, ForeignKey, JSON, DateTime
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.db.session import Base
from app.core.utils import get_now
import enum

class RequirementStatus(str, enum.Enum):
    DRAFT = "DRAFT"
    ANALYZING = "ANALYZING"
    REVIEW_PENDING = "REVIEW_PENDING"
    CONFIRMED = "CONFIRMED"

class Requirement(Base):
    __tablename__ = "requirements"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String, index=True)
    content = Column(Text)  # 原始需求内容
    status = Column(String, default=RequirementStatus.DRAFT)
    owner_id = Column(Integer, ForeignKey("users.id"), index=True)
    project_id = Column(Integer, ForeignKey("projects.id"), nullable=True, index=True) # Initially nullable for migration compatibility
    created_at = Column(DateTime(timezone=True), default=get_now, index=True)
    updated_at = Column(DateTime(timezone=True), default=get_now, onupdate=get_now)

    items = relationship("RequirementItem", back_populates="requirement", cascade="all, delete-orphan")
    project = relationship("Project", back_populates="requirements")

class RequirementItem(Base):
    __tablename__ = "requirement_items"

    id = Column(Integer, primary_key=True, index=True)
    requirement_id = Column(Integer, ForeignKey("requirements.id"), index=True)
    content = Column(String)  # 拆解后的需求点
    type = Column(String)     # 功能/非功能等
    risks = Column(JSON)      # List[str]
    suggestions = Column(JSON) # List[str]
    is_accepted = Column(Integer, default=0, index=True) # 1=Accepted, 0=Rejected
    source = Column(String, default="MANUAL") # MANUAL, AI

    requirement = relationship("Requirement", back_populates="items")
    points = relationship("app.models.test_design.TestPoint", back_populates="requirement_item", cascade="all, delete-orphan")
