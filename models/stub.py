import json
from typing import Any, Dict, List, Optional

from .base import ChatModel, ChatResponse, ToolCall, Message
from config import Config


class StubChatModel(ChatModel):
    def __init__(self, predefined_responses: Optional[List[ChatResponse]] = None):
        self._call_count = 0
        self._predefined_responses = predefined_responses or []
    
    def get_model_name(self) -> str:
        return "stub-model"
    
    def chat(self, messages: List[Message], tools: Optional[List[Dict[str, Any]]] = None) -> ChatResponse:
        self._call_count += 1
        
        if self._call_count <= len(self._predefined_responses):
            return self._predefined_responses[self._call_count - 1]
        
        return ChatResponse(
            content=Config.STUB_MODEL_RESPONSE,
            tool_calls=[],
            model_name=self.get_model_name(),
            finish_reason="stop"
        )


class DemoStubChatModel(StubChatModel):
    def __init__(self):
        demo_responses = [
            ChatResponse(
                content=None,
                tool_calls=[
                    ToolCall(
                        id="call_001",
                        function_name="calculate",
                        arguments={"expression": "2 + 3 * 4"}
                    )
                ],
                model_name="stub-demo",
                finish_reason="tool_calls"
            ),
            ChatResponse(
                content="计算结果是 14。我再搜索一下相关信息。",
                tool_calls=[
                    ToolCall(
                        id="call_002",
                        function_name="search",
                        arguments={"query": "python"}
                    )
                ],
                model_name="stub-demo",
                finish_reason="tool_calls"
            ),
            ChatResponse(
                content="您好！我是离线桩模型，已成功处理您的请求。我完成了计算（2 + 3 * 4 = 14）和搜索操作。",
                tool_calls=[],
                model_name="stub-demo",
                finish_reason="stop"
            )
        ]
        super().__init__(predefined_responses=demo_responses)


class MaxRoundsStubChatModel(StubChatModel):
    def __init__(self, rounds_to_generate: int = 10):
        responses = []
        for i in range(rounds_to_generate):
            responses.append(ChatResponse(
                content=f"Round {i + 1}: Let me call a tool.",
                tool_calls=[
                    ToolCall(
                        id=f"call_{i:03d}",
                        function_name="calculate",
                        arguments={"expression": f"{i} + 1"}
                    )
                ],
                model_name="stub-max-rounds",
                finish_reason="tool_calls"
            ))
        super().__init__(predefined_responses=responses)
