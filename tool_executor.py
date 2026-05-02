import json
from typing import Any, Dict, List, Optional

from tools.base import BaseTool, ToolResult, ToolStatus
from trace import Tracer, TraceEntry


class ToolExecutor:
    def __init__(self, tracer: Optional[Tracer] = None):
        self._tools: Dict[str, BaseTool] = {}
        self._tracer = tracer or Tracer()

    def register_tool(self, tool: BaseTool) -> None:
        self._tools[tool.name] = tool

    def register_tools(self, tools: List[BaseTool]) -> None:
        for tool in tools:
            self.register_tool(tool)

    def get_tool_names(self) -> List[str]:
        return list(self._tools.keys())

    def get_tools_schema(self) -> List[Dict[str, Any]]:
        return [tool.get_schema() for tool in self._tools.values()]

    def has_tool(self, name: str) -> bool:
        return name in self._tools

    def _parse_arguments(self, tool_name: str, arguments_raw: Any) -> Dict[str, Any]:
        if isinstance(arguments_raw, str):
            try:
                return json.loads(arguments_raw)
            except json.JSONDecodeError as e:
                self._tracer.record_invalid_json(arguments_raw, tool_name)
                raise ValueError(f"Invalid JSON arguments: {str(e)}")
        elif isinstance(arguments_raw, dict):
            return arguments_raw
        else:
            self._tracer.record_failure(
                tool_name,
                {"raw_type": type(arguments_raw).__name__},
                f"Arguments must be dict or JSON string, got {type(arguments_raw).__name__}",
                "invalid_argument_type"
            )
            raise ValueError(f"Invalid argument type: {type(arguments_raw).__name__}")

    def execute_tool_call(self, tool_name: str, arguments: Any) -> Dict[str, Any]:
        if not self.has_tool(tool_name):
            entry = self._tracer.record_unknown_tool(tool_name, arguments if isinstance(arguments, dict) else {"raw": arguments})
            return entry.to_dict()

        tool = self._tools[tool_name]

        try:
            parsed_args = self._parse_arguments(tool_name, arguments)
        except ValueError:
            return self._tracer.get_entries()[-1].to_dict()

        result = tool.safe_execute(**parsed_args)

        if result.is_success():
            entry = self._tracer.record_success(tool_name, parsed_args, result.data)
        else:
            entry = self._tracer.record_failure(
                tool_name,
                parsed_args,
                result.error_message or "Unknown error",
                result.error_type or "error"
            )

        return entry.to_dict()

    def execute_tool_calls(self, tool_calls: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        results = []
        for call in tool_calls:
            tool_name = call.get("name", "unknown")
            arguments = call.get("arguments", {})
            tool_id = call.get("id")

            result = self.execute_tool_call(tool_name, arguments)
            if tool_id is not None:
                result["tool_call_id"] = tool_id
            results.append(result)

        return results

    def get_tracer(self) -> Tracer:
        return self._tracer
