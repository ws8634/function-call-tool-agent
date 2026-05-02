import json
import sys
from dataclasses import dataclass, asdict
from enum import Enum
from typing import Any, Dict, Optional, List


class TraceStatus(Enum):
    SUCCESS = "success"
    FAILURE = "failure"
    MAX_ROUNDS_REACHED = "max_rounds_reached"


@dataclass
class TraceEntry:
    function_name: str
    arguments: Dict[str, Any]
    status: TraceStatus
    result: Any = None
    error_message: Optional[str] = None
    error_type: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        d = {
            "function_name": self.function_name,
            "arguments": self.arguments,
            "status": self.status.value,
        }
        if self.result is not None:
            d["result"] = self.result
        if self.error_message is not None:
            d["error_message"] = self.error_message
        if self.error_type is not None:
            d["error_type"] = self.error_type
        return d

    def format_for_stdout(self) -> str:
        if self.status == TraceStatus.SUCCESS:
            return f"[TOOL CALL] {self.function_name}(args={json.dumps(self.arguments, ensure_ascii=False)}) -> {json.dumps(self.result, ensure_ascii=False) if self.result is not None else 'null'}"
        else:
            err_msg = self.error_message or "Unknown error"
            return f"[TOOL ERROR] {self.function_name}(args={json.dumps(self.arguments, ensure_ascii=False)}) failed: {err_msg}"


class Tracer:
    def __init__(self):
        self._entries: List[TraceEntry] = []
        self._max_rounds_reached: bool = False

    def record_success(self, function_name: str, arguments: Dict[str, Any], result: Any) -> TraceEntry:
        entry = TraceEntry(
            function_name=function_name,
            arguments=arguments,
            status=TraceStatus.SUCCESS,
            result=result
        )
        self._entries.append(entry)
        return entry

    def record_failure(self, function_name: str, arguments: Dict[str, Any], error_message: str, error_type: str = "error") -> TraceEntry:
        entry = TraceEntry(
            function_name=function_name,
            arguments=arguments,
            status=TraceStatus.FAILURE,
            error_message=error_message,
            error_type=error_type
        )
        self._entries.append(entry)
        return entry

    def record_invalid_json(self, raw_arguments: str, function_name: str = "unknown") -> TraceEntry:
        entry = TraceEntry(
            function_name=function_name,
            arguments={"raw": raw_arguments},
            status=TraceStatus.FAILURE,
            error_message="Invalid JSON arguments",
            error_type="invalid_json"
        )
        self._entries.append(entry)
        return entry

    def record_unknown_tool(self, function_name: str, arguments: Dict[str, Any]) -> TraceEntry:
        entry = TraceEntry(
            function_name=function_name,
            arguments=arguments,
            status=TraceStatus.FAILURE,
            error_message=f"Unknown tool: {function_name}",
            error_type="unknown_tool"
        )
        self._entries.append(entry)
        return entry

    def record_max_rounds_reached(self):
        self._max_rounds_reached = True

    def get_entries(self) -> List[TraceEntry]:
        return self._entries.copy()

    def get_all_dicts(self) -> List[Dict[str, Any]]:
        return [e.to_dict() for e in self._entries]

    def has_max_rounds_reached(self) -> bool:
        return self._max_rounds_reached

    def print_stdout_format(self, file=sys.stdout):
        for entry in self._entries:
            print(entry.format_for_stdout(), file=file)
