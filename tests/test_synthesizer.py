"""
SynthesizerAgent 结果整合器测试
"""

import pytest
from unittest.mock import MagicMock
from langchain_core.messages import AIMessage
from agents.synthesizer import SynthesizerAgent


class TestSynthesizerAgent:
    """测试 SynthesizerAgent"""

    def test_synthesize_success(self, mock_llm):
        """测试正常整合生成报告。"""
        mock_llm.invoke.return_value = AIMessage(content="# 分析报告\n\n完整报告内容...")
        agent = SynthesizerAgent(mock_llm)

        state = {
            "user_input": "分析特斯拉股价",
            "task_plan": [
                {"id": 1, "description": "搜索数据", "tool_name": "web_search"},
            ],
            "execution_results": [
                {"step": 1, "description": "搜索数据", "result": "搜索结果...", "tool_used": "web_search", "error": ""},
            ],
            "reflection_feedback": "结果满意",
        }
        result = agent.synthesize(state)

        assert "# 分析报告" in result["final_report"]
        assert result["error"] == ""

    def test_synthesize_with_failed_steps(self, mock_llm):
        """测试包含失败步骤的报告整合。"""
        mock_llm.invoke.return_value = AIMessage(content="# 报告\n部分失败")
        agent = SynthesizerAgent(mock_llm)

        state = {
            "user_input": "test",
            "task_plan": [{"id": 1, "description": "失败任务", "tool_name": "web_search"}],
            "execution_results": [
                {"step": 1, "description": "失败任务", "result": "", "tool_used": "web_search", "error": "网络错误"},
            ],
            "reflection_feedback": "有步骤失败",
        }
        result = agent.synthesize(state)
        assert "final_report" in result
        assert "# 报告" in result["final_report"]

    def test_synthesize_fallback_on_error(self, mock_llm):
        """测试 LLM 调用失败时的降级报告。"""
        mock_llm.invoke.side_effect = RuntimeError("API Error")
        agent = SynthesizerAgent(mock_llm)

        state = {
            "user_input": "测试问题",
            "task_plan": [{"id": 1, "description": "搜索", "tool_name": "web_search"}],
            "execution_results": [
                {"step": 1, "description": "搜索", "result": "结果", "tool_used": "web_search", "error": ""},
            ],
            "reflection_feedback": "",
        }
        result = agent.synthesize(state)

        assert "降级生成" in result["final_report"]
        assert "测试问题" in result["final_report"]
        assert result["error"] != ""

    def test_fallback_report_structure(self, mock_llm):
        """测试降级报告包含所有必需信息。"""
        agent = SynthesizerAgent(mock_llm)
        report = agent._build_fallback_report(
            user_input="测试问题",
            task_plan=[{"id": 1, "description": "搜索"}],
            execution_results=[
                {"step": 1, "description": "搜索", "result": "结果文本", "error": ""},
                {"step": 2, "description": "分析", "result": "分析文本", "error": "错误信息"},
            ],
        )
        assert "降级生成" in report
        assert "测试问题" in report
        assert "结果文本" in report
        assert "错误信息" in report

    def test_synthesize_empty_reflection_feedback(self, mock_llm):
        """测试空反思反馈的处理。"""
        mock_llm.invoke.return_value = AIMessage(content="# Report")
        agent = SynthesizerAgent(mock_llm)

        state = {
            "user_input": "test",
            "task_plan": [],
            "execution_results": [{"step": 1, "result": "ok", "error": ""}],
            "reflection_feedback": "",
        }
        result = agent.synthesize(state)
        assert "final_report" in result
