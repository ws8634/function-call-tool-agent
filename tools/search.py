from typing import Any, Dict

from .base import BaseTool, ToolResult, ToolError, ToolStatus


class SearchTool(BaseTool):
    name = "search"
    description = "Search for information using a search query. Query cannot be empty or whitespace-only."
    
    parameters = {
        "type": "object",
        "properties": {
            "query": {
                "type": "string",
                "description": "Search query. Must not be empty or contain only whitespace."
            }
        },
        "required": ["query"]
    }
    
    _MOCK_RESULTS = {
        "python": [
            {"title": "Python Programming Language", "url": "https://www.python.org", "snippet": "Python is a high-level, interpreted programming language."},
            {"title": "Python Documentation", "url": "https://docs.python.org", "snippet": "Official Python documentation and tutorials."}
        ],
        "人工智能": [
            {"title": "人工智能基础", "url": "https://example.com/ai", "snippet": "人工智能是计算机科学的一个分支，致力于创建智能系统。"}
        ]
    }

    def _validate_query(self, query: Any) -> str:
        if query is None:
            raise ToolError(
                message="Query cannot be None",
                error_type="missing_parameter"
            )
        
        if not isinstance(query, str):
            raise ToolError(
                message="Query must be a string",
                error_type="invalid_type"
            )
        
        trimmed = query.strip()
        
        if not trimmed:
            raise ToolError(
                message="Query cannot be empty or whitespace-only after trim",
                error_type="empty_query"
            )
        
        return trimmed

    def execute(self, **kwargs) -> ToolResult:
        query = kwargs.get("query")
        
        if query is None:
            raise ToolError(
                message="Missing required parameter: 'query'",
                error_type="missing_parameter"
            )
        
        validated_query = self._validate_query(query)
        
        results = self._MOCK_RESULTS.get(validated_query.lower(), [])
        
        if not results:
            results = [
                {"title": f"Search results for: {validated_query}", "url": "https://example.com/search", "snippet": f"No specific results found for '{validated_query}'."}
            ]
        
        return ToolResult(
            status=ToolStatus.SUCCESS,
            data={
                "query": validated_query,
                "results": results,
                "count": len(results)
            }
        )
