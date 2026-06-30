"""
工具执行器 Agent
负责按计划逐个执行子任务，使用 ReAct（思考-行动-观察）模式调用工具。
"""

from langchain_openai import ChatOpenAI
from langchain_core.messages import HumanMessage, SystemMessage, AIMessage, ToolMessage
from langchain_core.tools import BaseTool
from langchain_core.runnables import RunnableConfig
from state.agent_state import AgentState
from agents.base import AgentBase
from tools.registry import tool_registry
from utils.logger import logger
from utils.parallel import execute_parallel, identify_parallel_groups

# ── 执行器 System Prompt ──
EXECUTOR_SYSTEM_PROMPT = """你是一位工具执行专家。你的职责是使用可用工具完成分配给你的子任务。

## 工作方式
1. 仔细阅读当前子任务的描述
2. 如果有之前的执行结果可以参考，请利用它们
3. 选择合适的工具并构造正确的输入
4. 如果子任务不需要工具，直接用你的知识回答

## 输出格式
对于需要工具的任务，请说明你要调用哪个工具及参数：
```
工具: <tool_name>
参数: <parameters>
```

对于不需要工具的任务，请直接给出答案：
```
答案: <your_direct_answer>
```

## 注意事项
- 每次只处理当前这一个子任务
- 搜索结果要引用来源
- 计算结果要展示过程
- 如果工具调用失败，尝试其他方式或说明原因
"""


