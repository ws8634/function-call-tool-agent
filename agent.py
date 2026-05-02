import json
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

from models.base import ChatModel, ChatResponse, Message, MessageRole, ToolCall
from tool_executor import ToolExecutor
from trace import Tracer
from config import Config


EXIT_MAX_ROUNDS = 5


@dataclass
class AgentRunResult:
    final_message: Optional[str]
    messages: List[Message]
    tracer: Tracer
    max_rounds_reached: bool
    exit_code: int = 0


class Agent:
    def __init__(
        self,
        model: ChatModel,
        tool_executor: ToolExecutor,
        max_rounds: int = Config.DEFAULT_MAX_ROUNDS,
        system_message: Optional[str] = None
    ):
        self._model = model
        self._tool_executor = tool_executor
        self._max_rounds = max_rounds
        self._system_message = system_message or "You are a helpful assistant that can use tools."
        
        self._messages: List[Message] = []
        self._tracer = tool_executor.get_tracer()
        self._round_count = 0
        self._max_rounds_reached = False

    def _init_messages(self, user_message: str) -> None:
        self._messages = []
        
        self._messages.append(Message(
            role=MessageRole.SYSTEM,
            content=self._system_message
        ))
        
        self._messages.append(Message(
            role=MessageRole.USER,
            content=user_message
        ))

    def _get_tools_schema(self) -> Optional[List[Dict[str, Any]]]:
        schema = self._tool_executor.get_tools_schema()
        return schema if schema else None

    def _execute_tool_calls(self, tool_calls: List[ToolCall]) -> List[Message]:
        tool_messages = []
        
        for tool_call in tool_calls:
            tool_name = tool_call.function_name
            arguments = tool_call.arguments
            
            result = self._tool_executor.execute_tool_call(tool_name, arguments)
            
            content = json.dumps(result, ensure_ascii=False)
            
            tool_messages.append(Message(
                role=MessageRole.TOOL,
                content=content,
                tool_call_id=tool_call.id,
                name=tool_name
            ))
        
        return tool_messages

    def run(self, user_message: str) -> AgentRunResult:
        self._init_messages(user_message)
        self._round_count = 0
        self._max_rounds_reached = False
        
        tools_schema = self._get_tools_schema()
        
        while self._round_count < self._max_rounds:
            self._round_count += 1
            
            response = self._model.chat(self._messages, tools_schema)
            
            self._messages.append(response.to_assistant_message())
            
            if not response.has_tool_calls():
                return AgentRunResult(
                    final_message=response.content,
                    messages=self._messages.copy(),
                    tracer=self._tracer,
                    max_rounds_reached=False,
                    exit_code=0
                )
            
            tool_messages = self._execute_tool_calls(response.tool_calls)
            self._messages.extend(tool_messages)
        
        self._max_rounds_reached = True
        self._tracer.record_max_rounds_reached()
        
        last_message = self._messages[-1] if self._messages else None
        final_content = last_message.content if last_message and last_message.role == MessageRole.ASSISTANT else None
        
        return AgentRunResult(
            final_message=final_content,
            messages=self._messages.copy(),
            tracer=self._tracer,
            max_rounds_reached=True,
            exit_code=EXIT_MAX_ROUNDS
        )

    def get_messages(self) -> List[Message]:
        return self._messages.copy()

    def get_tracer(self) -> Tracer:
        return self._tracer

    def get_max_rounds(self) -> int:
        return self._max_rounds
