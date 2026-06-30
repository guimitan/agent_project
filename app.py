"""
🚀 自主任务规划 Agent 系统 — 启动入口

运行方式:
    streamlit run app.py

或者:
    python -m streamlit run app.py
"""

import sys
import streamlit as st
from datetime import datetime
from dotenv import load_dotenv

# 加载环境变量（必须在其他导入之前）
load_dotenv()

# 确保项目根目录在 Python 路径中
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))

from config.settings import settings
from state.agent_state import create_initial_state, AgentState
from tools.registry import tool_registry
from tools.web_search import web_search
from tools.calculator import calculator
from tools.code_executor import code_executor
from graph.workflow import get_workflow
from storage.database import get_database
from ui.components import (
    render_header,
    render_input_area,
    render_guide,
    render_task_plan,
    render_progress,
    render_execution_results,
    render_reflection,
    render_final_report,
    render_error,
    render_history_sidebar,
)
from utils.logger import logger
from utils.tracing import setup_tracing


def init_tools() -> None:
    """初始化并注册所有工具。"""
    logger.info("注册工具...")
    tool_registry.register(web_search)
    tool_registry.register(calculator)
    tool_registry.register(code_executor)
    logger.info("已注册 %d 个工具", len(tool_registry.list_tools()))


def run_agent(user_input: str, max_iterations: int) -> AgentState:
    """
    运行 Agent 工作流（同步模式）。

    创建单一 LLM 实例并通过 RunnableConfig 注入所有节点。

    Args:
        user_input: 用户输入
        max_iterations: 最大迭代次数

    Returns:
        最终的 AgentState
    """
    from utils.llm import create_llm

    logger.info("=" * 60)
    logger.info("开始处理任务: %s", user_input[:100])

    llm = create_llm()
    initial_state = create_initial_state(user_input, max_iterations)
    workflow = get_workflow()

    final_state = workflow.invoke(
        initial_state,
        config={"configurable": {"llm": llm}},
    )

    logger.info("任务处理完成")
    logger.info("=" * 60)

    return final_state


async def run_agent_streaming(
    user_input: str,
    max_iterations: int,
    status_placeholder,
    progress_placeholder,
) -> AgentState:
    """
    运行 Agent 工作流（流式模式）。

    使用 LangGraph 的 astream_events 实现节点级别的实时进度推送，
    用户在 Streamlit UI 中可以看到每一步的执行状态。

    Args:
        user_input: 用户输入
        max_iterations: 最大迭代次数
        status_placeholder: Streamlit status 占位符
        progress_placeholder: Streamlit 进度信息占位符

    Returns:
        最终的 AgentState
    """
    from utils.llm import create_llm

    logger.info("=" * 60)
    logger.info("[Streaming] 开始处理任务: %s", user_input[:100])

    llm = create_llm()
    initial_state = create_initial_state(user_input, max_iterations)
    workflow = get_workflow()

    # 节点名称映射（中文）
    NODE_NAMES = {
        "planner": "📋 任务规划中...",
        "executor": "🔧 执行工具调用...",
        "reflection": "🧠 反思评估中...",
        "synthesizer": "📄 生成报告...",
    }

    final_state = {}
    seen_nodes = set()

    async for event in workflow.astream_events(
        initial_state,
        config={"configurable": {"llm": llm}},
        version="v2",
    ):
        kind = event.get("event")
        name = event.get("name", "")

        # 节点开始时更新状态
        if kind == "on_chain_start" and name in NODE_NAMES:
            seen_nodes.add(name)
            display = NODE_NAMES[name]
            step_index = len(seen_nodes)
            status_placeholder.text(f"[{step_index}/4] {display}")
            progress_placeholder.progress(step_index / 4)

        # 节点结束时捕获输出
        if kind == "on_chain_end" and name in NODE_NAMES:
            output = event.get("data", {}).get("output", {})
            if isinstance(output, dict):
                # 合并状态更新
                final_state.update(output)

    # 确保最终状态完整
    if not final_state:
        # fallback: 如果 streaming 未产生完整状态，使用 sync 模式
        final_state = workflow.invoke(
            initial_state,
            config={"configurable": {"llm": llm}},
        )

    status_placeholder.text("✅ 执行完成")
    progress_placeholder.progress(1.0)

    logger.info("[Streaming] 任务处理完成")
    logger.info("=" * 60)

    return final_state


