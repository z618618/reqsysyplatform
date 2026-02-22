from typing import Any, List
from fastapi import APIRouter, Depends, HTTPException, Body
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, delete
from sqlalchemy.orm import selectinload, joinedload
from openpyxl import Workbook
import io
import traceback

from app.api import deps
from app.db.session import get_db
from app.models.user import User
from app.models.requirement import Requirement, RequirementItem
from app.models.test_design import TestPoint, TestCase
from app.schemas import test_design as td_schema
from app.core.llm import llm_client
from app.core.prompts import get_prompt, TEST_POINT_SYSTEM_DEFAULT, TEST_POINT_USER_DEFAULT, TEST_CASE_SYSTEM_DEFAULT, TEST_CASE_USER_DEFAULT

router = APIRouter()

from app.api.v1.endpoints.system import get_llm_config_from_db

# --- Test Points ---

@router.post("/requirement-items/{item_id}/generate-points", response_model=List[td_schema.TestPoint])
async def generate_test_points(
    item_id: int,
    gen_type: str = None,
    db: AsyncSession = Depends(get_db)
) -> Any:
    item = await db.execute(
        select(RequirementItem).options(selectinload(RequirementItem.points)).filter(RequirementItem.id == item_id)
    )
    item = item.scalars().first()
    if not item:
        raise HTTPException(status_code=404, detail="Requirement Item not found")

    # Get existing points for deduplication
    existing_descs = [p.description for p in item.points]
    existing_context = ""
    if existing_descs:
        existing_context = "\n已经存在以下测试点，请不要生成重复内容，重点在于补全缺失的维度：\n- " + "\n- ".join(existing_descs)

    # 2. Fetch dynamic config and prompts
    try:
        llm_config = await get_llm_config_from_db(db)
        system_prompt = await get_prompt(db, "TEST_POINT_SYSTEM", TEST_POINT_SYSTEM_DEFAULT)
        user_prompt_tpl = await get_prompt(db, "TEST_POINT_USER", TEST_POINT_USER_DEFAULT)
        
        prompt = user_prompt_tpl.format(
            content=item.content,
            existing_context=existing_context
        )
        
        if gen_type:
            prompt += f"\n请根据以下补充提示进行生成：{gen_type}"
        else:
            prompt += "\n请从功能、安全、性能、兼容性、易用性等多个维度进行补全。"

        points_data = llm_client.call_json(
            prompt, 
            system_prompt,
            api_key=llm_config["api_key"],
            model=llm_config["model"],
            base_url=llm_config["base_url"]
        )
        new_points = []
        for p in points_data:
            tp = TestPoint(
                requirement_item_id=item_id,
                description=p.get("description"),
                dimension=p.get("dimension", "FUNCTIONAL"),
                source="AI"
            )
            db.add(tp)
            new_points.append(tp)
        await db.commit()
        
        # Re-query with eager loading to avoid MissingGreenlet error
        new_point_ids = [p.id for p in new_points]
        result = await db.execute(
            select(TestPoint)
            .options(selectinload(TestPoint.cases))
            .filter(TestPoint.id.in_(new_point_ids))
        )
        return result.scalars().all()
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Generation failed: {str(e)}")

@router.post("/batch-generate-points")
async def batch_generate_test_points(
    item_ids: List[int],
    gen_type: str = None,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(deps.get_current_user)
) -> Any:
    """
    批量为选中的需求点生成/补全测试点。
    """
    results = []
    for item_id in item_ids:
        try:
            # 直接调用 generate_test_points，它已经处理了去重和补全逻辑
            await generate_test_points(item_id=item_id, gen_type=gen_type, db=db)
            results.append({"item_id": item_id, "status": "success"})
        except Exception as e:
            results.append({"item_id": item_id, "status": "failed", "error": str(e)})
            
    return results

@router.post("/requirement-items/{item_id}/points", response_model=td_schema.TestPoint)
async def create_test_point(
    item_id: int,
    point_in: td_schema.TestPointCreate,
    db: AsyncSession = Depends(get_db)
) -> Any:
    tp = TestPoint(
        requirement_item_id=item_id,
        description=point_in.description,
        dimension=point_in.dimension
    )
    db.add(tp)
    await db.commit()
    
    # Re-query with eager loading to avoid MissingGreenlet error
    result = await db.execute(
        select(TestPoint)
        .options(selectinload(TestPoint.cases))
        .filter(TestPoint.id == tp.id)
    )
    return result.scalars().first()

# --- Test Cases ---

