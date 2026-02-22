from typing import Any, List
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.api import deps
from app.db.session import get_db
from app.models.user import User
from app.models.test_plan import TestPlan
from app.models.test_design import TestCase
from app.schemas import test_plan as tp_schema
from app.core.llm import llm_client
from app.core.prompts import get_prompt, TEST_PLAN_SYSTEM_DEFAULT, TEST_PLAN_USER_DEFAULT
import io
import pandas as pd

router = APIRouter()

from app.api.v1.endpoints.system import get_llm_config_from_db

@router.post("/generate", response_model=tp_schema.TestPlanBase)
async def generate_test_plan_content(
    gen_in: tp_schema.TestPlanGenerate,
    db: AsyncSession = Depends(get_db)
) -> Any:
    result = await db.execute(select(TestCase).filter(TestCase.id.in_(gen_in.case_ids)))
    cases = result.scalars().all()
    
    if not cases:
        raise HTTPException(status_code=400, detail="No cases found")

    cases_text = "\n".join([f"- [{c.priority}] {c.title}: {c.steps}" for c in cases])
    
    try:
        llm_config = await get_llm_config_from_db(db)
        system_prompt = await get_prompt(db, "TEST_PLAN_SYSTEM", TEST_PLAN_SYSTEM_DEFAULT)
        user_prompt_tpl = await get_prompt(db, "TEST_PLAN_USER", TEST_PLAN_USER_DEFAULT)
        
        prompt = user_prompt_tpl.format(cases=cases_text)
        content = llm_client.call(
            prompt, 
            system_prompt,
            api_key=llm_config["api_key"],
            model=llm_config["model"]
        )
        return {"title": f"Test Plan - {len(cases)} Cases", "content": content}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Generation failed: {str(e)}")

@router.post("/", response_model=tp_schema.TestPlan)
async def create_test_plan(
    plan_in: tp_schema.TestPlanCreate,
    current_user: User = Depends(deps.get_current_user),
    db: AsyncSession = Depends(get_db)
) -> Any:
    """
    创建测试计划
    """
    try:
        # 获取关联的测试用例
        result = await db.execute(select(TestCase).filter(TestCase.id.in_(plan_in.case_ids)))
        cases = result.scalars().all()
        
        # 创建计划对象
        plan = TestPlan(
            title=plan_in.title,
            content=plan_in.content,
            created_by=current_user.id
        )
        plan.cases = cases
        db.add(plan)
        await db.commit()
        
        # 重新查询以包含所有必要的关联数据，避免异步加载错误
        from sqlalchemy.orm import selectinload, joinedload
        result = await db.execute(
            select(TestPlan)
            .options(
                selectinload(TestPlan.cases),
                joinedload(TestPlan.creator)
            )
            .filter(TestPlan.id == plan.id)
        )
        plan = result.scalar_one()
        
        # 设置辅助字段用于返回
        plan.case_ids = [c.id for c in plan.cases]
        plan.creator_name = plan.creator.username if plan.creator else "Unknown"
        return plan
    except Exception as e:
        await db.rollback()
        print(f"Error creating test plan: {e}")
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"创建计划失败: {str(e)}")

@router.get("/{id}", response_model=tp_schema.TestPlan)
async def get_test_plan(
    id: int,
    db: AsyncSession = Depends(get_db)
) -> Any:
    from sqlalchemy.orm import selectinload, joinedload
    result = await db.execute(
        select(TestPlan)
        .options(
            selectinload(TestPlan.cases),
            joinedload(TestPlan.creator)
        )
        .filter(TestPlan.id == id)
    )
    plan = result.scalar_one_or_none()
    if not plan:
        raise HTTPException(status_code=404, detail="Test Plan not found")
    plan.case_ids = [c.id for c in plan.cases]
    plan.creator_name = plan.creator.username if plan.creator else "Unknown"
    return plan

@router.put("/{id}", response_model=tp_schema.TestPlan)
async def update_test_plan(
    id: int,
    plan_in: tp_schema.TestPlanUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(deps.get_current_user)
) -> Any:
    """
    更新测试计划
    """
    try:
        from sqlalchemy.orm import selectinload, joinedload
        result = await db.execute(
            select(TestPlan)
            .options(
                selectinload(TestPlan.cases),
                joinedload(TestPlan.creator)
            )
            .filter(TestPlan.id == id)
        )
        plan = result.scalar_one_or_none()
        if not plan:
            raise HTTPException(status_code=404, detail="Test Plan not found")
        
        # 更新基本字段
        if plan_in.title is not None:
            plan.title = plan_in.title
        if plan_in.content is not None:
            plan.content = plan_in.content
        
        # 更新关联用例
        if plan_in.case_ids is not None:
            case_result = await db.execute(select(TestCase).filter(TestCase.id.in_(plan_in.case_ids)))
            plan.cases = case_result.scalars().all()
        
        await db.commit()
        await db.refresh(plan)
        
        # 重新加载关联以确保数据完整
        result = await db.execute(
            select(TestPlan)
            .options(
                selectinload(TestPlan.cases),
                joinedload(TestPlan.creator)
            )
            .filter(TestPlan.id == plan.id)
        )
        plan = result.scalar_one()
        
        # 设置辅助字段用于返回
        plan.case_ids = [c.id for c in plan.cases]
        plan.creator_name = plan.creator.username if plan.creator else "Unknown"
        return plan
    except Exception as e:
        await db.rollback()
        print(f"Error updating test plan: {e}")
        import traceback
        traceback.print_exc()
        if isinstance(e, HTTPException):
            raise e
        raise HTTPException(status_code=500, detail=f"更新计划失败: {str(e)}")

