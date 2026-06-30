"""
ToolRegistry 工具注册中心测试
"""

import pytest
from unittest.mock import MagicMock
from langchain_core.tools import tool

# 注意：test 中需要新实例，不能直接用全局单例
from tools.registry import ToolRegistry


def _make_mock_tool(name: str, description: str = ""):
    """创建一个简单的模拟工具。"""
    t = MagicMock()
    t.name = name
    t.description = description
    return t


class TestToolRegistry:
    """测试 ToolRegistry"""

    def setup_method(self):
        """每个测试方法前创建新的注册中心实例。"""
        self.registry = ToolRegistry.__new__(ToolRegistry)
        self.registry._tools = {}
        self.registry._initialized = False

    def test_register_single_tool(self):
        """注册单个工具。"""
        tool = _make_mock_tool("search", "Search the web")
        self.registry.register(tool)
        assert self.registry.get("search") == tool
        assert not self.registry.is_empty

    def test_register_multiple_tools(self):
        """注册多个工具。"""
        t1 = _make_mock_tool("search")
        t2 = _make_mock_tool("calculator")
        self.registry.register(t1)
        self.registry.register(t2)
        assert len(self.registry.list_tools()) == 2
        assert set(self.registry.get_tool_names()) == {"search", "calculator"}

    def test_register_duplicate_overwrites(self):
        """重复注册同名工具会覆盖。"""
        t1 = _make_mock_tool("search", "Old")
        t2 = _make_mock_tool("search", "New")
        self.registry.register(t1)
        self.registry.register(t2)
        assert self.registry.get("search").description == "New"

    def test_get_missing_tool(self):
        """获取不存在的工具返回 None。"""
        assert self.registry.get("nonexistent") is None

    def test_is_empty_initial(self):
        """初始状态为空。"""
        assert self.registry.is_empty

    def test_list_tools_empty(self):
        """空注册中心的列表为空。"""
        assert self.registry.list_tools() == []

    def test_get_tools_description(self):
        """测试工具描述生成。"""
        t1 = _make_mock_tool("search", "Search the web")
        t2 = _make_mock_tool("calc", "Do math")
        self.registry.register(t1)
        self.registry.register(t2)
        desc = self.registry.get_tools_description()
        assert "search" in desc
        assert "calc" in desc
        assert "Search the web" in desc
        assert "Do math" in desc
