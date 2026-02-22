from typing import Any, List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from sqlalchemy.orm import selectinload

from app.api import deps
from app.db.session import get_db
from app.models.project import Project
from app.models.requirement import Requirement
from app.models.user import User
from app.schemas import project as project_schema

router = APIRouter()

@router.post("/", response_model=project_schema.Project)
async def create_project(
    project_in: project_schema.ProjectCreate,
    current_user: User = Depends(deps.get_current_user),
    db: AsyncSession = Depends(get_db)
) -> Any:
    project = Project(
        name=project_in.name,
        description=project_in.description
    )
    db.add(project)
    await db.commit()
    await db.refresh(project)
    return project

@router.get("/", response_model=List[project_schema.Project])
async def read_projects(
    skip: int = 0,
    limit: int = 100,
    keyword: str = None,
    current_user: User = Depends(deps.get_current_user),
    db: AsyncSession = Depends(get_db)
) -> Any:
    """
    获取项目列表。
    
    参数:
    - skip: 跳过条数
    - limit: 返回条数
    - keyword: 项目名称搜索关键字
    
    返回:
    - 项目列表
    """
    query = select(Project)
    if keyword:
        query = query.filter(Project.name.contains(keyword))
    
    query = query.offset(skip).limit(limit).order_by(Project.created_at.desc())
    result = await db.execute(query)
    return result.scalars().all()

@router.get("/{id}", response_model=project_schema.Project)
async def read_project(
    id: int,
    current_user: User = Depends(deps.get_current_user),
    db: AsyncSession = Depends(get_db)
) -> Any:
    project = await db.get(Project, id)
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    return project

@router.put("/{id}", response_model=project_schema.Project)
async def update_project(
    id: int,
    project_in: project_schema.ProjectUpdate,
    current_user: User = Depends(deps.get_current_user),
    db: AsyncSession = Depends(get_db)
) -> Any:
    project = await db.get(Project, id)
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    
    project.name = project_in.name
    if project_in.description is not None:
        project.description = project_in.description
        
    await db.commit()
    await db.refresh(project)
    return project

@router.delete("/{id}", status_code=204)
async def delete_project(
    id: int,
    current_user: User = Depends(deps.get_current_user),
    db: AsyncSession = Depends(get_db)
):
    project = await db.get(Project, id)
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
        
    # Check if project has requirements
    result = await db.execute(select(Requirement).filter(Requirement.project_id == id).limit(1))
    if result.scalars().first():
         raise HTTPException(
            status_code=400,
            detail="Cannot delete project with existing requirements"
        )
        
    await db.delete(project)
    await db.commit()
    return None