def main() -> None:
    """Streamlit 主入口。"""
    # ── 初始化 ──
    init_tools()
    settings.validate()

    # 自动检测并启用 tracing（LangSmith / LangFuse）
    tracing_info = setup_tracing()
    if tracing_info["enabled"]:
        logger.info("🔍 Tracing: %s", tracing_info["provider"])

    # ── 头部 + 侧边栏 ──
    render_header()
    render_history_sidebar()

    # ── 输入区 ──
    user_input, max_iterations = render_input_area()

    # ── 按钮区 ──
    col1, col2, col3 = st.columns([1, 1, 2])
    with col1:
        run_clicked = st.button(
            "🚀 开始执行",
            type="primary",
            use_container_width=True,
            disabled=not user_input.strip(),
        )
    with col2:
        clear_clicked = st.button(
            "🗑️ 清空结果",
            use_container_width=True,
        )

    if clear_clicked:
        for key in list(st.session_state.keys()):
            if key not in ("user_input",):
                del st.session_state[key]
        st.rerun()

    if not run_clicked:
        # ── 初始状态：使用说明 ──
        st.markdown("---")
        render_guide()
        return

    # ── 执行 Agent 工作流（流式进度） ──
    if "final_state" not in st.session_state:
        status_placeholder = st.empty()
        progress_bar = st.empty()

        try:
            import asyncio

            # 使用 astream_events 实现实时进度
            final_state = asyncio.run(
                run_agent_streaming(
                    user_input,
                    max_iterations,
                    status_placeholder,
                    progress_bar,
                )
            )
            st.session_state["final_state"] = final_state
        except Exception as e:
            logger.error("Agent 执行异常: %s", str(e), exc_info=True)
            st.error(f"❌ 系统异常: {str(e)}")
            return

    # ── 获取结果 ──
    final_state = st.session_state.get("final_state", {})

    if not final_state:
        st.warning("没有产生结果，请重试。")
        return

    # ── 持久化到数据库 ──
    _persist_to_db(user_input, final_state, max_iterations)

    # ── 结果展示 ──
    st.markdown("---")

    # 任务拆解
    render_task_plan(final_state.get("task_plan", []))

    # 执行进度
    render_progress(
        current_step=final_state.get("current_step", 0),
        total_steps=len(final_state.get("task_plan", [])),
        iteration=final_state.get("iteration_count", 0),
        max_iter=final_state.get("max_iterations", max_iterations),
    )

    # 执行详情
    render_execution_results(final_state.get("execution_results", []))

    # 反思评估
    reflection_feedback = final_state.get("reflection_feedback", "")
    should_continue = final_state.get("should_continue", "")
    if reflection_feedback:
        render_reflection(reflection_feedback, should_continue)

    # 最终报告
    render_final_report(final_state.get("final_report", ""))

    # 错误
    render_error(final_state.get("error", ""))


def _persist_to_db(user_input: str, final_state: dict, max_iterations: int) -> None:
    """将任务结果持久化到 SQLite 数据库（非关键路径，失败不阻塞）。"""
    try:
        db = get_database()
        task_plan = final_state.get("task_plan", [])
        task_id = db.create_task(user_input, task_plan)

        for r in final_state.get("execution_results", []):
            db.save_step_result(
                task_id=task_id,
                step_number=r.get("step", 0),
                description=r.get("description", ""),
                tool_name=r.get("tool_used"),
                result=r.get("result", "")[:5000],
                error=r.get("error", ""),
            )

        final_report = final_state.get("final_report", "")
        error = final_state.get("error", "")
        iteration_count = final_state.get("iteration_count", 0)

        status = "completed" if final_report and not error else "failed"
        db.update_task(
            task_id=task_id,
            status=status,
            final_report=final_report,
            iteration_count=iteration_count,
            error=error,
        )

        st.sidebar.success(f"✅ 任务已保存 (ID: {task_id})")

    except Exception as e:
        logger.warning("数据库保存失败（不影响核心功能）: %s", str(e))


if __name__ == "__main__":
    main()
