"""
计算器工具
提供安全的数学表达式求值能力。
支持基本运算、常用数学函数，禁止危险操作。
"""

import math
import re
from langchain_core.tools import tool
from utils.logger import logger

# ── 安全白名单：eval 中可用的内置函数 ──
_SAFE_BUILTINS = {
    "abs": abs,
    "round": round,
    "min": min,
    "max": max,
    "sum": sum,
    "pow": pow,
    "int": int,
    "float": float,
    "str": str,
    "len": len,
    "range": range,
    "list": list,
    "tuple": tuple,
    "dict": dict,
    "enumerate": enumerate,
    "zip": zip,
    "map": map,
    "filter": filter,
    "sorted": sorted,
    "reversed": reversed,
    "True": True,
    "False": False,
    "None": None,
}

# ── math 模块中的安全函数 ──
_SAFE_MATH_FUNCS = {
    name: getattr(math, name)
    for name in dir(math)
    if not name.startswith("_") and callable(getattr(math, name))
}

# ── 允许的字符白名单（字母、数字、运算符、括号等） ──
_ALLOWED_PATTERN = re.compile(r"^[\w\s\+\-\*/%\(\)\[\]\{\},\.:=<>!&|^~@]+$")


def _validate_expression(expression: str) -> bool:
    """
    验证表达式是否安全。

    Args:
        expression: 数学表达式字符串

    Returns:
        是否通过安全检查
    """
    # 1. 长度检查
    if len(expression) > 1000:
        return False

    # 2. 禁止导入语句和执行语句
    dangerous_keywords = [
        "__", "import", "exec", "eval", "compile",
        "open", "write", "read", "system", "popen",
        "subprocess", "os.", "sys.", "shutil", "pathlib",
        "remove", "delete", "rmdir", "unlink",
    ]
    expr_lower = expression.lower()
    for keyword in dangerous_keywords:
        if keyword in expr_lower:
            return False

    # 3. 字符白名单检查
    if not _ALLOWED_PATTERN.match(expression):
        return False

    return True


@tool
def calculator(expression: str) -> str:
    """
    执行数学计算。支持基本运算(+、-、*、/、**、%)、常用数学函数(sqrt、sin、cos、log等)、
    以及 Python 内置函数(sum、abs、round等)。

    使用示例:
    - 简单计算: "2 + 3 * 4"
    - 百分比: "(150 - 120) / 120 * 100"
    - 数学函数: "sqrt(16) + log(100)"
    - 统计: "sum([10, 20, 30]) / 3"

    Args:
        expression: 数学表达式字符串

    Returns:
        计算结果字符串
    """
    logger.info("计算表达式: %s", expression[:100])

    # 安全检查
    if not _validate_expression(expression):
        error_msg = "❌ 计算器错误: 表达式包含不允许的操作"
        logger.warning("表达式未通过安全检查: %s", expression[:50])
        return error_msg

    try:
        # 在受限命名空间中执行
        safe_namespace = {**_SAFE_BUILTINS, **_SAFE_MATH_FUNCS}
        result = eval(expression, {"__builtins__": {}}, safe_namespace)

        # 格式化结果
        if isinstance(result, float):
            # 避免浮点数精度问题
            formatted = f"{result:.6f}".rstrip("0").rstrip(".")
        else:
            formatted = str(result)

        logger.info("计算结果: %s = %s", expression[:50], formatted)
        return f"📊 计算结果: {expression} = {formatted}"

    except SyntaxError as e:
        error_msg = f"❌ 语法错误: {str(e)}"
        logger.warning(error_msg)
        return error_msg
    except ZeroDivisionError:
        error_msg = "❌ 数学错误: 除数为零"
        logger.warning(error_msg)
        return error_msg
    except Exception as e:
        error_msg = f"❌ 计算错误: {str(e)}"
        logger.warning(error_msg)
        return error_msg
