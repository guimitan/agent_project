"""
结果整合器 Agent
负责汇总所有子任务的执行结果，生成结构化的最终报告。
支持 Markdown 格式输出，包含分析、结论和可视化建议。
"""

from langchain_openai import ChatOpenAI
from langchain_core.runnables import RunnableConfig
from state.agent_state import AgentState
from agents.base import AgentBase
from utils.logger import logger

# ── 整合器 System Prompt ──
SYNTHESIZER_SYSTEM_PROMPT = """你是一位专业的技术报告撰写专家。你的职责是将多个子任务的执行结果整合成一份完整、结构化、易读的最终报告。

## 报告结构要求
请按以下结构组织报告（使用 Markdown 格式）：

### 📋 一、问题概述
- 回顾用户的原始问题
- 概述分析方法和执行过程

### 🔍 二、分析过程
- 逐个总结每个子任务的执行结果
- 引用关键数据和发现
- 标注信息来源

### 📊 三、关键发现
- 提炼最重要的 3-5 个发现
- 使用数据支撑每个发现
- 指出值得关注的趋势或异常

### 💡 四、结论与建议
- 基于分析结果给出明确结论
- 提供可操作的下一步建议
- 如果适用，指出分析的局限性

### 📎 五、附录
- 原始数据摘要
- 使用的工具列表
- 执行统计（耗时、步骤数等）

## 写作风格
- 专业但不晦涩，让非专业人士也能理解
- 数据驱动，用数字说话
- 观点明确，不模棱两可
- 结构清晰，善用标题、列表、表格
- 如果数据支持生成图表，建议图表类型（如柱状图、折线图等）
"""

SYNTHESIZER_USER_TEMPLATE = """## 用户原始问题
{user_input}

## 任务执行计划
{task_plan_summary}

## 各步骤执行结果
{execution_results_detail}

## 反思评估反馈
{reflection_feedback}

请基于以上信息，撰写一份完整的分析报告。"""


class SynthesizerAgent(AgentBase):
    """结果整合 Agent"""

    def __init__(self, llm: ChatOpenAI):
        super().__init__(llm, name="Synthesizer")

    def synthesize(self, state: AgentState) -> dict:
        """
        整合所有执行结果，生成最终报告。

        Args:
            state: 当前 AgentState

        Returns:
            包含 final_report 的更新字典
        """
        user_input = state.get("user_input", "")
        task_plan = state.get("task_plan", [])
        execution_results = state.get("execution_results", [])
        reflection_feedback = state.get("reflection_feedback", "")

        logger.info("[Synthesizer] 开始整合报告，共 %d 个执行结果", len(execution_results))

        # ── 构建输入 ──
        task_plan_summary = "\n".join([
            f"{t.get('id', i+1)}. {t.get('description', '')}"
            f"（工具: {t.get('tool_name', '无')}）"
            for i, t in enumerate(task_plan)
        ])

        exec_detail_parts = []
        for i, r in enumerate(execution_results):
            step = r.get("step", i + 1)
            desc = r.get("description", "")
            result = r.get("result", "无结果")
            error = r.get("error", "")
            tool = r.get("tool_used", "无")

            section = f"""
### 步骤 {step}: {desc}
- **使用工具**: {tool}
- **执行状态**: {"❌ 失败" if error else "✅ 成功"}
- **结果**:
{result}
"""
            if error:
                section += f"- **错误信息**: {error}\n"
            exec_detail_parts.append(section)

        exec_detail = "\n".join(exec_detail_parts)

        user_message = SYNTHESIZER_USER_TEMPLATE.format(
            user_input=user_input,
            task_plan_summary=task_plan_summary,
            execution_results_detail=exec_detail,
            reflection_feedback=reflection_feedback or "无特殊反馈",
        )

        try:
            report = self.call_llm_with_retry(SYNTHESIZER_SYSTEM_PROMPT, user_message)

            logger.info("[Synthesizer] 报告生成完成，长度: %d 字符", len(report))

            return {
                "final_report": report,
                "error": "",
            }

        except Exception as e:
            error_msg = f"报告整合失败: {str(e)}"
            logger.error("[Synthesizer] %s", error_msg, exc_info=True)

            # 降级：手动拼接一个简单报告
            fallback_report = self._build_fallback_report(
                user_input, task_plan, execution_results
            )
            return {
                "final_report": fallback_report,
                "error": error_msg,
            }

    @staticmethod
    def _build_fallback_report(
        user_input: str,
        task_plan: list[dict],
        execution_results: list[dict],
    ) -> str:
        """
        当 LLM 调用失败时，手动拼接降级报告。

        Args:
            user_input: 用户原始问题
            task_plan: 任务计划
            execution_results: 执行结果

        Returns:
            Markdown 格式的降级报告
        """
        lines = [
            "# 分析报告（降级生成）",
            "",
            "> ⚠️ LLM 整合失败，以下为原始结果汇总。",
            "",
            "## 用户问题",
            user_input,
            "",
            "## 执行过程",
        ]

        for r in execution_results:
            step = r.get("step", "?")
            desc = r.get("description", "")
            result = r.get("result", "无结果")
            error = r.get("error", "")

            lines.append(f"### 步骤 {step}: {desc}")
            if error:
                lines.append(f"❌ 错误: {error}")
            else:
                lines.append(str(result))
            lines.append("")

        lines.append("---")
        lines.append(f"*报告生成时间: {__import__('datetime').datetime.now()}*")

        return "\n".join(lines)


def synthesizer_node(state: AgentState, config: RunnableConfig | None = None) -> dict:
    """
    LangGraph 节点函数：结果整合。

    通过 RunnableConfig 注入 LLM 实例。

    Args:
        state: LangGraph 传入的当前状态
        config: LangGraph 运行时配置

    Returns:
        状态更新字典
    """
    llm = None
    if config and config.get("configurable", {}).get("llm"):
        llm = config["configurable"]["llm"]
    else:
        from utils.llm import create_llm
        llm = create_llm()

    synthesizer = SynthesizerAgent(llm)
    return synthesizer.synthesize(state)
