"""
测试配置文件 — 共享 fixtures 和 mock 对象。

策略：在导入被测模块之前，预先在 sys.modules 中注入 mock 模块，
避免对 langchain_openai、langchain_core 等真实包的依赖。
所有 LLM 交互均通过 MagicMock 验证，不需要真实 API。
"""

import sys
from unittest.mock import MagicMock


# ═══════════════════════════════════════════════════════
# 预注入 mock 模块 —— 必须在任何被测模块导入之前执行
# ═══════════════════════════════════════════════════════

class MockAIMessage:
    """模拟 langchain_core.messages.AIMessage。"""
    def __init__(self, content=""):
        self.content = content


class MockChatOpenAI:
    """模拟 langchain_openai.ChatOpenAI。"""
    def __init__(self, **kwargs):
        self.model = kwargs.get("model", "")
        self.temperature = kwargs.get("temperature", 0.3)
        self.max_tokens = kwargs.get("max_tokens", 4096)
        self.streaming = kwargs.get("streaming", False)

    def invoke(self, messages):
        return MockAIMessage(content="mock response")


def _mock_tool_decorator(*args, **kwargs):
    """
    模拟 @tool 装饰器。
    用法1: @tool  (args = (func,))
    用法2: @tool(...)  (args = (), kwargs 含参数)
    """
    if len(args) == 1 and callable(args[0]):
        # @tool 直接装饰
        func = args[0]
        func.invoke = lambda inp: func(**inp) if isinstance(inp, dict) else func(inp)
        func.name = func.__name__
        func.description = (func.__doc__ or "").strip()
        return func
    else:
        # @tool(...) 带参数
        def decorator(func):
            func.invoke = lambda inp: func(**inp) if isinstance(inp, dict) else func(inp)
            func.name = func.__name__
            func.description = (func.__doc__ or "").strip()
            return func
        return decorator


# Mock 整个 langchain_openai 包
_mock_langchain_openai = MagicMock()
_mock_langchain_openai.ChatOpenAI = MockChatOpenAI
sys.modules["langchain_openai"] = _mock_langchain_openai

# Mock langchain_core.messages
_mock_messages = MagicMock()
_mock_messages.SystemMessage = MagicMock()
_mock_messages.HumanMessage = MagicMock()
_mock_messages.AIMessage = MockAIMessage
_mock_messages.ToolMessage = MagicMock()
_mock_messages.BaseMessage = MagicMock()
sys.modules["langchain_core.messages"] = _mock_messages

# Mock langchain_core (父包)
_mock_langchain_core = MagicMock()
_mock_langchain_core.messages = _mock_messages
sys.modules["langchain_core"] = _mock_langchain_core

# Mock langchain_core.tools — 关键：@tool 装饰器
_mock_tools = MagicMock()
_mock_tools.BaseTool = MagicMock
_mock_tools.tool = _mock_tool_decorator
sys.modules["langchain_core.tools"] = _mock_tools

# Mock langgraph
_mock_langgraph = MagicMock()
_mock_langgraph.graph = MagicMock()
_mock_langgraph.graph.StateGraph = MagicMock
_mock_langgraph.graph.END = "__end__"
_mock_langgraph.graph.message = MagicMock()
_mock_langgraph.graph.message.add_messages = lambda x, y: x
sys.modules["langgraph"] = _mock_langgraph
sys.modules["langgraph.graph"] = _mock_langgraph.graph
sys.modules["langgraph.graph.message"] = _mock_langgraph.graph.message

# ═══════════════════════════════════════════════════════


import pytest


@pytest.fixture
def mock_llm():
    """
    创建模拟的 LLM 实例。
    使用 MagicMock，行为在各测试中定制。
    """
    llm = MagicMock()
    llm.temperature = 0.3
    llm.invoke.return_value = MockAIMessage(content="test response")
    return llm


@pytest.fixture
def sample_task_plan():
    """示例任务计划。"""
    return [
        {
            "id": 1,
            "description": "搜索相关信息",
            "tool_name": "web_search",
            "reasoning": "需要获取最新数据",
            "status": "pending",
            "result": "",
            "error": "",
        },
        {
            "id": 2,
            "description": "分析数据",
            "tool_name": "code_executor",
            "reasoning": "需要处理数据",
            "status": "pending",
            "result": "",
            "error": "",
        },
        {
            "id": 3,
            "description": "总结分析结果",
            "tool_name": None,
            "reasoning": "综合前面步骤",
            "status": "pending",
            "result": "",
            "error": "",
        },
    ]


@pytest.fixture
def sample_state(sample_task_plan):
    """示例 AgentState。"""
    return {
        "messages": [],
        "user_input": "分析特斯拉股价",
        "task_plan": sample_task_plan,
        "current_step": 0,
        "execution_results": [],
        "iteration_count": 0,
        "max_iterations": 3,
        "reflection_feedback": "",
        "should_continue": "",
        "final_report": "",
        "error": "",
    }
