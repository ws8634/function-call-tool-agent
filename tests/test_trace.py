import json

from trace import Tracer, TraceEntry, TraceStatus


class TestTracer:
    
    def setup_method(self):
        self.tracer = Tracer()
    
    def test_record_success(self):
        entry = self.tracer.record_success(
            function_name="test_func",
            arguments={"param": "value"},
            result={"data": "success"}
        )
        assert entry.function_name == "test_func"
        assert entry.arguments == {"param": "value"}
        assert entry.status == TraceStatus.SUCCESS
        assert entry.result == {"data": "success"}
        
        entries = self.tracer.get_entries()
        assert len(entries) == 1
        assert entries[0] == entry
    
    def test_record_failure(self):
        entry = self.tracer.record_failure(
            function_name="test_func",
            arguments={"param": "value"},
            error_message="Something went wrong",
            error_type="test_error"
        )
        assert entry.function_name == "test_func"
        assert entry.status == TraceStatus.FAILURE
        assert entry.error_message == "Something went wrong"
        assert entry.error_type == "test_error"
    
    def test_record_invalid_json(self):
        entry = self.tracer.record_invalid_json(
            raw_arguments="{bad json",
            function_name="test_func"
        )
        assert entry.function_name == "test_func"
        assert entry.status == TraceStatus.FAILURE
        assert entry.error_type == "invalid_json"
        assert entry.arguments == {"raw": "{bad json"}
    
    def test_record_unknown_tool(self):
        entry = self.tracer.record_unknown_tool(
            function_name="nonexistent",
            arguments={"param": "value"}
        )
        assert entry.function_name == "nonexistent"
        assert entry.status == TraceStatus.FAILURE
        assert entry.error_type == "unknown_tool"
    
    def test_record_max_rounds_reached(self):
        assert self.tracer.has_max_rounds_reached() is False
        self.tracer.record_max_rounds_reached()
        assert self.tracer.has_max_rounds_reached() is True
    
    def test_get_all_dicts(self):
        self.tracer.record_success("func1", {"a": 1}, "result1")
        self.tracer.record_failure("func2", {"b": 2}, "error2", "type2")
        
        dicts = self.tracer.get_all_dicts()
        assert len(dicts) == 2
        assert dicts[0]["function_name"] == "func1"
        assert dicts[0]["status"] == "success"
        assert dicts[1]["function_name"] == "func2"
        assert dicts[1]["status"] == "failure"
    
    def test_trace_entry_to_dict(self):
        entry = TraceEntry(
            function_name="test",
            arguments={"x": 1},
            status=TraceStatus.SUCCESS,
            result="ok"
        )
        d = entry.to_dict()
        assert d["function_name"] == "test"
        assert d["arguments"] == {"x": 1}
        assert d["status"] == "success"
        assert d["result"] == "ok"
    
    def test_trace_entry_format_for_stdout_success(self):
        entry = TraceEntry(
            function_name="calculate",
            arguments={"expression": "2 + 3"},
            status=TraceStatus.SUCCESS,
            result=5
        )
        formatted = entry.format_for_stdout()
        assert "[TOOL CALL]" in formatted
        assert "calculate" in formatted
        assert "2 + 3" in formatted
        assert "5" in formatted
    
    def test_trace_entry_format_for_stdout_failure(self):
        entry = TraceEntry(
            function_name="calculate",
            arguments={"expression": "10 / 0"},
            status=TraceStatus.FAILURE,
            error_message="Division by zero",
            error_type="math_error"
        )
        formatted = entry.format_for_stdout()
        assert "[TOOL ERROR]" in formatted
        assert "calculate" in formatted
        assert "Division by zero" in formatted
