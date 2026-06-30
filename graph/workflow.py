"""
LangGraph 工作流编排模块
定义整个 Agent 系统的有向图结构：节点、边、条件路由。

图结构:
    START → planner → executor → reflection → [条件判断]
                                    ↑              │
                                    │    ┌─────────┘
                                    │    ▼ (continue)
                                    └────┤
                                         │ (finish)
                                         ▼
                                    synthesizer → END
"""

from langgraph.graph import StateGraph, END
from state.agent_state import AgentState
from agents.planner import planner_node
from agents.executor import executor_node
from agents.reflection import reflection_node
from agents.synthesizer import synthesizer_node
from utils.logger import logger


def decide_next(state: AgentState) -> str:
    """
    条件路由函数：根据反思器的决策决定下一步。

    由 reflection 节点执行后调用，读取 should_continue 字段。

    Args:
        state: 当前 AgentState

    Returns:
        "continue" — 回到 executor 重新执行
        "finish"  — 进入 synthesizer 生成最终报告
    """
    decision = state.get("should_continue", "finish")
    iteration = state.get("iteration_count", 0)
    max_iter = state.get("max_iterations", 3)

    # 安全检查：防止无限循环
    if iteration >= max_iter:
        logger.warning("条件路由: 达到最大迭代次数 %d，强制结束", max_iter)
        return "finish"

    # 检查是否有全局错误且无有效结果
    execution_results = state.get("execution_results", [])
    if decision == "continue" and not execution_results:
        logger.warning("条件路由: 无有效执行结果，强制结束")
        return "finish"

    logger.info("条件路由: decision=%s, iteration=%d/%d", decision, iteration, max_iter)
    return decision if decision in ("continue", "finish") else "finish"


def should_continue_execution(state: AgentState) -> str:
    """
    检查是否还有未执行的子任务。

    在 executor 执行一步后调用，判断是否需要继续执行下一步。

    Args:
        state: 当前 AgentState

    Returns:
        "continue" — 还有未执行的子任务
        "reflect"  — 所有子任务已执行完毕
    """
    current_step = state.get("current_step", 0)
    task_plan = state.get("task_plan", [])

    if current_step < len(task_plan):
        logger.info("执行路由: 继续执行步骤 %d/%d", current_step + 1, len(task_plan))
        return "continue"
    else:
        logger.info("执行路由: 所有步骤已执行，进入反思")
        return "reflect"


def build_workflow() -> StateGraph:
    """
    构建 LangGraph 工作流。

    定义节点、边和条件路由，返回编译后的图。

    Returns:
        编译后的 StateGraph（可执行）

    面试要点:
    - 使用 StateGraph 而非简单的顺序调用，因为我们需要条件循环
    - 每个节点是纯函数：接收 state，返回 state 的增量更新
    - 条件边实现了 "反思 → 重新执行" 的自我修正循环
    """
    logger.info("构建 LangGraph 工作流...")

    # 创建状态图
    workflow = StateGraph(AgentState)

    # ── 添加节点 ──
    workflow.add_node("planner", planner_node)
    workflow.add_node("executor", executor_node)
    workflow.add_node("reflection", reflection_node)
    workflow.add_node("synthesizer", synthesizer_node)

    # ── 添加边 ──
    # 设置入口: START → planner
    workflow.set_entry_point("planner")

    # planner → executor（规划完成后开始执行）
    workflow.add_edge("planner", "executor")

    # executor 的条件路由：是否还有子任务要执行？
    workflow.add_conditional_edges(
        "executor",
        should_continue_execution,
        {
            "continue": "executor",   # 继续执行下一个子任务
            "reflect": "reflection",  # 所有子任务完成，进入反思
        },
    )

    # reflection 的条件路由：是否需要重新执行？
    workflow.add_conditional_edges(
        "reflection",
        decide_next,
        {
            "continue": "executor",     # 重新执行（改进之前的问题）
            "finish": "synthesizer",    # 结果满意，生成最终报告
        },
    )

    # synthesizer → END（报告生成后结束）
    workflow.add_edge("synthesizer", END)

    # ── 编译图 ──
    compiled = workflow.compile()
    logger.info("LangGraph 工作流构建完成")

    return compiled


# ── 全局工作流实例（单例） ──
_workflow_instance = None


def get_workflow() -> StateGraph:
    """
    获取编译后的工作流实例（懒加载单例）。

    Returns:
        编译后的 StateGraph
    """
    global _workflow_instance
    if _workflow_instance is None:
        _workflow_instance = build_workflow()
    return _workflow_instance
