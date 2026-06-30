"""
Agent 执行追踪与可观测性模块。

支持 LangSmith 和 LangFuse 两种 tracing 后端，
通过环境变量自动选择。零侵入 —— 所有 Agent 节点无需修改。

环境变量配置:
    # LangSmith (推荐)
    LANGCHAIN_TRACING_V2=true
    LANGCHAIN_API_KEY=ls_...
    LANGCHAIN_PROJECT=atp-agent-system

    # LangFuse (备选)
    LANGFUSE_PUBLIC_KEY=pk_...
    LANGFUSE_SECRET_KEY=sk_...
    LANGFUSE_HOST=https://cloud.langfuse.com  # 可选
"""

import os
import logging
from typing import Any

logger = logging.getLogger(__name__)


def setup_tracing() -> dict[str, Any]:
    """
    根据环境变量自动配置 tracing 回调。

    优先级: LangSmith > LangFuse > None

    Returns:
        包含 tracing 配置信息的字典，可用于日志诊断
    """
    result: dict[str, Any] = {
        "enabled": False,
        "provider": None,
    }

    # —— 方案 1: LangSmith ——
    if os.getenv("LANGCHAIN_TRACING_V2") == "true" and os.getenv("LANGCHAIN_API_KEY"):
        _setup_langsmith()
        result["enabled"] = True
        result["provider"] = "LangSmith"
        result["project"] = os.getenv("LANGCHAIN_PROJECT", "atp-agent-system")
        logger.info("🔍 Tracing 已启用: LangSmith (project=%s)", result["project"])
        return result

    # —— 方案 2: LangFuse ——
    if os.getenv("LANGFUSE_PUBLIC_KEY") and os.getenv("LANGFUSE_SECRET_KEY"):
        _setup_langfuse()
        result["enabled"] = True
        result["provider"] = "LangFuse"
        logger.info("🔍 Tracing 已启用: LangFuse")
        return result

    logger.info("🔍 Tracing 未启用（未检测到 LangSmith/LangFuse 配置）")
    return result


def _setup_langsmith() -> None:
    """配置 LangSmith tracing。"""
    try:
        # LangSmith 通过环境变量 + 回调自动生效
        # LANGCHAIN_TRACING_V2=true 即可
        # 设置默认 project
        if not os.getenv("LANGCHAIN_PROJECT"):
            os.environ["LANGCHAIN_PROJECT"] = "atp-agent-system"
    except Exception:
        logger.warning("LangSmith 配置失败，tracing 未启用")


def _setup_langfuse() -> None:
    """配置 LangFuse tracing。"""
    try:
        from langfuse.callback import CallbackHandler

        handler = CallbackHandler()
        # LangFuse 的 callback handler 会通过环境变量自动配置
        # 此 handler 可传递给 LangChain/LangGraph 的 callbacks 参数
        logger.info("LangFuse CallbackHandler 已创建")
    except ImportError:
        logger.warning(
            "LangFuse 包未安装。安装方法: pip install langfuse"
        )
    except Exception as e:
        logger.warning("LangFuse 配置失败: %s", e)


def get_tracing_callbacks() -> list:
    """
    获取当前启用的 tracing 回调列表。

    用于传递给 LangChain/LangGraph 的 callbacks 参数。

    Returns:
        回调处理器列表
    """
    callbacks = []

    # LangSmith: 环境变量自动生效，无需显式 callback
    # (LANGCHAIN_TRACING_V2=true 自动注入)

    # LangFuse: 需要显式 callback
    if os.getenv("LANGFUSE_PUBLIC_KEY"):
        try:
            from langfuse.callback import CallbackHandler
            callbacks.append(CallbackHandler())
        except ImportError:
            pass

    return callbacks
