"""
Agent 状态定义模块
定义 LangGraph 图中流转的共享状态数据结构。
所有 Agent 节点通过读写 AgentState 来协作。
"""

from typing import TypedDict, Annotated, Sequence
from langgraph.graph.message import add_messages
from langchain_core.messages import BaseMessage


class SubTask(TypedDict, total=False):
    """单个子任务的数据结构"""

    id: int                        # 子任务编号
    description: str               # 子任务描述
    tool_name: str | None          # 需要调用的工具名称（None 表示不需要工具）
    status: str                    # 状态: pending / running / done / failed
    result: str                    # 执行结果
    error: str                     # 错误信息（如有）


class AgentState(TypedDict, total=False):
    """
    LangGraph 共享状态。

    通过 TypedDict 定义所有图节点可以读写的字段。
    `total=False` 表示所有字段都是可选的，节点按需写入。

    关键字段说明:
    - messages:          LangGraph 内置消息列表，用于对话历史
    - user_input:        用户原始输入
    - task_plan:         任务规划器生成的子任务列表
    - current_step:      当前正在执行的子任务索引
    - execution_results: 所有子任务的执行结果
    - iteration_count:   当前反思-执行循环的迭代次数
    - max_iterations:    最大迭代次数限制
    - reflection_feedback: 反思器的评估反馈
    - should_continue:   反思器决策: "continue" 重新执行 / "finish" 进入整合
    - final_report:      最终整合报告（Markdown 格式）
    - error:             全局错误信息
    """

    # ── 对话消息（LangGraph 标准字段，使用 add_messages reducer） ──
    messages: Annotated[Sequence[BaseMessage], add_messages]

    # ── 用户输入 ──
    user_input: str

    # ── 任务规划 ──
    task_plan: list[dict]

    # ── 执行状态 ──
    current_step: int
    execution_results: list[dict]

    # ── 反思控制 ──
    iteration_count: int
    max_iterations: int
    reflection_feedback: str
    should_continue: str  # "continue" | "finish"

    # ── 最终输出 ──
    final_report: str

    # ── 错误处理 ──
    error: str


def create_initial_state(user_input: str, max_iterations: int = 3) -> AgentState:
    """
    创建初始状态。

    Args:
        user_input: 用户的问题/任务描述
        max_iterations: 最大反思-重试次数

    Returns:
        初始化后的 AgentState
    """
    return AgentState(
        messages=[],
        user_input=user_input,
        task_plan=[],
        current_step=0,
        execution_results=[],
        iteration_count=0,
        max_iterations=max_iterations,
        reflection_feedback="",
        should_continue="",
        final_report="",
        error="",
    )
