"""
Function Call Tool Agent - A toolkit for AI model tool calling.
"""

__version__ = "0.1.0"

from fc_agent.agent import (
    AgentRunResult,
    FunctionCallAgent,
    ToolCallStatus,
    ToolCallTrace,
)
from fc_agent.models import (
    BaseModel,
    ChatMessage,
    FunctionCall,
    MessageRole,
    ModelResponse,
    RealModel,
    StubModel,
)
from fc_agent.tools import (
    ArithmeticTool,
    BaseTool,
    FileReaderTool,
    PlaceholderSearchTool,
    ToolResult,
)

__all__ = [
    "AgentRunResult",
    "ArithmeticTool",
    "BaseModel",
    "BaseTool",
    "ChatMessage",
    "FileReaderTool",
    "FunctionCall",
    "FunctionCallAgent",
    "MessageRole",
    "ModelResponse",
    "PlaceholderSearchTool",
    "RealModel",
    "StubModel",
    "ToolCallStatus",
    "ToolCallTrace",
    "ToolResult",
    "__version__",
]
