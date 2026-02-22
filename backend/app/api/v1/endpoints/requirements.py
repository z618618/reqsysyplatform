from typing import Any, List, Optional
from fastapi import APIRouter, Depends, HTTPException, Response
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, join, delete, func
from sqlalchemy.orm import selectinload, joinedload
from openpyxl import Workbook
import io
import traceback

from app.api import deps
from app.db.session import get_db
from app.models.user import User
from app.models.project import Project
from app.models.requirement import Requirement, RequirementItem, RequirementStatus
from app.schemas import requirement as req_schema
from app.core.llm import llm_client

async def update_requirement_status(db: AsyncSession, requirement_id: int):
    """
    根据需求点状态自动更新需求状态：
    1. 无需求点 -> 未评审 (DRAFT)
    2. 有未采纳的需求点 -> 评审中 (ANALYZING)
    3. 全部采纳 -> 已评审 (CONFIRMED)
    """
    result = await db.execute(
        select(RequirementItem).filter(RequirementItem.requirement_id == requirement_id)
    )
    items = result.scalars().all()
    
    result = await db.execute(select(Requirement).filter(Requirement.id == requirement_id))
    req = result.scalars().first()
    if not req:
        return

    if not items:
        req.status = RequirementStatus.DRAFT
    elif any(item.is_accepted == 0 for item in items):
        req.status = RequirementStatus.ANALYZING
    else:
        req.status = RequirementStatus.CONFIRMED
    
    await db.commit()

router = APIRouter()

@router.post("/", response_model=req_schema.RequirementDetail)
async def create_requirement(
    req_in: req_schema.RequirementCreate,
    current_user: User = Depends(deps.get_current_user),
    db: AsyncSession = Depends(get_db)
) -> Any:
    req = Requirement(
        title=req_in.title,
        content=req_in.content,
        project_id=req_in.project_id,
        owner_id=current_user.id
    )
    db.add(req)
    await db.commit()
    
    # Re-query with eager loading to avoid MissingGreenlet error
    # This is the standard way to handle relationships in async SQLAlchemy
    result = await db.execute(
        select(Requirement)
        .options(selectinload(Requirement.items))
        .filter(Requirement.id == req.id)
    )
    return result.scalars().first()

@router.put("/{id}", response_model=req_schema.RequirementDetail)
async def update_requirement(
    id: int,
    req_in: req_schema.RequirementUpdate,
    current_user: User = Depends(deps.get_current_user),
    db: AsyncSession = Depends(get_db)
) -> Any:
    result = await db.execute(select(Requirement).options(selectinload(Requirement.items)).filter(Requirement.id == id))
    req = result.scalars().first()
    if not req:
        raise HTTPException(status_code=404, detail="Requirement not found")
    
    if req_in.title is not None:
        req.title = req_in.title
    if req_in.content is not None:
        req.content = req_in.content
    if req_in.status is not None:
        req.status = req_in.status
        
    await db.commit()
    
    # Re-query with eager loading to avoid MissingGreenlet error
    result = await db.execute(
        select(Requirement)
        .options(selectinload(Requirement.items))
        .filter(Requirement.id == id)
    )
    return result.scalar_one()

@router.delete("/{id}", status_code=204)
async def delete_requirement(
    id: int,
    current_user: User = Depends(deps.get_current_user),
    db: AsyncSession = Depends(get_db)
):
    result = await db.execute(select(Requirement).filter(Requirement.id == id))
    req = result.scalars().first()
    if not req:
        raise HTTPException(status_code=404, detail="Requirement not found")
        
    await db.delete(req)
    await db.commit()
    return Response(status_code=204)

@router.delete("/", status_code=204)
async def delete_requirements_batch(
    ids: List[int],
    current_user: User = Depends(deps.get_current_user),
    db: AsyncSession = Depends(get_db)
):
    result = await db.execute(select(Requirement).filter(Requirement.id.in_(ids)))
    reqs = result.scalars().all()
    
    for req in reqs:
        await db.delete(req)
        
    await db.commit()
    return Response(status_code=204)

