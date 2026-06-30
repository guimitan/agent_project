"""
Calculator 工具测试 — 安全验证和计算正确性
"""

import pytest
from tools.calculator import calculator, _validate_expression


class TestCalculatorSafety:
    """测试计算器安全防护"""

    def test_block_double_underscore(self):
        """禁止 __ 双下划线（绕过内置）。"""
        assert not _validate_expression("().__class__.__bases__")

    def test_block_import(self):
        """禁止 import 语句。"""
        assert not _validate_expression("__import__('os')")
        assert not _validate_expression("import os")

    def test_block_exec_eval(self):
        """禁止 exec / eval。"""
        assert not _validate_expression("exec('print(1)')")
        assert not _validate_expression("eval('2+2')")

    def test_block_file_operations(self):
        """禁止文件操作。"""
        assert not _validate_expression("open('/etc/passwd')")

    def test_block_system_calls(self):
        """禁止系统调用。"""
        assert not _validate_expression("os.system('rm -rf /')")
        assert not _validate_expression("subprocess.run('ls')")

    def test_block_path_manipulation(self):
        """禁止路径操作。"""
        assert not _validate_expression("shutil.rmtree('/')")

    def test_length_limit(self):
        """超过 1000 字符的表达式被拒绝。"""
        assert not _validate_expression("1" * 1001)

    def test_allow_safe_math(self):
        """允许安全的数学表达式。"""
        assert _validate_expression("sqrt(16) + log(100)")
        assert _validate_expression("2 + 3 * 4")
        assert _validate_expression("sum([1, 2, 3])")


class TestCalculatorComputation:
    """测试计算器正确性"""

    def test_basic_arithmetic(self):
        """基本四则运算。"""
        result = calculator.invoke({"expression": "2 + 3 * 4"})
        assert "14" in result

    def test_sqrt(self):
        """平方根计算。"""
        result = calculator.invoke({"expression": "sqrt(16)"})
        assert "4" in result

    def test_percentage(self):
        """百分比计算。"""
        result = calculator.invoke({"expression": "(150 - 120) / 120 * 100"})
        assert "25" in result

    def test_division_by_zero(self):
        """除零错误处理。"""
        result = calculator.invoke({"expression": "1 / 0"})
        assert "除数为零" in result

    def test_syntax_error(self):
        """语法错误处理。"""
        result = calculator.invoke({"expression": "2 +"})
        assert "语法错误" in result

    def test_blocked_expression(self):
        """被禁止的表达式返回错误。"""
        result = calculator.invoke({"expression": "__import__('os')"})
        assert "不允许" in result
