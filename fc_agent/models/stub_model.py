import json
from typing import Any, Dict, List, Optional

from fc_agent.models.base import BaseModel, ChatMessage, MessageRole, ModelResponse, FunctionCall


class StubModel(BaseModel):
    FIXED_RESPONSE_CONTENT = "您好！我是一个演示用的 AI 助手。我可以帮您执行一些基本任务，比如计算数学表达式、读取文件内容或者进行简单的搜索。请告诉我您需要什么帮助？"

    STUB_TOOL_CALLS = {
        "计算": [
            FunctionCall(
                name="calculate",
                arguments='{"expression": "100 + 200"}',
                id="call_stub_001",
            )
        ],
        "天气": [
            FunctionCall(
                name="search",
                arguments='{"query": "今天天气怎么样"}',
                id="call_stub_002",
            )
        ],
    }

    def __init__(self, custom_response: Optional[str] = None):
        self.custom_response = custom_response

    def chat(
        self,
        messages: List[ChatMessage],
        tools: Optional[List[Dict[str, Any]]] = None,
        **kwargs,
    ) -> ModelResponse:
        if not messages:
            return ModelResponse(
                success=False,
                error_type="EmptyMessages",
                error_message="消息列表不能为空",
            )

        last_message = messages[-1]

        if last_message.role == MessageRole.TOOL:
            return self._handle_tool_response(last_message)

        user_content = last_message.content or "" if last_message.content else ""

        tool_calls = self._check_for_tool_triggers(user_content)
        if tool_calls:
            return ModelResponse(
                success=True,
                message=ChatMessage(
                    role=MessageRole.ASSISTANT,
                    content=None,
                    tool_calls=tool_calls,
                ),
            )

        response_content = self.custom_response or self.FIXED_RESPONSE_CONTENT

        return ModelResponse(
            success=True,
            message=ChatMessage(
                role=MessageRole.ASSISTANT,
                content=response_content,
            ),
        )

    def _check_for_tool_triggers(self, content: str) -> List[FunctionCall]:
        content_lower = content.lower()

        for trigger, calls in self.STUB_TOOL_CALLS.items():
            if trigger in content or trigger.lower() in content_lower:
                return calls

        return []

    def _handle_tool_response(self, tool_message: ChatMessage) -> ModelResponse:
        try:
            tool_result = json.loads(tool_message.content or "{}")
            tool_name = tool_message.name or "unknown_tool"

            if tool_result.get("success"):
                data = tool_result.get("data")
                summary = f"工具 '{tool_name}' 执行成功，结果: {data}"
            else:
                error = tool_result.get("error", {})
                error_type = error.get("type", "UnknownError")
                error_msg = error.get("message", "未知错误")
                summary = f"工具 '{tool_name}' 执行失败，错误类型: {error_type}，错误信息: {error_msg}"

            response_content = (
                f"我已经帮您处理了工具调用。{summary}\n\n"
                "这是一个离线桩模型的演示响应，实际使用时可以根据真实模型的输出进行定制。"
            )

            return ModelResponse(
                success=True,
                message=ChatMessage(
                    role=MessageRole.ASSISTANT,
                    content=response_content,
                ),
            )
        except json.JSONDecodeError:
            return ModelResponse(
                success=True,
                message=ChatMessage(
                    role=MessageRole.ASSISTANT,
                    content=f"工具调用完成。这是一个离线桩模型的演示响应。",
                ),
            )
