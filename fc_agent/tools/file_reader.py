import os
from pathlib import Path
from typing import Any, Optional

from fc_agent.tools.base import BaseTool, ToolResult


class FileReaderTool(BaseTool):
    name = "read_file"
    description = "读取指定文件的内容。只能读取允许目录下的文件，禁止访问允许目录之外的文件。"
    parameters = {
        "type": "object",
        "properties": {
            "file_path": {
                "type": "string",
                "description": "要读取的文件路径（相对于允许的根目录）",
            },
            "encoding": {
                "type": "string",
                "description": "文件编码，默认 utf-8",
                "default": "utf-8",
            },
        },
        "required": ["file_path"],
    }

    def __init__(self, allowed_root: Optional[str] = None):
        if allowed_root is None:
            allowed_root = os.getcwd()
        self.allowed_root = Path(allowed_root).resolve()

    def execute(self, **kwargs) -> ToolResult:
        try:
            file_path = kwargs.get("file_path")
            encoding = kwargs.get("encoding", "utf-8")

            if not isinstance(file_path, str):
                return ToolResult(
                    success=False,
                    error_type="InvalidInputType",
                    error_message=f"文件路径必须是字符串类型，实际类型: {type(file_path).__name__}",
                )

            if not file_path.strip():
                return ToolResult(
                    success=False,
                    error_type="EmptyPath",
                    error_message="文件路径不能为空",
                )

            try:
                requested_path = Path(file_path)
                if requested_path.is_absolute():
                    resolved_path = requested_path.resolve()
                else:
                    resolved_path = (self.allowed_root / requested_path).resolve()
            except Exception as e:
                return ToolResult(
                    success=False,
                    error_type="PathResolutionError",
                    error_message=f"无法解析文件路径: {str(e)}",
                )

            try:
                resolved_path.relative_to(self.allowed_root)
            except ValueError:
                return ToolResult(
                    success=False,
                    error_type="PathTraversal",
                    error_message=f"访问被拒绝：路径 '{file_path}' 超出允许的根目录 '{self.allowed_root}'",
                )

            if not resolved_path.exists():
                return ToolResult(
                    success=False,
                    error_type="FileNotFound",
                    error_message=f"文件不存在: {resolved_path}",
                )

            if not resolved_path.is_file():
                return ToolResult(
                    success=False,
                    error_type="NotAFile",
                    error_message=f"路径不是文件: {resolved_path}",
                )

            try:
                with open(resolved_path, "r", encoding=encoding) as f:
                    content = f.read()
                return ToolResult(success=True, data=content)
            except UnicodeDecodeError:
                return ToolResult(
                    success=False,
                    error_type="EncodingError",
                    error_message=f"文件编码错误，无法使用指定编码 '{encoding}' 读取文件",
                )
            except PermissionError:
                return ToolResult(
                    success=False,
                    error_type="PermissionDenied",
                    error_message=f"没有权限读取文件: {resolved_path}",
                )
            except Exception as e:
                return ToolResult(
                    success=False,
                    error_type="ReadError",
                    error_message=f"读取文件时发生错误: {str(e)}",
                )

        except Exception as e:
            return ToolResult(
                success=False,
                error_type="UnexpectedError",
                error_message=f"执行文件读取工具时发生意外错误: {str(e)}",
            )
