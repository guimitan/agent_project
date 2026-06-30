"""
日志配置模块
提供统一的日志记录器，支持控制台输出和文件持久化。
"""

import logging
import os
import sys
from datetime import datetime


def setup_logger(
    name: str = "ATP_Agent",
    level: str | None = None,
    log_dir: str = "./logs",
) -> logging.Logger:
    """
    初始化日志记录器。

    Args:
        name: 日志记录器名称
        level: 日志级别 (DEBUG/INFO/WARNING/ERROR)，默认从环境变量 LOG_LEVEL 读取
        log_dir: 日志文件存放目录

    Returns:
        配置好的 Logger 实例
    """
    if level is None:
        level = os.getenv("LOG_LEVEL", "INFO")

    logger = logging.getLogger(name)
    logger.setLevel(getattr(logging, level.upper(), logging.INFO))

    # 避免重复添加 handler
    if logger.handlers:
        return logger

    # ── 日志格式 ──
    formatter = logging.Formatter(
        fmt="%(asctime)s | %(levelname)-8s | %(name)s | %(funcName)s:%(lineno)d | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    # ── 控制台输出 ──
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setFormatter(formatter)
    logger.addHandler(console_handler)

    # ── 文件输出 ──
    try:
        os.makedirs(log_dir, exist_ok=True)
        log_filename = os.path.join(
            log_dir, f"agent_{datetime.now().strftime('%Y%m%d')}.log"
        )
        file_handler = logging.FileHandler(log_filename, encoding="utf-8")
        file_handler.setFormatter(formatter)
        logger.addHandler(file_handler)
    except OSError as e:
        # 文件日志创建失败不应阻塞程序运行
        logger.warning("无法创建日志文件: %s", e)

    return logger


# 模块级 logger，可直接导入使用
logger = setup_logger()
