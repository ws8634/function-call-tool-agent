import os
import tempfile
from pathlib import Path

import pytest

from tools.arithmetic import ArithmeticTool
from tools.file import FileReadTool, FileWriteTool
from tools.search import SearchTool
from tools.base import ToolStatus, ToolError


class TestArithmeticTool:
    
    def setup_method(self):
        self.tool = ArithmeticTool()
    
    def test_basic_addition(self):
        result = self.tool.safe_execute(expression="2 + 3")
        assert result.is_success()
        assert result.data == 5
    
    def test_operator_precedence(self):
        result = self.tool.safe_execute(expression="2 + 3 * 4")
        assert result.is_success()
        assert result.data == 14
    
    def test_parentheses(self):
        result = self.tool.safe_execute(expression="(2 + 3) * 4")
        assert result.is_success()
        assert result.data == 20
    
    def test_division_by_zero(self):
        result = self.tool.safe_execute(expression="10 / 0")
        assert not result.is_success()
        assert result.error_type == "division_by_zero"
    
    def test_invalid_character(self):
        result = self.tool.safe_execute(expression="2 + abc")
        assert not result.is_success()
        assert result.error_type == "invalid_character"
    
    def test_expression_too_long(self):
        long_expr = "1 + " * 20 + "1"
        result = self.tool.safe_execute(expression=long_expr)
        assert not result.is_success()
    
    def test_syntax_error(self):
        result = self.tool.safe_execute(expression="2 + + 3")
        assert not result.is_success()
    
    def test_unhandled_exception_caught(self):
        result = self.tool.safe_execute(expression=None)
        assert not result.is_success()
        assert result.error_type == "missing_parameter"


class TestSearchTool:
    
    def setup_method(self):
        self.tool = SearchTool()
    
    def test_valid_query(self):
        result = self.tool.safe_execute(query="python")
        assert result.is_success()
        assert result.data["query"] == "python"
        assert len(result.data["results"]) > 0
    
    def test_query_trimmed(self):
        result = self.tool.safe_execute(query="  python  ")
        assert result.is_success()
        assert result.data["query"] == "python"
    
    def test_empty_query(self):
        result = self.tool.safe_execute(query="")
        assert not result.is_success()
        assert result.error_type == "empty_query"
    
    def test_whitespace_only_query(self):
        result = self.tool.safe_execute(query="   ")
        assert not result.is_success()
        assert result.error_type == "empty_query"
    
    def test_none_query(self):
        result = self.tool.safe_execute(query=None)
        assert not result.is_success()
        assert result.error_type == "missing_parameter"
    
    def test_non_string_query(self):
        result = self.tool.safe_execute(query=123)
        assert not result.is_success()
        assert result.error_type == "invalid_type"


class TestFileTools:
    
    def setup_method(self):
        self.temp_dir = tempfile.mkdtemp()
        self.original_root = None
        import config
        self.original_root = config.Config.FILE_TOOLS_ROOT
        config.Config.FILE_TOOLS_ROOT = self.temp_dir
        
        self.read_tool = FileReadTool()
        self.write_tool = FileWriteTool()
    
    def teardown_method(self):
        import config
        if self.original_root:
            config.Config.FILE_TOOLS_ROOT = self.original_root
        import shutil
        shutil.rmtree(self.temp_dir, ignore_errors=True)
    
    def test_write_and_read_file(self):
        test_file = "test_output.txt"
        test_content = "Hello, World!\n这是中文测试。"
        
        write_result = self.write_tool.safe_execute(
            filepath=test_file,
            content=test_content
        )
        assert write_result.is_success()
        assert write_result.data["mode"] == "overwrite"
        
        read_result = self.read_tool.safe_execute(filepath=test_file)
        assert read_result.is_success()
        assert read_result.data["content"] == test_content
    
    def test_write_subdirectory(self):
        test_file = "subdir/test_file.txt"
        test_content = "Nested file content"
        
        write_result = self.write_tool.safe_execute(
            filepath=test_file,
            content=test_content
        )
        assert write_result.is_success()
        
        read_result = self.read_tool.safe_execute(filepath=test_file)
        assert read_result.is_success()
        assert read_result.data["content"] == test_content
    
    def test_append_mode(self):
        test_file = "append_test.txt"
        
        result1 = self.write_tool.safe_execute(
            filepath=test_file,
            content="Line 1\n",
            append=False
        )
        assert result1.is_success()
        
        result2 = self.write_tool.safe_execute(
            filepath=test_file,
            content="Line 2\n",
            append=True
        )
        assert result2.is_success()
        
        read_result = self.read_tool.safe_execute(filepath=test_file)
        assert read_result.is_success()
        assert read_result.data["content"] == "Line 1\nLine 2\n"
    
    def test_read_nonexistent_file(self):
        result = self.read_tool.safe_execute(filepath="nonexistent.txt")
        assert not result.is_success()
        assert result.error_type == "file_not_found"
    
    def test_write_escape_root_using_dotdot(self):
        malicious_path = "../outside_root.txt"
        result = self.write_tool.safe_execute(
            filepath=malicious_path,
            content="malicious content"
        )
        assert not result.is_success()
        assert result.error_type == "path_outside_root"
    
    def test_write_escape_root_using_absolute(self):
        malicious_path = "/etc/passwd"
        result = self.write_tool.safe_execute(
            filepath=malicious_path,
            content="malicious content"
        )
        assert not result.is_success()
        assert result.error_type == "path_outside_root"
    
    def test_read_escape_root(self):
        malicious_path = "../secret.txt"
        result = self.read_tool.safe_execute(filepath=malicious_path)
        assert not result.is_success()
        assert result.error_type == "path_outside_root"
    
    def test_write_missing_content(self):
        result = self.write_tool.safe_execute(filepath="test.txt")
        assert not result.is_success()
        assert result.error_type == "missing_parameter"
    
    def test_write_non_string_content(self):
        result = self.write_tool.safe_execute(filepath="test.txt", content=12345)
        assert not result.is_success()
        assert result.error_type == "invalid_type"
