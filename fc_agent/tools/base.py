import json
from abc import ABC, abstractmethod
from typing import Any, Dict, Optional


class ToolResult:
    def __init__(
        self,
        success: bool,
        data: Optional[Any] = None,
        error_type: Optional[str] = None,
        error_message: Optional[str] = None,
    ):
        self.success = success
        self.data = data
        self.error_type = error_type
        self.error_message = error_message

    def to_dict(self) -> Dict[str, Any]:
        result = {"success": self.success}
        if self.success:
            result["data"] = self.data
        else:
            result["error"] = {
                "type": self.error_type,
                "message": self.error_message,
            }
        return result

    def __repr__(self) -> str:
        return json.dumps(self.to_dict(), ensure_ascii=False, default=str)


class BaseTool(ABC):
    name: str
    description: str
    parameters: Dict[str, Any]

    @abstractmethod
    def execute(self, **kwargs) -> ToolResult:
        pass

    def get_schema(self) -> Dict[str, Any]:
        return {
            "type": "function",
            "function": {
                "name": self.name,
                "description": self.description,
                "parameters": self.parameters,
            },
        }
