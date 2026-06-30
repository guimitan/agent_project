"""
Agent 基类模块
提供所有 Agent 共用的基础能力：LLM 调用、JSON 解析、错误处理。
"""

import json
import re
from typing import Any
from langchain_core.messages import HumanMessage, SystemMessage, AIMessage
from langchain_openai import ChatOpenAI
from utils.logger import logger


class AgentBase:
    """
    Agent 基类。

    所有具体 Agent 继承此类，获得:
    - 统一的 LLM 调用接口
    - JSON 响应解析
    - 异常处理和重试逻辑
    """

    def __init__(self, llm: ChatOpenAI, name: str = "BaseAgent"):
        """
        Args:
            llm: ChatOpenAI 实例
            name: Agent 名称（用于日志）
        """
        self.llm = llm
        self.name = name

    def call_llm(
        self,
        system_prompt: str,
        user_message: str,
        temperature: float | None = None,
    ) -> str:
        """
        调用 LLM 并返回文本响应。

        Args:
            system_prompt: 系统提示词（定义 Agent 角色和行为）
            user_message: 用户消息（具体任务内容）
            temperature: 可选，覆盖默认温度

        Returns:
            LLM 响应文本

        Raises:
            RuntimeError: LLM 调用失败
        """
        messages = [
            SystemMessage(content=system_prompt),
            HumanMessage(content=user_message),
        ]

        logger.info("[%s] 调用 LLM，prompt 长度: system=%d, user=%d",
                     self.name, len(system_prompt), len(user_message))

        try:
            if temperature is not None and hasattr(self.llm, 'temperature'):
                # 临时修改 temperature（如果有必要）
                original_temp = self.llm.temperature
                self.llm.temperature = temperature
                response = self.llm.invoke(messages)
                self.llm.temperature = original_temp
            else:
                response = self.llm.invoke(messages)

            content = response.content.strip()
            logger.info("[%s] LLM 响应长度: %d 字符", self.name, len(content))
            return content

        except Exception as e:
            error_msg = f"[{self.name}] LLM 调用失败: {str(e)}"
            logger.error(error_msg, exc_info=True)
            raise RuntimeError(error_msg) from e

    def call_llm_with_retry(
        self,
        system_prompt: str,
        user_message: str,
        max_retries: int = 2,
    ) -> str:
        """
        带重试的 LLM 调用。

        Args:
            system_prompt: 系统提示词
            user_message: 用户消息
            max_retries: 最大重试次数

        Returns:
            LLM 响应文本
        """
        last_error = None
        for attempt in range(max_retries + 1):
            try:
                return self.call_llm(system_prompt, user_message)
            except Exception as e:
                last_error = e
                if attempt < max_retries:
                    logger.warning(
                        "[%s] 第 %d/%d 次尝试失败，等待重试...",
                        self.name, attempt + 1, max_retries,
                    )
                else:
                    logger.error("[%s] 所有重试均已失败", self.name)

        raise RuntimeError(
            f"[{self.name}] LLM 调用失败（已重试 {max_retries} 次）: {last_error}"
        )

    @staticmethod
    def extract_json(text: str) -> dict[str, Any]:
        """
        从 LLM 文本响应中提取 JSON 对象。

        处理 LLM 可能包裹的 Markdown 代码块 (```json ... ```)。

        Args:
            text: LLM 原始响应文本

        Returns:
            解析后的字典

        Raises:
            ValueError: JSON 解析失败
        """
        # 尝试多种 JSON 提取策略
        strategies = [
            # 策略1: 提取 ```json ... ``` 代码块
            lambda t: re.search(r"```json\s*([\s\S]*?)\s*```", t),
            # 策略2: 提取 ``` ... ``` 代码块
            lambda t: re.search(r"```\s*([\s\S]*?)\s*```", t),
            # 策略3: 提取 { ... } 对象
            lambda t: re.search(r"\{[\s\S]*\}", t),
        ]

        json_str = None
        for strategy in strategies:
            match = strategy(text)
            if match:
                json_str = match.group(1) if strategy != strategies[2] else match.group(0)
                break

        if json_str is None:
            raise ValueError(f"无法从响应中提取 JSON: {text[:200]}...")

        try:
            return json.loads(json_str.strip())
        except json.JSONDecodeError as e:
            # 尝试修复常见问题：尾部逗号、单引号等
            logger.warning("JSON 解析失败，尝试修复: %s", str(e))
            cleaned = re.sub(r",\s*}", "}", json_str)
            cleaned = re.sub(r",\s*]", "]", cleaned)
            try:
                return json.loads(cleaned)
            except json.JSONDecodeError:
                raise ValueError(f"JSON 解析失败（已尝试修复）: {json_str[:200]}...")

    @staticmethod
    def extract_list(text: str) -> list[Any]:
        """
        从 LLM 文本响应中提取 JSON 数组。

        Args:
            text: LLM 原始响应文本

        Returns:
            解析后的列表

        Raises:
            ValueError: JSON 解析失败
        """
        strategies = [
            lambda t: re.search(r"```json\s*([\s\S]*?)\s*```", t),
            lambda t: re.search(r"```\s*([\s\S]*?)\s*```", t),
            lambda t: re.search(r"\[[\s\S]*\]", t),
        ]

        json_str = None
        for strategy in strategies:
            match = strategy(text)
            if match:
                json_str = match.group(1) if strategy != strategies[2] else match.group(0)
                break

        if json_str is None:
            raise ValueError(f"无法从响应中提取 JSON 数组: {text[:200]}...")

        try:
            return json.loads(json_str.strip())
        except json.JSONDecodeError:
            cleaned = re.sub(r",\s*]", "]", json_str)
            return json.loads(cleaned)
