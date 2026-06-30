"""
反思器 Agent
负责评估执行结果的质量，决定是否需要重新规划或重新执行。
这是系统的"自我修正"核心——让 Agent 具备反思和迭代改进的能力。
"""

from langchain_openai import ChatOpenAI
from langchain_core.runnables import RunnableConfig
from state.agent_state import AgentState
from agents.base import AgentBase
from utils.logger import logger

# ── 反思器 System Prompt ──
REFLECTION_SYSTEM_PROMPT = """你是一位严格的质量审核专家。你的职责是评估任务执行结果，判断是否已经满足用户需求。

## 评估维度
1. **完整性**: 所有子任务是否都已执行？
2. **准确性**: 执行结果是否正确、合理？
3. **充分性**: 信息是否足够回答用户的原始问题？
4. **一致性**: 各步骤结果之间是否存在矛盾？

## 判断标准
- 如果所有步骤执行成功，结果完整且能回答用户问题 → 输出 "finish"
- 如果某些步骤失败、结果不完整、或信息不足以回答问题 → 输出 "continue"，并说明需要改进的地方
- 如果已经重试了多次但结果仍不理想 → 也输出 "finish"（避免无限循环），注明"已尽最大努力"

## 输出格式
请严格按以下 JSON 输出：
```json
{
  "decision": "finish",  // "finish" 或 "continue"
  "feedback": "详细的评估反馈，指出哪些做得好、哪些需要改进",
  "failed_steps": [],    // 需要重新执行的步骤编号列表，如 [2, 3]
  "confidence": 0.9      // 0-1，你对当前结果质量的信心
}
```
"""

REFLECTION_USER_TEMPLATE = """## 用户原始问题
{user_input}

## 任务执行计划
{task_plan_summary}

## 执行结果
{execution_results_summary}

## 当前状态
- 已执行步骤数: {total_steps}
- 当前迭代轮次: {iteration_count}/{max_iterations}

请评估以上执行结果，判断是否需要继续改进。"""


class ReflectionAgent(AgentBase):
    """反思评估 Agent"""

    def __init__(self, llm: ChatOpenAI):
        super().__init__(llm, name="Reflection")

    def reflect(self, state: AgentState) -> dict:
        """
        评估执行结果并做出决策。

        Args:
            state: 当前 AgentState

        Returns:
            包含 should_continue、reflection_feedback 和 iteration_count 的更新字典
        """
        user_input = state.get("user_input", "")
        task_plan = state.get("task_plan", [])
        execution_results = state.get("execution_results", [])
        iteration_count = state.get("iteration_count", 0)
        max_iterations = state.get("max_iterations", 3)

        logger.info(
            "[Reflection] 开始评估 — 迭代 %d/%d, 已执行 %d 步骤",
            iteration_count + 1, max_iterations, len(execution_results),
        )

        # ── 强制终止检查 ──
        if iteration_count >= max_iterations:
            logger.warning(
                "[Reflection] 已达最大迭代次数 (%d/%d)，强制结束",
                iteration_count, max_iterations,
            )
            return {
                "should_continue": "finish",
                "reflection_feedback": f"已达到最大迭代次数 ({max_iterations})，强制进入整合阶段。",
                "iteration_count": iteration_count + 1,
            }

        # ── 检查是否有严重错误 ──
        all_errors = [r.get("error", "") for r in execution_results if r.get("error")]
        if all_errors and len(all_errors) == len(execution_results):
            logger.warning("[Reflection] 所有步骤均失败，强制结束")
            return {
                "should_continue": "finish",
                "reflection_feedback": "所有执行步骤均失败，建议检查工具配置或重试。",
                "iteration_count": iteration_count + 1,
            }

        # ── 构建评估输入 ──
        task_plan_summary = "\n".join([
            f"{t.get('id', i+1)}. {t.get('description', '')} "
            f"[工具: {t.get('tool_name', '无')}] "
            f"[状态: {t.get('status', 'unknown')}]"
            for i, t in enumerate(task_plan)
        ])

        exec_summary_parts = []
        for r in execution_results:
            step = r.get("step", "?")
            desc = r.get("description", "")[:80]
            result = r.get("result", "无结果")
            error = r.get("error", "")
            if error:
                exec_summary_parts.append(
                    f"步骤 {step}: ❌ {desc}\n错误: {error[:200]}"
                )
            else:
                exec_summary_parts.append(
                    f"步骤 {step}: ✅ {desc}\n结果: {str(result)[:300]}"
                )
        exec_summary = "\n\n".join(exec_summary_parts)

        user_message = REFLECTION_USER_TEMPLATE.format(
            user_input=user_input,
            task_plan_summary=task_plan_summary,
            execution_results_summary=exec_summary,
            total_steps=len(execution_results),
            iteration_count=iteration_count + 1,
            max_iterations=max_iterations,
        )

        try:
            response = self.call_llm_with_retry(REFLECTION_SYSTEM_PROMPT, user_message)
            evaluation = self.extract_json(response)

            decision = evaluation.get("decision", "finish")
            feedback = evaluation.get("feedback", "无反馈")
            confidence = evaluation.get("confidence", 0.5)
            failed_steps = evaluation.get("failed_steps", [])

            # 规范化决策
            if decision not in ("finish", "continue"):
                logger.warning("[Reflection] 未知决策 '%s'，默认使用 'finish'", decision)
                decision = "finish"

            logger.info(
                "[Reflection] 评估完成: decision=%s, confidence=%.2f, feedback=%s",
                decision, confidence, feedback[:100],
            )

            return {
                "should_continue": decision,
                "reflection_feedback": feedback,
                "iteration_count": iteration_count + 1,
            }

        except Exception as e:
            error_msg = f"反思评估失败: {str(e)}"
            logger.error("[Reflection] %s", error_msg, exc_info=True)

            # 降级处理：如果无法评估，默认结束
            return {
                "should_continue": "finish",
                "reflection_feedback": f"评估过程出错，默认结束: {error_msg}",
                "iteration_count": iteration_count + 1,
            }


def reflection_node(state: AgentState, config: RunnableConfig | None = None) -> dict:
    """
    LangGraph 节点函数：反思评估。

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

    reflection = ReflectionAgent(llm)
    return reflection.reflect(state)
