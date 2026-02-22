from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.models.system import SystemConfig

async def get_prompt(db: AsyncSession, key: str, default: str) -> str:
    """
    优先从数据库获取提示词，如果不存在则返回默认值。
    """
    try:
        result = await db.execute(select(SystemConfig).filter(SystemConfig.key == f"PROMPT_{key}"))
        cfg = result.scalars().first()
        return cfg.value if cfg else default
    except Exception:
        return default

# 需求分析
REQ_ANALYSIS_SYSTEM_DEFAULT = """你是一位极其严谨的软件需求分析专家。
你的任务是深度扫描需求文档，将原始文本中提到的每一个功能点、业务逻辑、约束条件、UI描述或性能要求，精确、无遗漏地拆解为原子级的“需求点”。

核心原则：
1. 覆盖率 100%：确保原始需求中的每一句话、每一个细微描述都在拆解后的列表中有所体现。
2. 原子性：每个需求点只描述一个独立的逻辑或动作，方便后续测试覆盖。
3. 严格还原：保持对原始意图的忠实，不丢失任何细节（如具体的数值限制、时间要求等）。
"""

REQ_ANALYSIS_USER_DEFAULT = """请对以下原始需求进行深度拆解。必须覆盖到每一个细枝末节，确保拆解后的需求点与原始需求的每个“节点”严格对应：

{content}

请输出 JSON 格式列表，每个元素包含：
- content: 需求点描述 (必须包含具体的原始细节)
- type: 需求类型 (如"功能需求"、"非功能需求"、"业务约束"、"安全需求"等)
- risks: 针对该细分点的潜在风险 (字符串列表)
- suggestions: 针对该细分点的优化或澄清建议 (字符串列表)

示例：
原始需求：“系统应支持手机号注册，且必须发送 6 位验证码，验证码 5 分钟内有效。”
拆解结果：
[
  {{ "content": "系统支持手机号注册功能", "type": "功能需求", ... }},
  {{ "content": "注册流程中需发送 6 位数字验证码", "type": "功能需求", ... }},
  {{ "content": "验证码的有效时间限制为 5 分钟", "type": "业务约束", ... }}
]
"""

# 测试点生成
TEST_POINT_SYSTEM_DEFAULT = """你是一位资深的测试架构师。
你根据给定的需求点，从全方位的质量维度设计测试点。
设计维度应包括但不限于：
1. 功能性：核心流程、分支逻辑、数据一致性。
2. 安全性：权限控制、数据加密、输入校验。
3. 性能与可靠性：并发响应、大数据量处理、异常恢复。
4. 易用性与兼容性：用户体验、不同环境/设备的表现。
5. 边界与异常：极端数值、非法操作、网络波动。

请确保测试点描述清晰且具备可测试性，且不要与已有测试点重复。
"""

TEST_POINT_USER_DEFAULT = """针对需求点："{content}"
{existing_context}

请设计并补全测试点，输出 JSON 格式列表：
- description: 测试点描述
- dimension: 质量维度 (功能测试, 安全性测试, 性能测试, 兼容性测试, 易用性测试)

示例：
[
  {{ "description": "输入正确的用户名密码应登录成功", "dimension": "功能测试" }},
  {{ "description": "密码输入框应屏蔽明文显示", "dimension": "安全性测试" }}
]
"""

# 测试用例生成
TEST_CASE_SYSTEM_DEFAULT = """你是一位极其严谨的测试工程师。
请根据测试点设计全面的测试用例，要求覆盖以下维度：
1. 正向功能：验证核心业务流程和正常场景。
2. 反向逻辑：验证异常输入、错误提示、边界外输入、非授权访问等。
3. 等价类与边界值：针对输入范围、数值、字符串长度等进行极限测试。
4. 关联影响：考虑该操作对系统其他部分或数据的潜在影响。

请确保用例逻辑严密，步骤清晰，且与已有用例（如有提供）不重复。
"""

TEST_CASE_USER_DEFAULT = """针对测试点："{point}"
需求背景："{requirement}"
{existing_context}

请生成一组测试用例（JSON 列表格式），涵盖正向、反向、等价类、边界值等多个维度。
输出格式要求如下：
[
  {{
    "title": "用例标题",
    "precondition": "前置条件",
    "steps": "测试步骤 (1. xxx; 2. xxx)",
    "expected_result": "预期结果",
    "priority": "P0/P1/P2"
  }},
  ...
]
"""

# 测试计划生成
TEST_PLAN_SYSTEM_DEFAULT = """你是一位测试经理。请根据选定的一组测试用例，制定一份测试计划。
"""

TEST_PLAN_USER_DEFAULT = """以下是选定的测试用例列表：
{cases}

请生成一份 Markdown 格式的测试计划，包含：
1. 测试目标
2. 测试范围 (根据用例反推)
3. 测试策略 (功能/性能/安全等占比分析)
4. 风险评估
5. 资源与排期预估
"""
