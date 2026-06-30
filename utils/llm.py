"""
LLM 工厂模块
统一管理 LLM 实例的创建，支持通义千问（OpenAI 兼容模式）。
"""

import os
from langchain_openai import ChatOpenAI
from utils.logger import logger


def create_llm(
    model: str | None = None,
    temperature: float = 0.3,
    max_tokens: int = 4096,
) -> ChatOpenAI:
    """
    创建 LLM 实例（通过 OpenAI 兼容接口调用通义千问）。

    Args:
        model: 模型名称，默认从环境变量 LLM_MODEL 读取，fallback 为 qwen-plus
        temperature: 生成温度，0-1，越低越确定性
        max_tokens: 最大输出 token 数

    Returns:
        ChatOpenAI 实例，已配置为调用通义千问 API

    Raises:
        ValueError: 如果 DASHSCOPE_API_KEY 环境变量未设置
    """
    api_key = os.getenv("DASHSCOPE_API_KEY")
    if not api_key:
        raise ValueError(
            "未找到 DASHSCOPE_API_KEY 环境变量。"
            "请在 .env 文件中设置 DASHSCOPE_API_KEY=你的API密钥"
        )

    if model is None:
        model = os.getenv("LLM_MODEL", "qwen-plus")

    logger.info("初始化 LLM: model=%s, temperature=%.2f", model, temperature)

    return ChatOpenAI(
        model=model,
        api_key=api_key,
        base_url="https://dashscope.aliyuncs.com/compatible-mode/v1",
        temperature=temperature,
        max_tokens=max_tokens,
        streaming=False,  # 图节点中不使用流式
    )


def create_streaming_llm(
    model: str | None = None,
    temperature: float = 0.3,
    max_tokens: int = 4096,
) -> ChatOpenAI:
    """
    创建支持流式输出的 LLM 实例，用于 Streamlit 前端实时展示。

    Args:
        model: 模型名称
        temperature: 生成温度
        max_tokens: 最大输出 token 数

    Returns:
        启用 streaming 的 ChatOpenAI 实例
    """
    api_key = os.getenv("DASHSCOPE_API_KEY")
    if not api_key:
        raise ValueError(
            "未找到 DASHSCOPE_API_KEY 环境变量。"
            "请在 .env 文件中设置 DASHSCOPE_API_KEY=你的API密钥"
        )

    if model is None:
        model = os.getenv("LLM_MODEL", "qwen-plus")

    logger.info("初始化流式 LLM: model=%s", model)

    return ChatOpenAI(
        model=model,
        api_key=api_key,
        base_url="https://dashscope.aliyuncs.com/compatible-mode/v1",
        temperature=temperature,
        max_tokens=max_tokens,
        streaming=True,
    )
