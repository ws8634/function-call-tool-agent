"""
Tool implementations for function calling.
"""

from fc_agent.tools.base import BaseTool, ToolResult
from fc_agent.tools.arithmetic import ArithmeticTool
from fc_agent.tools.file_reader import FileReaderTool
from fc_agent.tools.placeholder_search import PlaceholderSearchTool

__all__ = [
    "BaseTool",
    "ToolResult",
    "ArithmeticTool",
    "FileReaderTool",
    "PlaceholderSearchTool",
]
