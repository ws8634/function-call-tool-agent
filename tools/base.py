from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, Optional


class ToolStatus(Enum):
    SUCCESS = "success"
    FAILURE = "failure"


@dataclass
class ToolResult:
    status: ToolStatus
    data: Any = None
    error_message: Optional[str] = None
    error_type: Optional[str] = None

    def is_success(self) -> bool:
        return self.status == ToolStatus.SUCCESS

    def to_response(self) -> Dict[str, Any]:
        if self.is_success():
            return {
                "status": "success",
                "result": self.data
            }
        else:
            return {
                "status": "failure",
                "error": {
                    "message": self.error_message or "Unknown error",
                    "type": self.error_type or "error"
                }
            }


@dataclass
class ToolError(Exception):
    message: str
    error_type: str = "error"
    context: Dict[str, Any] = field(default_factory=dict)

    def to_result(self) -> ToolResult:
        return ToolResult(
            status=ToolStatus.FAILURE,
            error_message=self.message,
            error_type=self.error_type
        )


class BaseTool(ABC):
    name: str
    description: str
    parameters: Dict[str, Any]

    @abstractmethod
    def execute(self, **kwargs) -> ToolResult:
        pass

    def safe_execute(self, **kwargs) -> ToolResult:
        try:
            return self.execute(**kwargs)
        except ToolError as e:
            return e.to_result()
        except Exception as e:
            return ToolResult(
                status=ToolStatus.FAILURE,
                error_message=f"Unhandled exception: {str(e)}",
                error_type="unhandled_exception"
            )

    def get_schema(self) -> Dict[str, Any]:
        return {
            "type": "function",
            "function": {
                "name": self.name,
                "description": self.description,
                "parameters": self.parameters
            }
        }
