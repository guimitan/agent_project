"""
任务规划器 Agent
负责理解用户意图，将复杂任务拆解为可执行的子任务序列。
输出结构化的任务执行计划。
"""

from langchain_openai import ChatOpenAI
from langchain_core.messages import SystemMessage, HumanMessage
from langchain_core.runnables import RunnableConfig
from state.agent_state import AgentState
from agents.base import AgentBase
from tools.registry import tool_registry
from utils.logger import logger

# ── 规划器 System Prompt ──
PLANNER_SYSTEM_PROMPT = """你是一位资深的任务规划专家。你的职责是将用户提出的复杂问题拆解为清晰、可执行的子任务序列。

## 你的工作流程
1. 理解用户的最终目标
2. 将目标分解为 3-7 个逻辑递进的子任务
3. 为每个子任务指定合适的执行工具

## 可用工具
{tools_description}

## 输出格式
请严格按照以下 JSON 格式输出子任务列表：
```json
[
  {{
    "id": 1,
    "description": "子任务描述（清晰、可执行）",
    "tool_name": "web_search",  // 工具名称，如果不需要工具则为 null
    "reasoning": "为什么需要这个步骤"
  }},
  ...
]
```

## 拆解原则
- **由浅入深**: 先搜索基础信息，再做深度分析
- **逻辑递进**: 每个步骤依赖前一步的结果
- **工具匹配**: 搜索信息用 web_search，数学计算用 calculator，数据分析用 code_executor
- **粒度适中**: 不要过于琐碎（太多步骤）也不要过于笼统（一步做完所有事）
- **最终整合**: 最后一个子任务通常是不需要工具的"综合分析"，用于汇总所有结果

## 注意事项
- 如果用户的请求本身很简单，可以只列出 2-3 个子任务
- 如果涉及多个独立维度（如"分析A公司和B公司"），可以并行拆解
- 如果不需要某个工具，tool_name 设为 null
"""

PLANNER_USER_TEMPLATE = """用户问题: {user_input}

请为以上问题制定详细的子任务执行计划。"""


class PlannerAgent(AgentBase):
    """任务规划 Agent"""

    def __init__(self, llm: ChatOpenAI):
        super().__init__(llm, name="Planner")

    def plan(self, state: AgentState) -> dict:
        """
        执行任务规划。

        从 AgentState 中读取 user_input，生成子任务列表。

        Args:
            state: 当前 AgentState

        Returns:
            包含 task_plan 的字典，用于更新 AgentState
        """
        user_input = state.get("user_input", "")
        logger.info("[Planner] 开始规划任务: %s", user_input[:100])

        if not user_input.strip():
            logger.warning("[Planner] 用户输入为空")
            return {
                "task_plan": [{
                    "id": 1,
                    "description": "用户输入为空，无需规划",
                    "tool_name": None,
                    "reasoning": "无输入",
                    "status": "failed",
                }],
                "error": "用户输入为空",
            }

        # 构建带工具描述的 system prompt
        tools_desc = tool_registry.get_tools_description()
        if not tools_desc:
            tools_desc = "（暂无可用工具）"

        system_prompt = PLANNER_SYSTEM_PROMPT.format(
            tools_description=tools_desc
        )

        user_message = PLANNER_USER_TEMPLATE.format(user_input=user_input)

        try:
            response = self.call_llm_with_retry(system_prompt, user_message)
            task_plan = self.extract_list(response)

            # 验证并补全每个子任务
            validated_plan = []
            for i, task in enumerate(task_plan):
                validated_task = {
                    "id": task.get("id", i + 1),
                    "description": task.get("description", f"子任务 {i + 1}"),
                    "tool_name": task.get("tool_name", None),
                    "reasoning": task.get("reasoning", ""),
                    "status": "pending",
                    "result": "",
                    "error": "",
                }
                validated_plan.append(validated_task)

            logger.info(
                "[Planner] 规划完成，共 %d 个子任务: %s",
                len(validated_plan),
                [t["description"][:50] for t in validated_plan],
            )

            return {
                "task_plan": validated_plan,
                "current_step": 0,
                "execution_results": [],
                "error": "",
            }

        except Exception as e:
            error_msg = f"任务规划失败: {str(e)}"
            logger.error("[Planner] %s", error_msg, exc_info=True)

            # 返回降级的单步计划
            fallback_plan = [{
                "id": 1,
                "description": user_input,
                "tool_name": None,
                "reasoning": "规划失败，直接处理原始问题",
                "status": "pending",
                "result": "",
                "error": "",
            }]

            return {
                "task_plan": fallback_plan,
                "current_step": 0,
                "error": error_msg,
            }


def planner_node(state: AgentState, config: RunnableConfig | None = None) -> dict:
    """
    LangGraph 节点函数：任务规划。

    通过 RunnableConfig 注入 LLM 实例，避免每个节点重复创建。

    Args:
        state: LangGraph 传入的当前状态
        config: LangGraph 运行时配置，包含可配置字段

    Returns:
        状态更新字典
    """
    # 从 config 获取 LLM（依赖注入），fallback 为独立创建
    llm = None
    if config and config.get("configurable", {}).get("llm"):
        llm = config["configurable"]["llm"]
    else:
        from utils.llm import create_llm
        llm = create_llm()

    planner = PlannerAgent(llm)
    return planner.plan(state)
