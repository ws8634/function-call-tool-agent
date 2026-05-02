import os
import tempfile
import unittest
from pathlib import Path

from fc_agent.tools import ArithmeticTool, FileReaderTool, PlaceholderSearchTool
from fc_agent.tools.base import ToolResult


class TestArithmeticTool(unittest.TestCase):
    def setUp(self):
        self.tool = ArithmeticTool()

    def test_valid_addition(self):
        result = self.tool.execute(expression="2 + 3")
        self.assertTrue(result.success)
        self.assertEqual(result.data, 5)

    def test_valid_multiplication(self):
        result = self.tool.execute(expression="10 * 5")
        self.assertTrue(result.success)
        self.assertEqual(result.data, 50)

    def test_valid_division(self):
        result = self.tool.execute(expression="100 / 4")
        self.assertTrue(result.success)
        self.assertEqual(result.data, 25.0)

    def test_illegal_character(self):
        result = self.tool.execute(expression="2 + abc")
        self.assertFalse(result.success)
        self.assertEqual(result.error_type, "IllegalCharacter")
        self.assertIn("非法字符", result.error_message or "")

    def test_expression_too_long(self):
        long_expr = "1+" * 50 + "1"
        result = self.tool.execute(expression=long_expr)
        self.assertFalse(result.success)
        self.assertEqual(result.error_type, "ExpressionTooLong")

    def test_division_by_zero(self):
        result = self.tool.execute(expression="10 / 0")
        self.assertFalse(result.success)
        self.assertEqual(result.error_type, "DivisionByZero")

    def test_invalid_expression_no_digits(self):
        result = self.tool.execute(expression="+++")
        self.assertFalse(result.success)
        self.assertEqual(result.error_type, "InvalidExpression")

    def test_consecutive_operators(self):
        result = self.tool.execute(expression="2 ++ 3")
        self.assertFalse(result.success)
        self.assertEqual(result.error_type, "InvalidExpression")

    def test_non_string_input(self):
        result = self.tool.execute(expression=123)
        self.assertFalse(result.success)
        self.assertEqual(result.error_type, "InvalidInputType")


class TestFileReaderTool(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.mkdtemp()
        self.tool = FileReaderTool(allowed_root=self.temp_dir)

        self.test_file = Path(self.temp_dir) / "test.txt"
        self.test_file.write_text("Hello, World!", encoding="utf-8")

        self.subdir = Path(self.temp_dir) / "subdir"
        self.subdir.mkdir()
        self.subdir_file = self.subdir / "nested.txt"
        self.subdir_file.write_text("Nested content", encoding="utf-8")

    def tearDown(self):
        import shutil
        shutil.rmtree(self.temp_dir)

    def test_read_valid_file(self):
        result = self.tool.execute(file_path="test.txt")
        self.assertTrue(result.success)
        self.assertEqual(result.data, "Hello, World!")

    def test_read_nested_file(self):
        result = self.tool.execute(file_path="subdir/nested.txt")
        self.assertTrue(result.success)
        self.assertEqual(result.data, "Nested content")

    def test_path_traversal_attack(self):
        result = self.tool.execute(file_path="../../../etc/passwd")
        self.assertFalse(result.success)
        self.assertEqual(result.error_type, "PathTraversal")
        self.assertIn("超出允许的根目录", result.error_message or "")

    def test_path_traversal_with_dotdot(self):
        result = self.tool.execute(file_path="../outside.txt")
        self.assertFalse(result.success)
        self.assertEqual(result.error_type, "PathTraversal")

    def test_file_not_found(self):
        result = self.tool.execute(file_path="nonexistent.txt")
        self.assertFalse(result.success)
        self.assertEqual(result.error_type, "FileNotFound")

    def test_empty_path(self):
        result = self.tool.execute(file_path="   ")
        self.assertFalse(result.success)
        self.assertEqual(result.error_type, "EmptyPath")

    def test_non_string_path(self):
        result = self.tool.execute(file_path=123)
        self.assertFalse(result.success)
        self.assertEqual(result.error_type, "InvalidInputType")

    def test_absolute_path_outside_root(self):
        outside_file = "/etc/passwd"
        result = self.tool.execute(file_path=outside_file)
        self.assertFalse(result.success)


class TestPlaceholderSearchTool(unittest.TestCase):
    def setUp(self):
        self.tool = PlaceholderSearchTool()

    def test_valid_query_weather(self):
        result = self.tool.execute(query="今天天气怎么样")
        self.assertTrue(result.success)
        self.assertIsInstance(result.data, dict)
        self.assertIn("天气", result.data.get("result", ""))

    def test_valid_query_python(self):
        result = self.tool.execute(query="Python 是什么")
        self.assertTrue(result.success)
        self.assertIn("Python", result.data.get("result", ""))

    def test_empty_query_after_trim(self):
        result = self.tool.execute(query="   ")
        self.assertFalse(result.success)
        self.assertEqual(result.error_type, "EmptyQuery")
        self.assertIn("不能为空", result.error_message or "")

    def test_whitespace_query(self):
        result = self.tool.execute(query="\t\n  \n\t")
        self.assertFalse(result.success)
        self.assertEqual(result.error_type, "EmptyQuery")

    def test_non_string_query(self):
        result = self.tool.execute(query=123)
        self.assertFalse(result.success)
        self.assertEqual(result.error_type, "InvalidInputType")

    def test_unknown_query_returns_success_with_message(self):
        result = self.tool.execute(query="xyz123_unknown")
        self.assertTrue(result.success)
        self.assertIn("未找到", result.data.get("result", ""))


if __name__ == "__main__":
    unittest.main()
