"""
PlannerAgent 任务规划器测试
"""

import pytest
from unittest.mock import MagicMock, patch
from langchain_core.messages import AIMessage
from agents.planner import PlannerAgent


class TestPlannerAgent:
    """测试 PlannerAgent"""

    def test_plan_success(self, mock_llm):
        """测试正常规划——返回有效的任务计划。"""
        plan_json = """```json
        [
            {"id": 1, "description": "搜索特斯拉股价", "tool_name": "web_search", "reasoning": "需要最新数据"},
            {"id": 2, "description": "分析趋势", "tool_name": "code_executor", "reasoning": "需要计算"},
            {"id": 3, "description": "总结报告", "tool_name": null, "reasoning": "综合信息"}
        ]
        ```"""
        mock_llm.invoke.return_value = AIMessage(content=plan_json)

        agent = PlannerAgent(mock_llm)
        state = {"user_input": "分析特斯拉股价", "task_plan": [], "execution_results": []}
        result = agent.plan(state)

        assert len(result["task_plan"]) == 3
        assert result["task_plan"][0]["description"] == "搜索特斯拉股价"
        assert result["task_plan"][0]["tool_name"] == "web_search"
        assert result["task_plan"][0]["status"] == "pending"
        assert result["current_step"] == 0
        assert result["error"] == ""

    def test_plan_empty_input(self, mock_llm):
        """测试空输入的处理。"""
        agent = PlannerAgent(mock_llm)
        state = {"user_input": "", "task_plan": [], "execution_results": []}
        result = agent.plan(state)

        assert len(result["task_plan"]) == 1
        assert result["task_plan"][0]["status"] == "failed"
        assert "用户输入为空" in result["error"]

    def test_plan_fallback_on_llm_failure(self, mock_llm):
        """测试 LLM 调用失败时的降级处理。"""
        mock_llm.invoke.side_effect = RuntimeError("API Error")
        agent = PlannerAgent(mock_llm)
        state = {"user_input": "测试问题", "task_plan": [], "execution_results": []}
        result = agent.plan(state)

        assert len(result["task_plan"]) == 1  # 降级计划
        assert result["task_plan"][0]["description"] == "测试问题"
        assert "任务规划失败" in result["error"]

    def test_plan_validates_and_completes_tasks(self, mock_llm):
        """测试自动补全缺失字段。"""
        incomplete_json = """```json
        [{"id": 1, "description": "搜索"}]
        ```"""
        mock_llm.invoke.return_value = AIMessage(content=incomplete_json)
        agent = PlannerAgent(mock_llm)
        state = {"user_input": "test", "task_plan": [], "execution_results": []}
        result = agent.plan(state)

        task = result["task_plan"][0]
        assert task["tool_name"] is None  # 补全默认值
        assert task["status"] == "pending"
        assert task["result"] == ""
        assert task["error"] == ""
