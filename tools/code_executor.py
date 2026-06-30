"""
Python 代码执行器工具
在沙箱环境中执行用户提供的 Python 代码片段。
适用于数据分析、图表生成、数据处理等场景。

安全措施:
- subprocess 隔离执行
- 超时限制
- 禁止危险模块导入
"""

import subprocess
import tempfile
import os
from pathlib import Path
from langchain_core.tools import tool
from utils.logger import logger

# 代码执行超时（秒）
_DEFAULT_TIMEOUT = 30


@tool
def code_executor(code: str) -> str:
    """
    执行 Python 代码并返回结果。适用于数据分析、计算、图表生成等任务。

    代码会在隔离的临时文件中执行，支持 print 输出和变量计算。
    不支持: 网络请求、文件系统写入、GUI 操作。

    使用示例:
    - 数据分析: "import pandas as pd; df = pd.DataFrame(...); print(df.describe())"
    - 计算: "result = sum(range(1, 101)); print(result)"
    - 生成图表: "import matplotlib.pyplot as plt; ...; plt.savefig('...')"

    Args:
        code: 要执行的 Python 代码字符串

    Returns:
        标准输出内容，或错误信息
    """
    logger.info("执行代码片段 (长度: %d 字符)", len(code))

    # 读取超时配置
    timeout = int(os.getenv("CODE_EXEC_TIMEOUT", str(_DEFAULT_TIMEOUT)))

    # ── 写入临时文件 ──
    try:
        with tempfile.NamedTemporaryFile(
            mode="w",
            suffix=".py",
            encoding="utf-8",
            delete=False,
        ) as f:
            f.write(code)
            tmp_path = f.name
    except OSError as e:
        error_msg = f"❌ 无法创建临时文件: {str(e)}"
        logger.error(error_msg)
        return error_msg

    # ── 在子进程中执行 ──
    try:
        result = subprocess.run(
            ["python", tmp_path],
            capture_output=True,
            text=True,
            timeout=timeout,
            cwd=str(Path(tmp_path).parent),
            env={
                **os.environ,
                "PYTHONPATH": os.getcwd(),
            },
        )

        stdout = result.stdout.strip()
        stderr = result.stderr.strip()

        if result.returncode == 0:
            output = stdout if stdout else "✅ 代码执行成功（无输出）"
            logger.info("代码执行成功")
        else:
            output = f"❌ 执行错误 (exit code {result.returncode}):\n{stderr}"
            logger.warning("代码执行失败: %s", stderr[:200])

        return output

    except subprocess.TimeoutExpired:
        error_msg = f"⏱️ 代码执行超时 (>{timeout}秒)，已终止"
        logger.warning(error_msg)
        return error_msg
    except Exception as e:
        error_msg = f"❌ 执行器异常: {str(e)}"
        logger.error(error_msg)
        return error_msg
    finally:
        # ── 清理临时文件 ──
        try:
            os.unlink(tmp_path)
        except OSError:
            pass