class ExecutorAgent(AgentBase):
    """工具执行 Agent"""

    def __init__(self, llm: ChatOpenAI):
        super().__init__(llm, name="Executor")
        self._tools: dict[str, BaseTool] = {}

    def _ensure_tools_loaded(self) -> None:
        """确保工具已加载到本地缓存。"""
        if not self._tools:
            all_tools = tool_registry.list_tools()
            self._tools = {t.name: t for t in all_tools}
            logger.info("[Executor] 已加载 %d 个工具", len(self._tools))

    def execute_step(self, state: AgentState) -> dict:
        """
        执行当前子任务。

        从 state 中读取 task_plan 和 current_step，执行对应的子任务。

        Args:
            state: 当前 AgentState

        Returns:
            包含执行结果的状态更新字典
        """
        task_plan = state.get("task_plan", [])
        current_step = state.get("current_step", 0)
        execution_results = list(state.get("execution_results", []))
        prev_results = execution_results

        # 检查是否所有任务已完成
        if current_step >= len(task_plan):
            logger.info("[Executor] 所有子任务已执行完成")
            return {"execution_results": execution_results}

        current_task = task_plan[current_step]
        tool_name = current_task.get("tool_name")
        task_desc = current_task.get("description", "")

        logger.info(
            "[Executor] 执行步骤 %d/%d: %s (工具: %s)",
            current_step + 1, len(task_plan), task_desc[:80], tool_name or "无",
        )

        # ── 构建执行上下文 ──
        context_parts = [f"## 当前子任务 (步骤 {current_step + 1}/{len(task_plan)})"]
        context_parts.append(f"**任务描述**: {task_desc}")
        context_parts.append(f"**指定工具**: {tool_name or '无需工具'}")

        if prev_results:
            context_parts.append("\n## 之前步骤的结果（供参考）")
            for i, r in enumerate(prev_results):
                context_parts.append(f"\n### 步骤 {i + 1}")
                context_parts.append(f"**描述**: {r.get('description', '')}")
                context_parts.append(f"**结果**: {r.get('result', '无结果')[:500]}")

        context = "\n".join(context_parts)

        try:
            # ── 调用 LLM 决定如何执行 ──
            response = self.call_llm(EXECUTOR_SYSTEM_PROMPT, context)

            # ── 如果需要工具，调用工具 ──
            if tool_name:
                self._ensure_tools_loaded()
                tool = self._tools.get(tool_name)
                if tool:
                    # 从 LLM 响应中提取工具输入参数
                    tool_input = self._extract_tool_input(response, task_desc)
                    logger.info("[Executor] 调用工具 %s，输入: %s", tool_name, tool_input[:100])

                    try:
                        tool_result = tool.invoke(tool_input)
                        result_text = str(tool_result)
                    except Exception as tool_error:
                        result_text = f"❌ 工具调用失败: {str(tool_error)}"
                        logger.error("[Executor] 工具 %s 执行异常: %s", tool_name, str(tool_error))
                else:
                    result_text = f"⚠️ 工具 '{tool_name}' 未在注册中心找到，使用 LLM 直接回答:\n{response}"
                    logger.warning("[Executor] 工具 %s 未注册", tool_name)
            else:
                result_text = response

            # ── 记录结果 ──
            task_result = {
                "step": current_step + 1,
                "description": task_desc,
                "tool_used": tool_name,
                "result": result_text,
                "error": "",
            }
            execution_results.append(task_result)

            logger.info("[Executor] 步骤 %d 完成", current_step + 1)

            return {
                "execution_results": execution_results,
                "current_step": current_step + 1,
                "error": "",
            }

        except Exception as e:
            error_msg = f"步骤 {current_step + 1} 执行失败: {str(e)}"
            logger.error("[Executor] %s", error_msg, exc_info=True)

            task_result = {
                "step": current_step + 1,
                "description": task_desc,
                "tool_used": tool_name,
                "result": "",
                "error": str(e),
            }
            execution_results.append(task_result)

            return {
                "execution_results": execution_results,
                "current_step": current_step + 1,
                "error": error_msg,
            }

    def execute_batch(
        self,
        state: AgentState,
        parallel_indices: list[int],
    ) -> dict:
        """
        并行执行一批独立的子任务。

        通过线程池并行调用工具，显著缩短多工具任务的总耗时。

        Args:
            state: 当前 AgentState
            parallel_indices: 需要并行执行的子任务索引列表

        Returns:
            包含 execution_results 和 current_step 的更新字典
        """
        task_plan = state.get("task_plan", [])
        execution_results = list(state.get("execution_results", []))
        current_step = state.get("current_step", 0)

        subtasks = [task_plan[i] for i in parallel_indices if i < len(task_plan)]

        if not subtasks:
            return {}

        logger.info(
            "[Executor] 并行执行 %d 个子任务: indices=%s",
            len(subtasks), parallel_indices,
        )

        self._ensure_tools_loaded()

        def _exec_single(task: dict, index: int) -> dict:
            """单个任务的执行闭包。"""
            task_desc = task.get("description", "")
            tool_name = task.get("tool_name")

            if tool_name:
                tool = self._tools.get(tool_name)
                if tool:
                    try:
                        tool_input = self._extract_tool_input(task_desc, task_desc)
                        tool_result = tool.invoke(tool_input)
                        result_text = str(tool_result)
                    except Exception as e:
                        result_text = f"❌ 并行执行失败: {str(e)}"
                else:
                    result_text = f"⚠️ 工具 '{tool_name}' 未找到"
            else:
                result_text = f"（无需工具）{task_desc}"

            return {
                "step": parallel_indices[index] + 1,
                "description": task_desc,
                "tool_used": tool_name,
                "result": result_text,
                "error": "",
            }

        # 并行执行
        parallel_results = execute_parallel(subtasks, _exec_single)

        # 按原始 step 编号排序后追加
        parallel_results.sort(key=lambda r: r.get("step", 0))
        execution_results.extend(parallel_results)

        # 更新 current_step（跳过已执行的并行任务）
        max_idx = max(parallel_indices) if parallel_indices else current_step
        new_step = max_idx + 1

        return {
            "execution_results": execution_results,
            "current_step": new_step,
            "error": "",
        }

    @staticmethod
    def _extract_tool_input(llm_response: str, task_description: str) -> str:
        """
        从 LLM 响应中提取工具的输入参数。

        Args:
            llm_response: LLM 的响应文本
            task_description: 子任务描述

        Returns:
            工具的输入字符串
        """
        # 尝试提取 "参数:" 后面的内容
        import re

        # 匹配 "参数: xxx" 或 "参数：xxx"
        param_match = re.search(r"参数[：:]\s*(.+?)(?:\n|$)", llm_response)
        if param_match:
            return param_match.group(1).strip()

        # 匹配 "input: xxx"
        input_match = re.search(r"input[：:]\s*(.+?)(?:\n|$)", llm_response, re.IGNORECASE)
        if input_match:
            return input_match.group(1).strip()

        # 如果没有明确参数，使用任务描述作为搜索查询等工具的输入
        return task_description


def executor_node(state: AgentState, config: RunnableConfig | None = None) -> dict:
    """
    LangGraph 节点函数：执行一个子任务。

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

    executor = ExecutorAgent(llm)
    return executor.execute_step(state)
