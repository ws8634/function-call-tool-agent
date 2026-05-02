import pytest

from tool_executor import ToolExecutor
from tools.arithmetic import ArithmeticTool
from tools.search import SearchTool
from trace import Tracer


class TestToolExecutor:
    
    def setup_method(self):
        self.tracer = Tracer()
        self.executor = ToolExecutor(tracer=self.tracer)
        self.executor.register_tools([
            ArithmeticTool(),
            SearchTool()
        ])
    
    def test_get_tool_names(self):
        names = self.executor.get_tool_names()
        assert "calculate" in names
        assert "search" in names
    
    def test_has_tool(self):
        assert self.executor.has_tool("calculate")
        assert self.executor.has_tool("search")
        assert not self.executor.has_tool("nonexistent")
    
    def test_execute_valid_tool_call(self):
        result = self.executor.execute_tool_call(
            tool_name="calculate",
            arguments={"expression": "2 + 3"}
        )
        assert result["status"] == "success"
        assert result["result"] == 5
        
        entries = self.tracer.get_entries()
        assert len(entries) == 1
        assert entries[0].function_name == "calculate"
        assert entries[0].status.value == "success"
    
    def test_execute_with_json_string_arguments(self):
        import json
        result = self.executor.execute_tool_call(
            tool_name="calculate",
            arguments=json.dumps({"expression": "10 * 5"})
        )
        assert result["status"] == "success"
        assert result["result"] == 50
    
    def test_execute_unknown_tool(self):
        result = self.executor.execute_tool_call(
            tool_name="unknown_tool",
            arguments={"param": "value"}
        )
        assert result["status"] == "failure"
        assert result["error_type"] == "unknown_tool"
        
        entries = self.tracer.get_entries()
        assert len(entries) == 1
        assert entries[0].error_type == "unknown_tool"
    
    def test_execute_invalid_json_arguments(self):
        result = self.executor.execute_tool_call(
            tool_name="calculate",
            arguments="{invalid json"
        )
        assert result["status"] == "failure"
        assert result["error_type"] == "invalid_json"
        
        entries = self.tracer.get_entries()
        assert len(entries) == 1
        assert entries[0].error_type == "invalid_json"
    
    def test_execute_tool_failure(self):
        result = self.executor.execute_tool_call(
            tool_name="calculate",
            arguments={"expression": "10 / 0"}
        )
        assert result["status"] == "failure"
        assert "division by zero" in result.get("error_message", "").lower() or result.get("error_type") == "division_by_zero"
        
        entries = self.tracer.get_entries()
        assert len(entries) == 1
        assert entries[0].status.value == "failure"
    
    def test_execute_tool_calls_batch(self):
        tool_calls = [
            {"name": "calculate", "arguments": {"expression": "1 + 1"}, "id": "call_1"},
            {"name": "search", "arguments": {"query": "python"}, "id": "call_2"}
        ]
        results = self.executor.execute_tool_calls(tool_calls)
        
        assert len(results) == 2
        assert results[0]["tool_call_id"] == "call_1"
        assert results[1]["tool_call_id"] == "call_2"
        assert results[0]["status"] == "success"
        assert results[1]["status"] == "success"
    
    def test_get_tools_schema(self):
        schema = self.executor.get_tools_schema()
        assert len(schema) == 2
        for tool_schema in schema:
            assert "type" in tool_schema
            assert tool_schema["type"] == "function"
            assert "function" in tool_schema