@router.get("/{id}/export-cases")
async def export_plan_cases(
    id: int,
    db: AsyncSession = Depends(get_db)
):
    from sqlalchemy.orm import selectinload
    result = await db.execute(
        select(TestPlan).options(selectinload(TestPlan.cases)).filter(TestPlan.id == id)
    )
    plan = result.scalar_one_or_none()
    if not plan:
        raise HTTPException(status_code=404, detail="Test Plan not found")
    
    output = io.StringIO()
    output.write(f"# Cases for Test Plan: {plan.title}\n\n")
    for c in plan.cases:
        output.write(f"## [{c.priority}] {c.title}\n")
        output.write(f"**Precondition:** {c.precondition or 'N/A'}\n\n")
        output.write(f"**Steps:**\n{c.steps}\n\n")
        output.write(f"**Expected Result:**\n{c.expected_result}\n\n")
        output.write("---\n\n")
    
    content = output.getvalue()
    output.close()
    
    byte_output = io.BytesIO()
    byte_output.write(content.encode('utf-8'))
    byte_output.seek(0)
    
    headers = {
        'Content-Disposition': f'attachment; filename="cases_plan_{id}.md"'
    }
    return StreamingResponse(byte_output, headers=headers, media_type='text/markdown')

@router.get("/{id}/export-excel")
async def export_plan_cases_excel(
    id: int,
    db: AsyncSession = Depends(get_db)
):
    from sqlalchemy.orm import selectinload
    result = await db.execute(
        select(TestPlan).options(selectinload(TestPlan.cases)).filter(TestPlan.id == id)
    )
    plan = result.scalar_one_or_none()
    if not plan:
        raise HTTPException(status_code=404, detail="Test Plan not found")
    
    data = []
    for c in plan.cases:
        data.append({
            "ID": c.id,
            "优先级": c.priority,
            "用例标题": c.title,
            "前置条件": c.precondition or "",
            "测试步骤": c.steps,
            "预期结果": c.expected_result
        })
    
    df = pd.DataFrame(data)
    
    output = io.BytesIO()
    with pd.ExcelWriter(output, engine='openpyxl') as writer:
        df.to_excel(writer, index=False, sheet_name='测试用例')
    
    output.seek(0)
    
    headers = {
        'Content-Disposition': f'attachment; filename="cases_plan_{id}.xlsx"'
    }
    return StreamingResponse(
        output, 
        headers=headers, 
        media_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
    )

@router.get("/{id}/export")
async def export_test_plan(
    id: int,
    db: AsyncSession = Depends(get_db)
):
    plan = await db.get(TestPlan, id)
    if not plan:
        raise HTTPException(status_code=404, detail="Test Plan not found")
    
    output = io.BytesIO()
    output.write(plan.content.encode('utf-8'))
    output.seek(0)
    
    headers = {
        'Content-Disposition': f'attachment; filename="test_plan_{id}.md"'
    }
    return StreamingResponse(output, headers=headers, media_type='text/markdown')

@router.get("/", response_model=List[tp_schema.TestPlan])
async def list_test_plans(
    db: AsyncSession = Depends(get_db)
):
    from sqlalchemy.orm import selectinload, joinedload
    result = await db.execute(
        select(TestPlan)
        .options(
            selectinload(TestPlan.cases),
            joinedload(TestPlan.creator)
        )
        .order_by(TestPlan.id.desc())
    )
    plans = result.scalars().all()
    for plan in plans:
        plan.case_ids = [c.id for c in plan.cases]
        plan.creator_name = plan.creator.username if plan.creator else "Unknown"
    return plans

@router.delete("/{id}")
async def delete_test_plan(
    id: int,
    db: AsyncSession = Depends(get_db)
):
    plan = await db.get(TestPlan, id)
    if not plan:
        raise HTTPException(status_code=404, detail="Test Plan not found")
    await db.delete(plan)
    await db.commit()
    return {"status": "success"}
