import os
import shutil
import uuid
from typing import Any, List, Optional
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form, status
from fastapi.responses import FileResponse
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, join
from sqlalchemy.orm import selectinload

from app.api import deps
from app.db.session import get_db
from app.models.requirement_file import RequirementFile
from app.models.requirement import Requirement, RequirementStatus
from app.models.project import Project
from app.models.user import User
from app.schemas import requirement_file as file_schema
from app.schemas import requirement as req_schema
from app.core.file_parser import extract_text_from_file

router = APIRouter()

UPLOAD_DIR = "uploads"
if not os.path.exists(UPLOAD_DIR):
    os.makedirs(UPLOAD_DIR)

@router.post("/upload", response_model=file_schema.RequirementFile)
async def upload_file(
    project_id: int = Form(...),
    file: UploadFile = File(...),
    current_user: User = Depends(deps.get_current_user),
    db: AsyncSession = Depends(get_db)
) -> Any:
    # Validate file type
    allowed_extensions = ['.txt', '.docx', '.pdf']
    ext = os.path.splitext(file.filename)[1].lower()
    if ext not in allowed_extensions:
        raise HTTPException(status_code=400, detail="Unsupported file type. Allowed: .txt, .docx, .pdf")

    # Save file
    unique_filename = f"{uuid.uuid4()}{ext}"
    file_path = os.path.join(UPLOAD_DIR, unique_filename)
    
    content = await file.read()
    
    with open(file_path, "wb") as f:
        f.write(content)
        
    # Extract text
    parsed_content = extract_text_from_file(content, file.filename)
    
    # Save to DB
    db_file = RequirementFile(
        filename=file.filename,
        file_path=file_path,
        parsed_content=parsed_content,
        project_id=project_id
    )
    db.add(db_file)
    await db.commit()
    await db.refresh(db_file)
    
    return db_file

@router.get("/", response_model=List[file_schema.RequirementFile])
async def read_files(
    project_id: Optional[int] = None,
    skip: int = 0,
    limit: int = 100,
    keyword: str = None,
    current_user: User = Depends(deps.get_current_user),
    db: AsyncSession = Depends(get_db)
) -> Any:
    """
    获取文件列表。
    
    参数:
    - project_id: 项目ID，如果不传则查询所有项目的文件
    - skip: 跳过条数
    - limit: 返回条数
    - keyword: 文件名搜索关键字
    
    返回:
    - 文件列表，包含关联的项目名称
    """
    # 使用 join 关联 Project 模型以获取项目名称
    query = select(RequirementFile, Project.name.label("project_name")).join(
        Project, RequirementFile.project_id == Project.id, isouter=True
    )
    
    if project_id is not None:
        query = query.filter(RequirementFile.project_id == project_id)
    
    if keyword:
        query = query.filter(RequirementFile.filename.contains(keyword))
        
    query = query.offset(skip).limit(limit).order_by(RequirementFile.uploaded_at.desc())
    
    result = await db.execute(query)
    
    files = []
    for row in result.all():
        file_obj = row[0]
        file_obj.project_name = row[1]
        files.append(file_obj)
        
    return files

@router.get("/{id}/download")
async def download_file(
    id: int,
    current_user: User = Depends(deps.get_current_user),
    db: AsyncSession = Depends(get_db)
) -> Any:
    """
    下载文件。
    
    参数:
    - id: 文件ID
    
    返回:
    - 文件二进制流
    """
    # 获取数据库中的文件记录
    result = await db.execute(select(RequirementFile).filter(RequirementFile.id == id))
    db_file = result.scalar_one_or_none()
    
    if not db_file:
        raise HTTPException(status_code=404, detail="文件记录不存在")
        
    if not os.path.exists(db_file.file_path):
        raise HTTPException(status_code=404, detail="物理文件不存在")
        
    return FileResponse(
        path=db_file.file_path,
        filename=db_file.filename,
        media_type='application/octet-stream'
    )

@router.delete("/{id}", status_code=204)
async def delete_file(
    id: int,
    current_user: User = Depends(deps.get_current_user),
    db: AsyncSession = Depends(get_db)
):
    file = await db.get(RequirementFile, id)
    if not file:
        raise HTTPException(status_code=404, detail="File not found")
        
    # Delete from disk
    if os.path.exists(file.file_path):
        try:
            os.remove(file.file_path)
        except Exception:
            pass # Ignore error if file doesn't exist on disk
            
    await db.delete(file)
    await db.commit()
    return None

@router.post("/{id}/generate-requirement", response_model=req_schema.Requirement)
async def generate_requirement_from_file(
    id: int,
    current_user: User = Depends(deps.get_current_user),
    db: AsyncSession = Depends(get_db)
) -> Any:
    file = await db.get(RequirementFile, id)
    if not file:
        raise HTTPException(status_code=404, detail="File not found")
        
    if not file.parsed_content:
        raise HTTPException(status_code=400, detail="File content is empty or could not be parsed")
        
    # Create a new Requirement from the file content
    req = Requirement(
        title=f"导入需求: {file.filename}",
        content=file.parsed_content,
        project_id=file.project_id,
        owner_id=current_user.id,
        status=RequirementStatus.DRAFT
    )
    db.add(req)
    
    # 更新文件状态为已生成
    file.status = "已生成"
    
    # 在 commit 之前 flush 以获取 req.id
    await db.flush()
    req_id = req.id
    
    await db.commit()
    
    # 重新查询以包含项目名称和关联项，并避免 MissingGreenlet 错误
    query = (
        select(Requirement, Project.name.label("project_name"))
        .join(Project, Requirement.project_id == Project.id, isouter=True)
        .filter(Requirement.id == req_id)
        .options(selectinload(Requirement.items))
    )
    
    result = await db.execute(query)
    row = result.first()
    
    if not row:
        raise HTTPException(status_code=500, detail="Failed to retrieve created requirement")
        
    req_obj = row[0]
    req_obj.project_name = row[1]
    
    return req_obj
