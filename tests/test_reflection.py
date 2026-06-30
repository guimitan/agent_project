"""
ReflectionAgent 反思评估器测试
"""

import pytest
from unittest.mock import MagicMock
from langchain_core.messages import AIMessage
from agents.reflection import ReflectionAgent


class TestReflectionAgent:
    """测试 ReflectionAgent"""

    def test_force_finish_on_max_iterations(self, mock_llm):
        """达到最大迭代次数时强制结束。"""
        agent = ReflectionAgent(mock_llm)
        state = {
            "user_input": "test",
            "task_plan": [],
            "execution_results": [{"result": "ok"}],
            "iteration_count": 3,
            "max_iterations": 3,
        }
        result = agent.reflect(state)
        assert result["should_continue"] == "finish"
        assert "最大迭代次数" in result["reflection_feedback"]

    def test_force_finish_all_steps_failed(self, mock_llm):
        """所有步骤失败时强制结束。"""
        agent = ReflectionAgent(mock_llm)
        state = {
            "user_input": "test",
            "task_plan": [],
            "execution_results": [
                {"error": "error1"},
                {"error": "error2"},
            ],
            "iteration_count": 0,
            "max_iterations": 3,
        }
        result = agent.reflect(state)
        assert result["should_continue"] == "finish"
        assert "失败" in result["reflection_feedback"]

    def test_reflect_decision_finish(self, mock_llm):
        """正常评估——决定 finish。"""
        reflection_json = """```json
        {
            "decision": "finish",
            "feedback": "所有步骤执行成功，结果完整",
            "failed_steps": [],
            "confidence": 0.95
        }
        ```"""
        mock_llm.invoke.return_value = AIMessage(content=reflection_json)
        agent = ReflectionAgent(mock_llm)

        state = {
            "user_input": "test",
            "task_plan": [{"id": 1, "description": "搜索", "tool_name": "web_search"}],
            "execution_results": [{"step": 1, "result": "success"}],
            "iteration_count": 0,
            "max_iterations": 3,
        }
        result = agent.reflect(state)

        assert result["should_continue"] == "finish"
        assert result["reflection_feedback"] == "所有步骤执行成功，结果完整"
        assert result["iteration_count"] == 1

    def test_reflect_decision_continue(self, mock_llm):
        """正常评估——决定 continue（需重新执行）。"""
        reflection_json = """```json
        {
            "decision": "continue",
            "feedback": "搜索结果不够充分，需要更多信息",
            "failed_steps": [1],
            "confidence": 0.4
        }
        ```"""
        mock_llm.invoke.return_value = AIMessage(content=reflection_json)
        agent = ReflectionAgent(mock_llm)

        state = {
            "user_input": "test",
            "task_plan": [{"id": 1, "description": "搜索"}],
            "execution_results": [{"step": 1, "result": "不完整的结果"}],
            "iteration_count": 0,
            "max_iterations": 3,
        }
        result = agent.reflect(state)

        assert result["should_continue"] == "continue"
        assert result["reflection_feedback"] == "搜索结果不够充分，需要更多信息"

    def test_reflect_unknown_decision_defaults_to_finish(self, mock_llm):
        """未知决策默认使用 finish。"""
        reflection_json = """```json
        {
            "decision": "unknown_value",
            "feedback": "test",
            "failed_steps": [],
            "confidence": 0.5
        }
        ```"""
        mock_llm.invoke.return_value = AIMessage(content=reflection_json)
        agent = ReflectionAgent(mock_llm)

        state = {
            "user_input": "test",
            "task_plan": [],
            "execution_results": [{"result": "ok"}],
            "iteration_count": 0,
            "max_iterations": 3,
        }
        result = agent.reflect(state)
        assert result["should_continue"] == "finish"

    def test_reflect_fallback_on_error(self, mock_llm):
        """LLM 调用失败时的降级处理。"""
        mock_llm.invoke.side_effect = RuntimeError("API Error")
        agent = ReflectionAgent(mock_llm)

        state = {
            "user_input": "test",
            "task_plan": [],
            "execution_results": [{"result": "ok"}],
            "iteration_count": 0,
            "max_iterations": 3,
        }
        result = agent.reflect(state)

        assert result["should_continue"] == "finish"
        assert "出错" in result["reflection_feedback"]
