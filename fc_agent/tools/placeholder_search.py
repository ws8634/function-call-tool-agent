from typing import Any

from fc_agent.tools.base import BaseTool, ToolResult


class PlaceholderSearchTool(BaseTool):
    name = "search"
    description = "占位检索工具，根据查询关键词返回预设的搜索结果。这是一个演示用的工具。"
    parameters = {
        "type": "object",
        "properties": {
            "query": {
                "type": "string",
                "description": "搜索查询关键词",
            }
        },
        "required": ["query"],
    }

    PREDEFINED_RESULTS = {
        "天气": "今天天气晴朗，温度 25°C，适合户外活动。",
        "时间": "当前时间是系统时间，请检查您的设备时钟。",
        "python": "Python 是一种高级编程语言，以其简洁的语法和强大的功能而闻名。",
        "ai": "人工智能 (AI) 是计算机科学的一个分支，致力于创建能够执行通常需要人类智能的任务的系统。",
    }

    def execute(self, **kwargs) -> ToolResult:
        try:
            query = kwargs.get("query")

            if not isinstance(query, str):
                return ToolResult(
                    success=False,
                    error_type="InvalidInputType",
                    error_message=f"查询参数必须是字符串类型，实际类型: {type(query).__name__}",
                )

            trimmed_query = query.strip()

            if not trimmed_query:
                return ToolResult(
                    success=False,
                    error_type="EmptyQuery",
                    error_message="搜索查询不能为空或仅包含空白字符",
                )

            query_lower = trimmed_query.lower()

            for key, result in self.PREDEFINED_RESULTS.items():
                if key.lower() in query_lower or query_lower in key.lower():
                    return ToolResult(
                        success=True,
                        data={
                            "query": trimmed_query,
                            "result": result,
                            "source": "placeholder",
                        },
                    )

            return ToolResult(
                success=True,
                data={
                    "query": trimmed_query,
                    "result": f"未找到与 '{trimmed_query}' 相关的预定义结果。这是一个占位检索工具，仅支持有限的查询。",
                    "source": "placeholder",
                },
            )

        except Exception as e:
            return ToolResult(
                success=False,
                error_type="UnexpectedError",
                error_message=f"执行占位检索工具时发生意外错误: {str(e)}",
            )
