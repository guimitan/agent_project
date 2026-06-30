"""
AgentBase 基类测试
"""

import pytest
import json
from unittest.mock import MagicMock
from langchain_core.messages import AIMessage
from agents.base import AgentBase


class TestAgentBase:
    """测试 AgentBase 基类"""

    def test_init(self, mock_llm):
        """测试 Agent 初始化。"""
        agent = AgentBase(mock_llm, name="TestAgent")
        assert agent.llm == mock_llm
        assert agent.name == "TestAgent"

    def test_call_llm_success(self, mock_llm):
        """测试 LLM 调用成功。"""
        agent = AgentBase(mock_llm)
        result = agent.call_llm("system prompt", "user message")
        mock_llm.invoke.assert_called_once()
        assert result == "test response"

    def test_call_llm_failure(self, mock_llm):
        """测试 LLM 调用失败时抛出 RuntimeError。"""
        mock_llm.invoke.side_effect = RuntimeError("API Error")
        agent = AgentBase(mock_llm)
        with pytest.raises(RuntimeError, match="LLM 调用失败"):
            agent.call_llm("system", "user")

    def test_call_llm_with_retry_success(self, mock_llm):
        """测试重试机制——首次成功后不再重试。"""
        agent = AgentBase(mock_llm)
        result = agent.call_llm_with_retry("system", "user", max_retries=2)
        assert result == "test response"
        assert mock_llm.invoke.call_count == 1  # 只调用一次

    def test_call_llm_with_retry_eventually_succeeds(self, mock_llm):
        """测试重试机制——第二次成功。"""
        mock_llm.invoke.side_effect = [
            RuntimeError("First fail"),
            AIMessage(content="success on retry"),
        ]
        agent = AgentBase(mock_llm)
        result = agent.call_llm_with_retry("system", "user", max_retries=2)
        assert result == "success on retry"
        assert mock_llm.invoke.call_count == 2

    def test_call_llm_with_retry_all_fail(self, mock_llm):
        """测试重试机制——所有尝试失败。"""
        mock_llm.invoke.side_effect = RuntimeError("Always fail")
        agent = AgentBase(mock_llm)
        with pytest.raises(RuntimeError, match="LLM 调用失败"):
            agent.call_llm_with_retry("system", "user", max_retries=2)
        assert mock_llm.invoke.call_count == 3  # 1 次原始 + 2 次重试


class TestExtractJson:
    """测试 JSON 提取"""

    def test_extract_markdown_json_block(self):
        """从 ```json 代码块中提取 JSON。"""
        text = '```json\n{"key": "value"}\n```'
        result = AgentBase.extract_json(text)
        assert result == {"key": "value"}

    def test_extract_markdown_code_block(self):
        """从无语言标记的 ``` 代码块中提取 JSON。"""
        text = '```\n{"key": "value"}\n```'
        result = AgentBase.extract_json(text)
        assert result == {"key": "value"}

    def test_extract_bare_json(self):
        """从纯文本中提取 JSON 对象。"""
        text = '一些文字 {"key": "value"} 更多文字'
        result = AgentBase.extract_json(text)
        assert result == {"key": "value"}

    def test_extract_nested_json(self):
        """提取嵌套 JSON 对象。"""
        text = '{"outer": {"inner": [1, 2, 3]}}'
        result = AgentBase.extract_json(text)
        assert result == {"outer": {"inner": [1, 2, 3]}}

    def test_extract_failure_no_json(self):
        """无法提取 JSON 时抛出 ValueError。"""
        with pytest.raises(ValueError, match="无法从响应中提取 JSON"):
            AgentBase.extract_json("no json here at all")

    def test_repair_trailing_comma(self):
        """自动修复 JSON 中的尾部逗号。"""
        text = '{"name": "test", "value": 123,}'
        result = AgentBase.extract_json(text)
        assert result == {"name": "test", "value": 123}


class TestExtractList:
    """测试 JSON 数组提取"""

    def test_extract_list_bare(self):
        """从文本中提取 JSON 数组。"""
        text = '[1, 2, 3]'
        result = AgentBase.extract_list(text)
        assert result == [1, 2, 3]

    def test_extract_list_in_markdown(self):
        """从 Markdown 代码块中提取数组。"""
        text = '```json\n[{"id": 1}, {"id": 2}]\n```'
        result = AgentBase.extract_list(text)
        assert result == [{"id": 1}, {"id": 2}]

    def test_extract_list_failure(self):
        """无法提取数组时抛出 ValueError。"""
        with pytest.raises(ValueError, match="无法从响应中提取 JSON 数组"):
            AgentBase.extract_list("no array here")
