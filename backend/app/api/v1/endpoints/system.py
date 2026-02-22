from typing import Any, List
from fastapi import APIRouter, Depends, HTTPException, Body
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from app.models.requirement import RequirementItem
from app.models.test_design import TestCase
from app.models.test_plan import TestPlan
from app.models.project import Project

from app.api import deps
from app.db.session import get_db
from app.models.system import SystemConfig
from app.schemas import system as sys_schema
from app.core.llm import llm_client
from app.core import prompts as system_prompts

router = APIRouter()

@router.get("/stats")
async def get_dashboard_stats(
    db: AsyncSession = Depends(get_db),
    current_user: Any = Depends(deps.get_current_user)
):
    """
    获取首页仪表盘统计数据。
    """
    try:
        # 0. 统计需求文档总数 (Requirement)
        from app.models.requirement import Requirement
        total_docs_res = await db.execute(select(func.count(Requirement.id)))
        total_docs = total_docs_res.scalar() or 0

        # 1. 统计需求点 (RequirementItem)
        # 总数
        total_req_items_res = await db.execute(select(func.count(RequirementItem.id)))
        total_req_items = total_req_items_res.scalar() or 0
        
        # 已采纳 (is_accepted = 1)
        accepted_req_items_res = await db.execute(select(func.count(RequirementItem.id)).filter(RequirementItem.is_accepted == 1))
        accepted_req_items = accepted_req_items_res.scalar() or 0
        
        # 未采纳 (is_accepted = 0)
        rejected_req_items_res = await db.execute(select(func.count(RequirementItem.id)).filter(RequirementItem.is_accepted == 0))
        rejected_req_items = rejected_req_items_res.scalar() or 0

        # 2. 统计测试用例总数
        total_cases_res = await db.execute(select(func.count(TestCase.id)))
        total_cases = total_cases_res.scalar() or 0

        # 3. 统计测试计划总数
        total_plans_res = await db.execute(select(func.count(TestPlan.id)))
        total_plans = total_plans_res.scalar() or 0
        
        # 4. 统计项目总数
        total_projects_res = await db.execute(select(func.count(Project.id)))
        total_projects = total_projects_res.scalar() or 0

        return {
            "requirements": {
                "total": total_req_items,
                "accepted": accepted_req_items,
                "rejected": rejected_req_items,
                "total_docs": total_docs
            },
            "test_cases": {
                "total": total_cases
            },
            "test_plans": {
                "total": total_plans
            },
            "projects": {
                "total": total_projects
            }
        }
    except Exception as e:
        print(f"Error fetching stats: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

# --- Helpers ---
async def get_llm_config_from_db(db: AsyncSession):
    """
    Fetch LLM config from DB. 
    Returns dict with api_key and model.
    """
    api_key_res = await db.execute(select(SystemConfig).filter(SystemConfig.key == "DASHSCOPE_API_KEY"))
    api_key_cfg = api_key_res.scalars().first()
    
    model_res = await db.execute(select(SystemConfig).filter(SystemConfig.key == "LLM_MODEL"))
    model_cfg = model_res.scalars().first()
    
    base_url_res = await db.execute(select(SystemConfig).filter(SystemConfig.key == "LLM_BASE_URL"))
    base_url_cfg = base_url_res.scalars().first()
    
    return {
        "api_key": api_key_cfg.value if api_key_cfg else None,
        "model": model_cfg.value if model_cfg else "qwen-turbo",
        "base_url": base_url_cfg.value if base_url_cfg else None
    }

# --- Config Management ---

@router.get("/config", response_model=List[sys_schema.SystemConfig])
async def get_system_config(
    db: AsyncSession = Depends(get_db)
):
    result = await db.execute(select(SystemConfig))
    return result.scalars().all()

@router.post("/config", response_model=sys_schema.SystemConfig)
async def create_or_update_config(
    config_in: sys_schema.SystemConfigBase,
    db: AsyncSession = Depends(get_db)
):
    result = await db.execute(select(SystemConfig).filter(SystemConfig.key == config_in.key))
    config = result.scalars().first()
    
    if config:
        config.value = config_in.value
        if config_in.description:
            config.description = config_in.description
    else:
        config = SystemConfig(
            key=config_in.key,
            value=config_in.value,
            description=config_in.description
        )
        db.add(config)
        
    await db.commit()
    await db.refresh(config)
    return config

@router.post("/llm/test")
async def test_llm(
    test_in: sys_schema.LLMTestRequest,
):
    """
    Test LLM connection with provided config.
    """
    try:
        response = llm_client.call(
            prompt=test_in.prompt, 
            system_prompt="You are a helpful assistant.",
            api_key=test_in.api_key,
            model=test_in.model,
            base_url=test_in.base_url
        )
        return {"success": True, "response": response}
    except Exception as e:
        return {"success": False, "error": str(e)}

@router.get("/llm/current-config")
async def get_current_llm_config(
    db: AsyncSession = Depends(get_db)
):
    """
    Get the currently active LLM config (merged from DB and defaults).
    Masks the API Key for security.
    """
    config = await get_llm_config_from_db(db)
    
    # Mask API Key
    api_key = config.get("api_key")
    if api_key:
        masked_key = api_key[:6] + "*" * (len(api_key) - 10) + api_key[-4:]
    else:
        masked_key = "Not Configured (Using Env or Default)"
        
    return {
        "api_key": masked_key,
        "model": config.get("model"),
        "base_url": config.get("base_url")
    }

@router.get("/prompts")
async def get_system_prompts(
    db: AsyncSession = Depends(get_db)
):
    """
    获取系统中定义的所有提示词，优先从数据库获取。
    """
    from app.core.prompts import get_prompt
    
    categories = {
        "需求分析": "REQ_ANALYSIS",
        "测试点生成": "TEST_POINT",
        "测试用例生成": "TEST_CASE",
        "测试计划生成": "TEST_PLAN"
    }
    
    result = {}
    for label, prefix in categories.items():
        result[label] = {
            "SYSTEM": await get_prompt(db, f"{prefix}_SYSTEM", getattr(system_prompts, f"{prefix}_SYSTEM_DEFAULT", "")),
            "USER": await get_prompt(db, f"{prefix}_USER", getattr(system_prompts, f"{prefix}_USER_DEFAULT", ""))
        }
                
    return result

@router.post("/prompts")
async def save_system_prompt(
    category: str = Body(..., embed=True),
    prompts: dict = Body(..., embed=True),
    db: AsyncSession = Depends(get_db)
):
    """
    保存系统提示词到数据库。
    """
    mapping = {
        "需求分析": "REQ_ANALYSIS",
        "测试点生成": "TEST_POINT",
        "测试用例生成": "TEST_CASE",
        "测试计划生成": "TEST_PLAN"
    }
    
    prefix = mapping.get(category)
    if not prefix:
        raise HTTPException(status_code=400, detail="Invalid category")
        
    for role, content in prompts.items():
        key = f"PROMPT_{prefix}_{role}"
        result = await db.execute(select(SystemConfig).filter(SystemConfig.key == key))
        config = result.scalars().first()
        
        if config:
            config.value = content
        else:
            config = SystemConfig(
                key=key,
                value=content,
                description=f"{category} {role} 提示词"
            )
            db.add(config)
            
    await db.commit()
    return {"status": "success"}