@router.post("/test-points/{point_id}/generate-cases", response_model=List[td_schema.TestCase])
async def generate_test_cases(
    point_id: int,
    gen_type: str = None,
    db: AsyncSession = Depends(get_db)
) -> Any:
    result = await db.execute(
        select(TestPoint).options(
            selectinload(TestPoint.requirement_item),
            selectinload(TestPoint.cases)
        ).filter(TestPoint.id == point_id)
    )
    point = result.scalars().first()
    if not point:
        raise HTTPException(status_code=404, detail="Test Point not found")
    
    # Get existing cases for deduplication
    existing_titles = [c.title for c in point.cases]
    existing_context = ""
    if existing_titles:
        existing_context = "\n已经存在以下用例，请不要生成重复或高度相似的用例：\n- " + "\n- ".join(existing_titles)
    
    # Force load requirement item to prevent Greenlet error
    _ = point.requirement_item
    
    req_content = point.requirement_item.content if point.requirement_item else ""
    
    try:
        llm_config = await get_llm_config_from_db(db)
        system_prompt = await get_prompt(db, "TEST_CASE_SYSTEM", TEST_CASE_SYSTEM_DEFAULT)
        user_prompt_tpl = await get_prompt(db, "TEST_CASE_USER", TEST_CASE_USER_DEFAULT)
        
        prompt = user_prompt_tpl.format(
            point=point.description, 
            requirement=req_content,
            existing_context=existing_context
        )
        
        # Always include multi-dimension instructions as a baseline, 
        # but allow gen_type to augment it.
        prompt += "\n请确保生成的用例集涵盖正向、反向、等价类、边界值等多个测试维度。"
        if gen_type:
            prompt += f"\n此外，请特别注意以下要求：{gen_type}"

        data = llm_client.call_json(
            prompt, 
            system_prompt,
            api_key=llm_config["api_key"],
            model=llm_config["model"],
            base_url=llm_config["base_url"]
        )
        if isinstance(data, dict):
            data = [data]
            
        new_cases = []
        for c in data:
            tc = TestCase(
                test_point_id=point_id,
                title=c.get("title"),
                priority=c.get("priority", "P1"),
                precondition=c.get("precondition", ""),
                steps=str(c.get("steps", "")), # Ensure string
                expected_result=c.get("expected_result", ""),
                source="AI"
            )
            db.add(tc)
            new_cases.append(tc)
            
        await db.commit()
        
        # Re-query to avoid potential Greenlet issues
        new_case_ids = [c.id for c in new_cases]
        result = await db.execute(select(TestCase).filter(TestCase.id.in_(new_case_ids)))
        return result.scalars().all()
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Generation failed: {str(e)}")

@router.post("/test-points/{point_id}/cases", response_model=td_schema.TestCase)
async def create_test_case(
    point_id: int,
    case_in: td_schema.TestCaseCreate,
    db: AsyncSession = Depends(get_db)
) -> Any:
    tc = TestCase(
        test_point_id=point_id,
        title=case_in.title,
        priority=case_in.priority,
        precondition=case_in.precondition,
        steps=case_in.steps,
        expected_result=case_in.expected_result
    )
    db.add(tc)
    await db.commit()
    
    # Re-query to avoid potential Greenlet issues
    result = await db.execute(select(TestCase).filter(TestCase.id == tc.id))
    return result.scalars().first()

@router.put("/test-cases/{case_id}", response_model=td_schema.TestCase)
async def update_test_case(
    case_id: int,
    case_in: td_schema.TestCaseUpdate,
    db: AsyncSession = Depends(get_db)
) -> Any:
    """
    更新测试用例
    """
    tc = await db.get(TestCase, case_id)
    if not tc:
        raise HTTPException(status_code=404, detail="Test Case not found")
    
    update_data = case_in.dict(exclude_unset=True)
    for field, value in update_data.items():
        setattr(tc, field, value)
    
    db.add(tc)
    await db.commit()
    await db.refresh(tc)
    return tc

@router.delete("/test-cases/{case_id}")
async def delete_test_case(
    case_id: int,
    db: AsyncSession = Depends(get_db)
):
    """
    删除测试用例
    """
    tc = await db.get(TestCase, case_id)
    if not tc:
        raise HTTPException(status_code=404, detail="Test Case not found")
    
    await db.delete(tc)
    await db.commit()
    return {"status": "success"}