@router.get("/", response_model=req_schema.RequirementPagination)
async def read_requirements(
    project_id: Optional[str] = None,
    skip: int = 0,
    limit: int = 10,
    keyword: str = None,
    current_user: User = Depends(deps.get_current_user),
    db: AsyncSession = Depends(get_db)
) -> Any:
    """
    获取需求列表。支持多个项目ID过滤，ID以逗号分隔。
    """
    # 基础查询 - 仅查询 Requirement
    query = select(Requirement)
    
    # 过滤条件
    filters = []
    if project_id:
        # 解析可能的多个项目ID
        try:
            p_ids = [int(i.strip()) for i in str(project_id).split(",") if i.strip()]
            if p_ids:
                filters.append(Requirement.project_id.in_(p_ids))
        except (ValueError, TypeError):
            # 如果解析失败，回退到原来的逻辑或忽略
            pass
        
    if keyword:
        if keyword.isdigit():
            filters.append(
                (Requirement.id == int(keyword)) |
                (Requirement.title.contains(keyword)) | 
                (Requirement.content.contains(keyword))
            )
        else:
            filters.append(
                (Requirement.title.contains(keyword)) | 
                (Requirement.content.contains(keyword))
            )
            
    for f in filters:
        query = query.filter(f)
    
    # 获取总数
    count_query = select(func.count(Requirement.id))
    for f in filters:
        count_query = count_query.filter(f)
            
    total_res = await db.execute(count_query)
    total = total_res.scalar() or 0
        
    # 分页查询，仅预加载 project (items 在详情页才需要)
    try:
        query = query.options(
            joinedload(Requirement.project)
        )
        query = query.offset(skip).limit(limit).order_by(Requirement.created_at.desc())
        result = await db.execute(query)
        requirements = result.scalars().all()
        
        # 手动设置 project_name 供 Schema 使用
        for req in requirements:
            if req.project:
                req.project_name = req.project.name
            else:
                req.project_name = None
            
        return {"items": requirements, "total": total}
    except Exception as e:
        print(f"Error in read_requirements: {e}")
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/{id}", response_model=req_schema.RequirementDetail)
async def read_requirement(
    id: int,
    current_user: User = Depends(deps.get_current_user),
    db: AsyncSession = Depends(get_db)
) -> Any:
    try:
        query = select(Requirement).filter(Requirement.id == id).options(
            selectinload(Requirement.items),
            joinedload(Requirement.project)
        )
        
        result = await db.execute(query)
        req = result.scalars().first()
        if not req:
            raise HTTPException(status_code=404, detail="Requirement not found")
        
        if req.project:
            req.project_name = req.project.name
        else:
            req.project_name = None
            
        return req
    except HTTPException:
        raise
    except Exception as e:
        print(f"Error in read_requirement: {e}")
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))

from app.api.v1.endpoints.system import get_llm_config_from_db

@router.post("/{id}/analyze", response_model=req_schema.Requirement)
async def analyze_requirement(
    id: int,
    current_user: User = Depends(deps.get_current_user),
    db: AsyncSession = Depends(get_db)
) -> Any:
    result = await db.execute(select(Requirement).filter(Requirement.id == id))
    req = result.scalars().first()
    if not req:
        raise HTTPException(status_code=404, detail="Requirement not found")

    req.status = RequirementStatus.ANALYZING
    await db.commit()

    try:
        # 1. Clear existing items for this requirement
        await db.execute(delete(RequirementItem).where(RequirementItem.requirement_id == id))
        
        # 2. Fetch dynamic config
        llm_config = await get_llm_config_from_db(db)
        
        # 3. Fetch dynamic prompts
        from app.core.prompts import get_prompt, REQ_ANALYSIS_USER_DEFAULT, REQ_ANALYSIS_SYSTEM_DEFAULT
        system_prompt = await get_prompt(db, "REQ_ANALYSIS_SYSTEM", REQ_ANALYSIS_SYSTEM_DEFAULT)
        user_prompt_tpl = await get_prompt(db, "REQ_ANALYSIS_USER", REQ_ANALYSIS_USER_DEFAULT)
        
        prompt = user_prompt_tpl.format(content=req.content)
        analysis_result = llm_client.call_json(
            prompt, 
            system_prompt,
            api_key=llm_config["api_key"],
            model=llm_config["model"],
            base_url=llm_config["base_url"]
        )
        
        for item_data in analysis_result:
            item = RequirementItem(
                requirement_id=req.id,
                content=item_data.get("content", ""),
                type=item_data.get("type", "Functional"),
                risks=item_data.get("risks", []),
                suggestions=item_data.get("suggestions", []),
                is_accepted=0,  # AI分析生成的需求点默认设为未采纳
                source="AI"
            )
            db.add(item)
        
        await db.commit() # Commit items first
        await update_requirement_status(db, id) # Then update status based on items
        
        # Return updated requirement with items and project name
        query = select(Requirement, Project.name.label("project_name")).join(
            Project, Requirement.project_id == Project.id, isouter=True
        ).options(selectinload(Requirement.items)).filter(Requirement.id == id)
        
        result = await db.execute(query)
        row = result.first()
        req, project_name = row
        req.project_name = project_name
        return req
        
    except Exception as e:
        req.status = RequirementStatus.DRAFT 
        await db.commit()
        raise HTTPException(status_code=500, detail=f"Analysis failed: {str(e)}")

