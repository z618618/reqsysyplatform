from sqlalchemy import Column, Integer, String, Text, ForeignKey, JSON
from sqlalchemy.orm import relationship
from app.db.session import Base

class TestPoint(Base):
    __tablename__ = "test_points"

    id = Column(Integer, primary_key=True, index=True)
    requirement_item_id = Column(Integer, ForeignKey("requirement_items.id"), index=True)
    description = Column(String)
    dimension = Column(String, index=True) # FUNCTIONAL, SECURITY, etc.
    source = Column(String, default="MANUAL") # MANUAL, AI
    
    cases = relationship("TestCase", back_populates="test_point", cascade="all, delete-orphan")
    requirement_item = relationship("app.models.requirement.RequirementItem", back_populates="points")

class TestCase(Base):
    __tablename__ = "test_cases"

    id = Column(Integer, primary_key=True, index=True)
    test_point_id = Column(Integer, ForeignKey("test_points.id"), index=True)
    title = Column(String, index=True)
    priority = Column(String, index=True) # P0, P1, P2
    precondition = Column(Text)
    steps = Column(Text)
    expected_result = Column(Text)
    source = Column(String, default="MANUAL") # MANUAL, AI

    test_point = relationship("TestPoint", back_populates="cases")
