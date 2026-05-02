import os
from pathlib import Path, PurePath
from typing import Any, Dict, Optional

from .base import BaseTool, ToolResult, ToolError, ToolStatus
from config import Config


class FileToolBase(BaseTool):
    
    def _resolve_and_validate_path(self, filepath: str) -> Path:
        if not isinstance(filepath, str):
            raise ToolError(
                message="File path must be a string",
                error_type="invalid_type"
            )
        
        root = Config.get_file_root()
        root_path = Path(root).resolve()
        
        raw_path = Path(filepath)
        
        if raw_path.is_absolute():
            target_path = raw_path.resolve()
        else:
            target_path = (root_path / raw_path).resolve()
        
        try:
            target_path.relative_to(root_path)
        except ValueError:
            raise ToolError(
                message=f"Access denied: Path '{filepath}' resolves outside root directory",
                error_type="path_outside_root"
            )
        
        return target_path


class FileReadTool(FileToolBase):
    name = "read_file"
    description = "Read content from a file within the allowed root directory."
    
    parameters = {
        "type": "object",
        "properties": {
            "filepath": {
                "type": "string",
                "description": "Relative or absolute path to the file. Must be within the allowed root directory."
            },
            "encoding": {
                "type": "string",
                "description": "File encoding. Default is utf-8.",
                "default": "utf-8"
            }
        },
        "required": ["filepath"]
    }

    def execute(self, **kwargs) -> ToolResult:
        filepath = kwargs.get("filepath")
        encoding = kwargs.get("encoding", "utf-8")
        
        if filepath is None:
            raise ToolError(
                message="Missing required parameter: 'filepath'",
                error_type="missing_parameter"
            )
        
        target_path = self._resolve_and_validate_path(filepath)
        
        if not target_path.exists():
            raise ToolError(
                message=f"File not found: {filepath}",
                error_type="file_not_found"
            )
        
        if not target_path.is_file():
            raise ToolError(
                message=f"Path is not a file: {filepath}",
                error_type="not_a_file"
            )
        
        try:
            with open(target_path, "r", encoding=encoding) as f:
                content = f.read()
            return ToolResult(
                status=ToolStatus.SUCCESS,
                data={
                    "filepath": filepath,
                    "content": content
                }
            )
        except UnicodeDecodeError as e:
            raise ToolError(
                message=f"Failed to decode file with encoding '{encoding}': {str(e)}",
                error_type="decode_error"
            )
        except IOError as e:
            raise ToolError(
                message=f"Failed to read file: {str(e)}",
                error_type="io_error"
            )


class FileWriteTool(FileToolBase):
    name = "write_file"
    description = "Write content to a file within the allowed root directory. Creates parent directories if needed."
    
    parameters = {
        "type": "object",
        "properties": {
            "filepath": {
                "type": "string",
                "description": "Relative or absolute path to the file. Must be within the allowed root directory."
            },
            "content": {
                "type": "string",
                "description": "Content to write to the file."
            },
            "encoding": {
                "type": "string",
                "description": "File encoding. Default is utf-8.",
                "default": "utf-8"
            },
            "append": {
                "type": "boolean",
                "description": "If True, append to file instead of overwriting. Default is False.",
                "default": False
            }
        },
        "required": ["filepath", "content"]
    }

    def execute(self, **kwargs) -> ToolResult:
        filepath = kwargs.get("filepath")
        content = kwargs.get("content")
        encoding = kwargs.get("encoding", "utf-8")
        append = kwargs.get("append", False)
        
        if filepath is None:
            raise ToolError(
                message="Missing required parameter: 'filepath'",
                error_type="missing_parameter"
            )
        
        if content is None:
            raise ToolError(
                message="Missing required parameter: 'content'",
                error_type="missing_parameter"
            )
        
        if not isinstance(content, str):
            raise ToolError(
                message="Content must be a string",
                error_type="invalid_type"
            )
        
        target_path = self._resolve_and_validate_path(filepath)
        
        mode = "a" if append else "w"
        
        try:
            target_path.parent.mkdir(parents=True, exist_ok=True)
            
            with open(target_path, mode, encoding=encoding) as f:
                f.write(content)
            
            return ToolResult(
                status=ToolStatus.SUCCESS,
                data={
                    "filepath": filepath,
                    "bytes_written": len(content.encode(encoding)),
                    "mode": "append" if append else "overwrite"
                }
            )
        except IOError as e:
            raise ToolError(
                message=f"Failed to write file: {str(e)}",
                error_type="io_error"
            )
