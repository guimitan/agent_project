"""
工具注册中心
统一管理所有可供 Agent 调用的工具，支持注册、查找、列表。
新增工具只需在此文件中注册即可，无需修改 Agent 代码。
"""

from langchain_core.tools import BaseTool
from utils.logger import logger


class ToolRegistry:
    """
    工具注册中心（单例模式）。

    使用方式:
        registry = ToolRegistry()
        registry.register(my_tool)
        tool = registry.get("tool_name")
        all_tools = registry.list_tools()
    """

    _instance = None

    def __new__(cls) -> "ToolRegistry":
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._tools: dict[str, BaseTool] = {}
            cls._instance._initialized = False
        return cls._instance

    def register(self, tool: BaseTool) -> None:
        """
        注册一个工具。

        Args:
            tool: LangChain BaseTool 实例

        Raises:
            ValueError: 如果同名工具已存在
        """
        if tool.name in self._tools:
            logger.warning("工具 %s 已存在，将被覆盖", tool.name)
        self._tools[tool.name] = tool
        logger.info("工具已注册: %s — %s", tool.name, tool.description)

    def get(self, name: str) -> BaseTool | None:
        """
        按名称获取工具。

        Args:
            name: 工具名称

        Returns:
            BaseTool 实例，不存在则返回 None
        """
        tool = self._tools.get(name)
        if tool is None:
            logger.warning("工具 %s 未找到", name)
        return tool

    def list_tools(self) -> list[BaseTool]:
        """
        获取所有已注册工具的列表。

        Returns:
            BaseTool 列表
        """
        return list(self._tools.values())

    def get_tool_names(self) -> list[str]:
        """获取所有工具名称。"""
        return list(self._tools.keys())

    def get_tools_description(self) -> str:
        """
        生成工具列表的描述文本（用于 Prompt 注入）。

        Returns:
            格式化的工具描述字符串
        """
        lines = []
        for i, tool in enumerate(self._tools.values(), 1):
            lines.append(f"{i}. **{tool.name}**: {tool.description}")
        return "\n".join(lines)

    @property
    def is_empty(self) -> bool:
        """检查注册中心是否为空。"""
        return len(self._tools) == 0


# ── 全局单例 ──
tool_registry = ToolRegistry()
