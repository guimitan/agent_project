"""
项目配置模块
从环境变量加载所有配置项，提供统一的配置入口。
"""

import os
from dotenv import load_dotenv

# 加载 .env 文件（如果存在）
load_dotenv()


class Settings:
    """项目全局配置"""

    # ── LLM 配置 ──
    DASHSCOPE_API_KEY: str = os.getenv("DASHSCOPE_API_KEY", "")
    LLM_MODEL: str = os.getenv("LLM_MODEL", "qwen-plus")
    LLM_TEMPERATURE: float = float(os.getenv("LLM_TEMPERATURE", "0.3"))
    LLM_MAX_TOKENS: int = int(os.getenv("LLM_MAX_TOKENS", "4096"))

    # ── Tavily 搜索配置 ──
    TAVILY_API_KEY: str = os.getenv("TAVILY_API_KEY", "")

    # ── Agent 配置 ──
    MAX_ITERATIONS: int = int(os.getenv("MAX_ITERATIONS", "3"))
    # 每次迭代允许的最大工具调用次数
    MAX_TOOL_CALLS_PER_STEP: int = int(os.getenv("MAX_TOOL_CALLS_PER_STEP", "5"))

    # ── 数据库配置 ──
    DB_PATH: str = os.getenv("DB_PATH", "./data/agent_tasks.db")

    # ── 日志配置 ──
    LOG_LEVEL: str = os.getenv("LOG_LEVEL", "INFO")

    # ── 代码执行器配置 ──
    CODE_EXEC_TIMEOUT: int = int(os.getenv("CODE_EXEC_TIMEOUT", "30"))

    @classmethod
    def validate(cls) -> None:
        """
        验证必要的配置项是否已设置。

        Raises:
            ValueError: 如果必要配置项缺失
        """
        missing = []
        if not cls.DASHSCOPE_API_KEY:
            missing.append("DASHSCOPE_API_KEY")
        if not cls.TAVILY_API_KEY:
            missing.append("TAVILY_API_KEY（搜索功能将不可用）")

        if missing:
            print(f"⚠️ 警告: 以下配置项未设置: {', '.join(missing)}")
            print("  请复制 .env.example 为 .env 并填入你的 API Key")


# 单例配置对象
settings = Settings()
