"""
网络搜索工具
基于 Tavily Search API，提供实时网页搜索能力。
"""

import os
from langchain_core.tools import tool
from utils.logger import logger


@tool
def web_search(query: str) -> str:
    """
    在互联网上搜索实时信息。当需要查找最新新闻、数据、事实或不确定的知识时使用此工具。

    Args:
        query: 搜索查询字符串，用中文或英文描述要搜索的内容

    Returns:
        搜索结果摘要，包含标题、URL 和内容片段
    """
    api_key = os.getenv("TAVILY_API_KEY", "")
    if not api_key:
        error_msg = (
            "⚠️ 搜索工具不可用：未设置 TAVILY_API_KEY 环境变量。"
            "请在 .env 文件中配置 TAVILY_API_KEY。"
        )
        logger.warning(error_msg)
        return error_msg

    try:
        from tavily import TavilyClient

        client = TavilyClient(api_key=api_key)
        logger.info("执行搜索: %s", query[:100])

        response = client.search(
            query=query,
            search_depth="basic",       # basic / advanced
            max_results=5,              # 返回最多5条结果
            include_answer=True,        # 包含 AI 总结答案
        )

        # 格式化结果
        parts = []

        if response.get("answer"):
            parts.append(f"📌 **AI 摘要**: {response['answer']}\n")

        parts.append("🔗 **搜索结果**:")
        for i, result in enumerate(response.get("results", []), 1):
            title = result.get("title", "无标题")
            url = result.get("url", "")
            content = result.get("content", "无内容")
            # 截断过长内容
            if len(content) > 300:
                content = content[:300] + "..."
            parts.append(f"\n{i}. **{title}**\n   URL: {url}\n   摘要: {content}")

        formatted = "\n".join(parts)
        logger.info("搜索完成，返回 %d 条结果", len(response.get("results", [])))
        return formatted

    except ImportError:
        error_msg = "⚠️ 搜索工具不可用：请安装 tavily-python: pip install tavily-python"
        logger.error(error_msg)
        return error_msg
    except Exception as e:
        error_msg = f"❌ 搜索失败: {str(e)}"
        logger.error("搜索异常: %s", str(e))
        return error_msg
