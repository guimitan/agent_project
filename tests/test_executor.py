"""
ExecutorAgent 工具执行器测试
"""

import pytest
from unittest.mock import MagicMock, patch
from langchain_core.messages import AIMessage
from agents.executor import ExecutorAgent, _extract_tool_input


class TestExtractToolInput:
    """测试工具参数提取"""

    def test_extract_param_chinese_colon(self):
        """中文冒号提取参数。"""
        text = "工具: calculator\n参数：2 + 3 * 4\n"
        result = ExecutorAgent._extract_tool_input(text, "fallback")
        assert result == "2 + 3 * 4"

    def test_extract_param_english_colon(self):
        """英文冒号提取参数。"""
        text = "参数: sqrt(16)"
        result = ExecutorAgent._extract_tool_input(text, "fallback")
        assert result == "sqrt(16)"

    def test_extract_input_keyword(self):
        """提取 input: 标记。"""
        text = "input: 1 + 1"
        result = ExecutorAgent._extract_tool_input(text, "fallback")
        assert result == "1 + 1"

    def test_extract_fallback_to_task_desc(self):
        """无参数标记时回退到任务描述。"""
        text = "我将直接回答这个问题"
        result = ExecutorAgent._extract_tool_input(text, "任务描述")
        assert result == "任务描述"


class TestExecutorAgent:
    """测试 ExecutorAgent"""

    def test_execute_step_no_tool(self, mock_llm):
        """测试执行不需要工具的子任务。"""
        mock_llm.invoke.return_value = AIMessage(content="直接回答的内容")
        agent = ExecutorAgent(mock_llm)

        state = {
            "task_plan": [
                {"id": 1, "description": "回答问题", "tool_name": None},
            ],
            "current_step": 0,
            "execution_results": [],
        }
        result = agent.execute_step(state)

        assert len(result["execution_results"]) == 1
        assert result["execution_results"][0]["result"] == "直接回答的内容"
        assert result["execution_results"][0]["error"] == ""
        assert result["current_step"] == 1

    def test_execute_all_steps_done(self, mock_llm):
        """测试所有步骤已完成时不再执行。"""
        agent = ExecutorAgent(mock_llm)
        state = {
            "task_plan": [{"id": 1, "description": "done"}],
            "current_step": 1,  # 已执行完
            "execution_results": [{"step": 1, "result": "done"}],
        }
        result = agent.execute_step(state)
        assert "execution_results" in result

    def test_execute_step_with_error(self, mock_llm):
        """测试执行失败时的错误处理。"""
        mock_llm.invoke.side_effect = RuntimeError("模拟执行错误")
        agent = ExecutorAgent(mock_llm)

        state = {
            "task_plan": [
                {"id": 1, "description": "失败任务", "tool_name": "web_search"},
            ],
            "current_step": 0,
            "execution_results": [],
        }
        result = agent.execute_step(state)

        assert len(result["execution_results"]) == 1
        assert "模拟执行错误" in result["execution_results"][0]["error"]
        assert "执行失败" in result["error"]

    def test_execute_step_with_previous_results(self, mock_llm):
        """测试带之前结果的执行（上下文传递）。"""
        mock_llm.invoke.return_value = AIMessage(content="基于前一步的结果分析")
        agent = ExecutorAgent(mock_llm)

        state = {
            "task_plan": [
                {"id": 1, "description": "第一步", "tool_name": None},
                {"id": 2, "description": "第二步", "tool_name": None},
            ],
            "current_step": 1,
            "execution_results": [
                {"step": 1, "description": "第一步", "result": "第一步结果"},
            ],
        }
        result = agent.execute_step(state)
        assert len(result["execution_results"]) == 2  # 追加到已有结果

    def test_execute_with_unregistered_tool(self, mock_llm):
        """测试使用未注册工具时的降级处理。"""
        mock_llm.invoke.return_value = AIMessage(content="LLM 直接回答")
        agent = ExecutorAgent(mock_llm)
        # 确保工具缓存为空
        agent._tools = {}

        state = {
            "task_plan": [
                {"id": 1, "description": "用不存在的工具", "tool_name": "unknown_tool"},
            ],
            "current_step": 0,
            "execution_results": [],
        }
        result = agent.execute_step(state)
        assert len(result["execution_results"]) == 1
        assert "未在注册中心找到" in result["execution_results"][0]["result"]