@router.post("/{id}/items", response_model=req_schema.RequirementItem)
async def create_requirement_item(
    id: int,
    item_in: req_schema.RequirementItemCreate,
    current_user: User = Depends(deps.get_current_user),
    db: AsyncSession = Depends(get_db)
) -> Any:
    """
    为指定需求创建一个新的需求点。
    """
    item = RequirementItem(
        requirement_id=id,
        content=item_in.content,
        type=item_in.type,
        risks=item_in.risks,
        suggestions=item_in.suggestions,
        is_accepted=item_in.is_accepted
    )
    db.add(item)
    await db.commit()
    await update_requirement_status(db, id)
    await db.refresh(item)
    return item

@router.put("/items/batch-accept")
async def batch_accept_requirement_items(
    ids: List[int],
    current_user: User = Depends(deps.get_current_user),
    db: AsyncSession = Depends(get_db)
) -> Any:
    """
    批量采纳需求点。
    """
    from sqlalchemy import update
    # 获取受影响的需求ID
    result = await db.execute(
        select(RequirementItem.requirement_id)
        .where(RequirementItem.id.in_(ids))
        .distinct()
    )
    req_ids = result.scalars().all()

    await db.execute(
        update(RequirementItem)
        .where(RequirementItem.id.in_(ids))
        .values(is_accepted=1)
    )
    await db.commit()

    # 更新相关需求的状态
    for req_id in req_ids:
        await update_requirement_status(db, req_id)

    return {"success": True}

@router.get("/{id}/items", response_model=req_schema.RequirementItemPagination)
async def read_requirement_items(
    id: int,
    skip: int = 0,
    limit: int = 10,
    keyword: str = None,
    is_accepted: Optional[int] = None,  # 添加采纳状态过滤
    current_user: User = Depends(deps.get_current_user),
    db: AsyncSession = Depends(get_db)
) -> Any:
    """
    分页查询指定需求的需求点列表，支持关键词搜索和采纳状态过滤。
    """
    query = select(RequirementItem).filter(RequirementItem.requirement_id == id)
    if keyword:
        query = query.filter(RequirementItem.content.contains(keyword))
    
    if is_accepted is not None:
        query = query.filter(RequirementItem.is_accepted == is_accepted)
    
    # Get total count for pagination
    count_query = select(func.count()).select_from(query.subquery())
    total_res = await db.execute(count_query)
    total = total_res.scalar_one()

    # Get paginated data
    query = query.offset(skip).limit(limit).order_by(RequirementItem.id.asc())
    result = await db.execute(query)
    items = result.scalars().all()
    
    return {"items": items, "total": total}

@router.put("/items/{item_id}", response_model=req_schema.RequirementItem)
async def update_requirement_item(
    item_id: int,
    item_in: req_schema.RequirementItemBase,
    current_user: User = Depends(deps.get_current_user),
    db: AsyncSession = Depends(get_db)
) -> Any:
    """
    更新指定需求点的内容。
    """
    item = await db.get(RequirementItem, item_id)
    if not item:
        raise HTTPException(status_code=404, detail="Requirement Item not found")
    
    item.content = item_in.content
    item.type = item_in.type
    item.risks = item_in.risks
    item.suggestions = item_in.suggestions
    item.is_accepted = item_in.is_accepted
    
    await db.commit()
    await update_requirement_status(db, item.requirement_id)
    await db.refresh(item)
    return item

@router.delete("/items/{item_id}")
async def delete_requirement_item(
    item_id: int,
    current_user: User = Depends(deps.get_current_user),
    db: AsyncSession = Depends(get_db)
) -> Any:
    """
    删除指定的需求点。
    """
    item = await db.get(RequirementItem, item_id)
    if not item:
        raise HTTPException(status_code=404, detail="Requirement Item not found")
    
    req_id = item.requirement_id
    await db.delete(item)
    await db.commit()
    await update_requirement_status(db, req_id)
    return {"success": True}

@router.get("/{id}/export")
async def export_requirement_items(
    id: int,
    current_user: User = Depends(deps.get_current_user),
    db: AsyncSession = Depends(get_db)
):
    result = await db.execute(select(Requirement).options(selectinload(Requirement.items)).filter(Requirement.id == id))
    req = result.scalars().first()
    if not req:
        raise HTTPException(status_code=404, detail="Requirement not found")
    
    data = []
    for item in req.items:
        data.append({
            "ID": item.id,
            "内容": item.content,
            "类型": item.type,
            "风险": "; ".join(item.risks) if item.risks else "",
            "建议": "; ".join(item.suggestions) if item.suggestions else "",
            "状态": "已采纳" if item.is_accepted else "未采纳"
        })
    
    wb = Workbook()
    ws = wb.active
    ws.title = "Requirement Items"
    
    if data:
        # Write headers
        headers = list(data[0].keys())
        ws.append(headers)
        # Write data
        for row in data:
            ws.append(list(row.values()))
            
    output = io.BytesIO()
    wb.save(output)
    output.seek(0)
    
    headers = {
        'Content-Disposition': f'attachment; filename="requirement_{id}_items.xlsx"'
    }
    return StreamingResponse(output, headers=headers, media_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