@router.post("/test-cases/batch-delete")
async def batch_delete_test_cases(
    ids: List[int] = Body(...),
    current_user: User = Depends(deps.get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    批量删除测试用例
    """
    try:
        from sqlalchemy import delete
        await db.execute(delete(TestCase).where(TestCase.id.in_(ids)))
        await db.commit()
        return {"status": "success"}
    except Exception as e:
        await db.rollback()
        raise HTTPException(status_code=500, detail=f"批量删除失败: {str(e)}")

@router.get("/test-cases", response_model=dict)
async def get_test_cases(
    db: AsyncSession = Depends(get_db),
    keyword: str = None,
    priority: str = None,
    requirement_id: str = None, # 修改为 str 以支持 "1,2,3"
    page: int = 1,
    size: int = 10
) -> Any:
    """
    获取测试用例列表，支持分页和多种筛选条件
    """
    query = select(TestCase).options(
        joinedload(TestCase.test_point)
        .joinedload(TestPoint.requirement_item)
        .joinedload(RequirementItem.requirement)
    )
    
    if keyword:
        query = query.filter(TestCase.title.contains(keyword))
    
    if priority:
        # 解析优先级列表
        priorities = [p.strip() for p in priority.split(",") if p.strip()]
        if priorities:
            query = query.filter(TestCase.priority.in_(priorities))
            
    if requirement_id:
        # 解析需求 ID 列表
        req_ids = [int(i.strip()) for i in requirement_id.split(",") if i.strip().isdigit()]
        if req_ids:
            query = query.join(TestCase.test_point).join(TestPoint.requirement_item).filter(RequirementItem.requirement_id.in_(req_ids))
        
    # 计算总数
    count_query = select(func.count()).select_from(query.subquery())
    total_res = await db.execute(count_query)
    total = total_res.scalar()
    
    # 分页
    query = query.order_by(TestCase.id.desc()).offset((page - 1) * size).limit(size)
    result = await db.execute(query)
    cases = result.scalars().all()
    
    case_list = []
    for c in cases:
        case_data = {
            "id": c.id,
            "title": c.title,
            "priority": c.priority,
            "precondition": c.precondition,
            "steps": c.steps,
            "expected_result": c.expected_result,
            "test_point_id": c.test_point_id,
            "source": c.source,
            "point_description": c.test_point.description if c.test_point else None,
            "item_content": c.test_point.requirement_item.content if c.test_point and c.test_point.requirement_item else None,
            "requirement_title": c.test_point.requirement_item.requirement.title if c.test_point and c.test_point.requirement_item and c.test_point.requirement_item.requirement else None,
            "requirement_id": c.test_point.requirement_item.requirement_id if c.test_point and c.test_point.requirement_item else None
        }
        case_list.append(case_data)
        
    return {
        "items": case_list,
        "total": total
    }

@router.get("/cases/{id}")
async def get_test_case(
    id: int,
    db: AsyncSession = Depends(get_db)
) -> Any:
    query = select(TestCase).options(
        joinedload(TestCase.test_point).joinedload(TestPoint.requirement_item)
    ).filter(TestCase.id == id)
    result = await db.execute(query)
    case = result.scalar_one_or_none()
    if not case:
        raise HTTPException(status_code=404, detail="Test Case not found")
    
    # 将 requirement_id 注入到返回对象中
    case_data = {
        "id": case.id,
        "title": case.title,
        "priority": case.priority,
        "precondition": case.precondition,
        "steps": case.steps,
        "expected_result": case.expected_result,
        "test_point_id": case.test_point_id,
        "requirement_id": case.test_point.requirement_item.requirement_id if case.test_point and case.test_point.requirement_item else None
    }
    return case_data

@router.get("/requirements/{req_id}/test-tree")
async def get_test_tree(
    req_id: str, # 修改为 str 以支持 "1,2,3" 格式
    db: AsyncSession = Depends(get_db),
    keyword: str = None,
    page: int = 1,
    size: int = 10
):
    try:
        # 解析需求 ID 列表
        req_ids = [int(i.strip()) for i in req_id.split(",") if i.strip().isdigit()]
        if not req_ids:
            return {"items": [], "total": 0}

        # 构建基础查询
        query = (
            select(RequirementItem)
            .options(
                selectinload(RequirementItem.points)
                .selectinload(TestPoint.cases)
            )
            .filter(RequirementItem.requirement_id.in_(req_ids))
            .filter(RequirementItem.is_accepted == 1)
        )
        
        if keyword:
            query = query.filter(RequirementItem.content.contains(keyword))
            
        # 计算总数
        count_query = select(func.count()).select_from(query.subquery())
        total_res = await db.execute(count_query)
        total = total_res.scalar()
        
        # 分页
        query = query.offset((page - 1) * size).limit(size)
        
        items_res = await db.execute(query)
        items = items_res.scalars().all()
        
        tree = []
        for item in items:
            # 计算该需求点下的总用例数
            total_cases = sum(len(point.cases) for point in item.points)
            
            item_node = {
                "id": item.id,
                "content": item.content,
                "type": item.type,
                "points_count": len(item.points),
                "cases_count": total_cases,
                "points": []
            }
            
            for point in item.points:
                point_node = {
                    "id": point.id,
                    "description": point.description,
                    "dimension": point.dimension,
                    "source": point.source,
                    "cases": []
                }
                
                for case in point.cases:
                    case_node = {
                        "id": case.id,
                        "title": case.title,
                        "priority": case.priority,
                        "precondition": case.precondition,
                        "steps": case.steps,
                        "expected_result": case.expected_result,
                        "source": case.source
                    }
                    point_node["cases"].append(case_node)
                
                item_node["points"].append(point_node)
            
            tree.append(item_node)
            
        return {
            "items": tree,
            "total": total
        }
    except Exception as e:
        print(f"Error in get_test_tree: {e}")
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))

@router.delete("/test-points/{point_id}")
async def delete_test_point(
    point_id: int,
    db: AsyncSession = Depends(get_db)
):
    point = await db.get(TestPoint, point_id)
    if not point:
        raise HTTPException(status_code=404, detail="Test Point not found")
    
    await db.delete(point)
    await db.commit()
    return {"status": "success"}

@router.post("/batch-generate-cases")
async def batch_generate_test_cases(
    point_ids: List[int],
    gen_type: str = None,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(deps.get_current_user)
):
    results = []
    for pid in point_ids:
        try:
            # 使用关键字参数调用，避免参数顺序问题
            await generate_test_cases(point_id=pid, gen_type=gen_type, db=db)
            results.append({"point_id": pid, "status": "success"})
        except Exception as e:
            results.append({"point_id": pid, "status": "failed", "error": str(e)})
    return results

@router.post("/test-cases/export")
async def export_test_cases_v2(
    export_in: td_schema.TestCaseExport,
    db: AsyncSession = Depends(get_db)
):
    """
    导出测试用例，支持按ID列表或筛选条件导出
    """
    if export_in.case_ids:
        # 按指定ID导出
        query = select(TestCase).options(
            selectinload(TestCase.test_point).selectinload(TestPoint.requirement_item).selectinload(RequirementItem.requirement)
        ).filter(TestCase.id.in_(export_in.case_ids))
        result = await db.execute(query)
        cases = result.scalars().all()
        
        data = []
        for c in cases:
            data.append({
                "需求点": c.test_point.requirement_item.content if c.test_point and c.test_point.requirement_item else "",
                "测试点": c.test_point.description if c.test_point else "",
                "维度": (c.test_point.dimension if c.test_point else "") or "功能测试",
                "标题": c.title,
                "优先级": c.priority,
                "前置条件": c.precondition,
                "步骤": c.steps,
                "预期结果": c.expected_result
            })
    else:
        # 按筛选条件导出
        query = select(TestCase).options(
            selectinload(TestCase.test_point).selectinload(TestPoint.requirement_item).selectinload(RequirementItem.requirement)
        )
        
        if export_in.keyword:
            query = query.filter(TestCase.title.contains(export_in.keyword))
        if export_in.priority:
            query = query.filter(TestCase.priority == export_in.priority)
        if export_in.requirement_id:
            query = query.join(TestCase.test_point).join(TestPoint.requirement_item).filter(RequirementItem.requirement_id == export_in.requirement_id)
        
        result = await db.execute(query)
        cases = result.scalars().all()
        
        data = []
        for c in cases:
            data.append({
                "需求点": c.test_point.requirement_item.content if c.test_point and c.test_point.requirement_item else "",
                "测试点": c.test_point.description if c.test_point else "",
                "维度": (c.test_point.dimension if c.test_point else "") or "功能测试",
                "标题": c.title,
                "优先级": c.priority,
                "前置条件": c.precondition,
                "步骤": c.steps,
                "预期结果": c.expected_result
            })

    wb = Workbook()
    ws = wb.active
    ws.title = "测试用例"
    
    if data:
        headers = list(data[0].keys())
        ws.append(headers)
        for row in data:
            ws.append(list(row.values()))
            
    output = io.BytesIO()
    wb.save(output)
    output.seek(0)
    
    filename = "test_cases.xlsx"
    headers = {
        'Content-Disposition': f'attachment; filename="{filename}"'
    }
    return StreamingResponse(output, headers=headers, media_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')

@router.get("/requirements/{req_id}/test-cases/export")
async def export_test_cases(
    req_id: int,
    db: AsyncSession = Depends(get_db)
):
    tree_data = await get_test_tree(req_id, db)
    items = tree_data["items"]
    
    data = []
    for item in items:
        for point in item["points"]:
            for case in point["cases"]:
                data.append({
                    "需求点ID": item["id"],
                    "需求点": item["content"],
                    "测试点ID": point["id"],
                    "测试点": point["description"],
                    "维度": point["dimension"] or "功能测试",
                    "用例ID": case["id"],
                    "标题": case["title"],
                    "优先级": case["priority"],
                    "前置条件": case["precondition"],
                    "步骤": case["steps"],
                    "预期结果": case["expected_result"]
                })
    
    wb = Workbook()
    ws = wb.active
    ws.title = "Test Cases"
    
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
        'Content-Disposition': f'attachment; filename="requirement_{req_id}_cases.xlsx"'
    }
    return StreamingResponse(output, headers=headers, media_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
