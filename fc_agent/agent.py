import json
import sys
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional, Type

from fc_agent.models.base import (
    BaseModel,
    ChatMessage,
    FunctionCall,
    MessageRole,
    ModelResponse,
)
from fc_agent.tools.base import BaseTool, ToolResult


class ToolCallStatus(str, Enum):
    PENDING = "pending"
    RUNNING = "running"
    SUCCESS = "success"
    FAILED = "failed"


@dataclass
class ToolCallTrace:
    id: str
    tool_name: str
    raw_arguments: str
    parsed_arguments: Optional[Dict[str, Any]] = None
    status: ToolCallStatus = ToolCallStatus.PENDING
    result: Optional[ToolResult] = None
    error_message: Optional[str] = None
    started_at: Optional[datetime] = None
    finished_at: Optional[datetime] = None

    def to_dict(self) -> Dict[str, Any]:
        result: Dict[str, Any] = {
            "id": self.id,
            "tool_name": self.tool_name,
            "raw_arguments": self.raw_arguments,
            "parsed_arguments": self.parsed_arguments,
            "status": self.status.value,
            "error_message": self.error_message,
            "started_at": self.started_at.isoformat() if self.started_at else None,
            "finished_at": self.finished_at.isoformat() if self.finished_at else None,
        }
        if self.result:
            result["result"] = self.result.to_dict()
        return result


@dataclass
class AgentRunResult:
    success: bool
    final_message: Optional[str] = None
    tool_call_traces: List[ToolCallTrace] = field(default_factory=list)
    error_type: Optional[str] = None
    error_message: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "success": self.success,
            "final_message": self.final_message,
            "tool_call_traces": [t.to_dict() for t in self.tool_call_traces],
            "error_type": self.error_type,
            "error_message": self.error_message,
        }

    def print_summary(self) -> None:
        if self.final_message:
            print(f"[最终回复] {self.final_message}")

        for trace in self.tool_call_traces:
            status_icon = "✓" if trace.status == ToolCallStatus.SUCCESS else "✗"
            if trace.status == ToolCallStatus.SUCCESS and trace.result:
                result_str = str(trace.result.data) if trace.result.data else "无数据"
                print(f"[工具调用 {status_icon}] {trace.tool_name}: 成功，结果={result_str}")
            else:
                error_msg = trace.error_message or "未知错误"
                print(f"[工具调用 {status_icon}] {trace.tool_name}: 失败，错误={error_msg}")


class FunctionCallAgent:
    def __init__(
        self,
        model: BaseModel,
        tools: List[BaseTool],
        max_iterations: int = 5,
    ):
        self.model = model
        self.tools: Dict[str, BaseTool] = {tool.name: tool for tool in tools}
        self.max_iterations = max_iterations
        self._tool_trace_counter = 0

    def get_tools_schema(self) -> List[Dict[str, Any]]:
        return [tool.get_schema() for tool in self.tools.values()]

    def _generate_trace_id(self) -> str:
        self._tool_trace_counter += 1
        return f"trace_{self._tool_trace_counter:03d}"

    def run(
        self,
        user_message: str,
        system_prompt: Optional[str] = None,
    ) -> AgentRunResult:
        messages: List[ChatMessage] = []
        tool_traces: List[ToolCallTrace] = []

        if system_prompt:
            messages.append(
                ChatMessage(role=MessageRole.SYSTEM, content=system_prompt)
            )

        messages.append(
            ChatMessage(role=MessageRole.USER, content=user_message)
        )

        iteration = 0
        while iteration < self.max_iterations:
            iteration += 1

            model_response = self.model.chat(
                messages=messages,
                tools=self.get_tools_schema() if self.tools else None,
            )

            if not model_response.success:
                return AgentRunResult(
                    success=False,
                    tool_call_traces=tool_traces,
                    error_type=model_response.error_type,
                    error_message=model_response.error_message,
                )

            assistant_message = model_response.message
            if not assistant_message:
                return AgentRunResult(
                    success=False,
                    tool_call_traces=tool_traces,
                    error_type="EmptyAssistantMessage",
                    error_message="模型返回了空的助手消息",
                )

            messages.append(assistant_message)

            if not assistant_message.tool_calls:
                return AgentRunResult(
                    success=True,
                    final_message=assistant_message.content,
                    tool_call_traces=tool_traces,
                )

            for function_call in assistant_message.tool_calls:
                trace = self._execute_single_tool_call(function_call)
                tool_traces.append(trace)

                if trace.result and trace.result.success:
                    tool_content = json.dumps(trace.result.to_dict(), ensure_ascii=False)
                else:
                    error_info = {
                        "success": False,
                        "error": {
                            "type": trace.status.value,
                            "message": trace.error_message or "工具调用失败",
                        }
                    }
                    tool_content = json.dumps(error_info, ensure_ascii=False)

                tool_message = ChatMessage(
                    role=MessageRole.TOOL,
                    content=tool_content,
                    tool_call_id=function_call.id or trace.id,
                    name=function_call.name,
                )
                messages.append(tool_message)

        return AgentRunResult(
            success=True,
            final_message="已达到最大迭代次数，对话结束。",
            tool_call_traces=tool_traces,
        )

    def _execute_single_tool_call(self, function_call: FunctionCall) -> ToolCallTrace:
        trace_id = self._generate_trace_id()
        trace = ToolCallTrace(
            id=trace_id,
            tool_name=function_call.name,
            raw_arguments=function_call.arguments,
            status=ToolCallStatus.PENDING,
            started_at=datetime.now(),
        )

        trace.status = ToolCallStatus.RUNNING

        if function_call.name not in self.tools:
            trace.status = ToolCallStatus.FAILED
            trace.finished_at = datetime.now()
            trace.error_message = f"工具 '{function_call.name}' 不存在，可用工具: {list(self.tools.keys())}"
            return trace

        try:
            parsed_args = json.loads(function_call.arguments)
            trace.parsed_arguments = parsed_args
        except json.JSONDecodeError as e:
            trace.status = ToolCallStatus.FAILED
            trace.finished_at = datetime.now()
            trace.error_message = f"参数 JSON 解析失败: {str(e)}，原始参数: {function_call.arguments}"
            return trace

        if not isinstance(parsed_args, dict):
            trace.status = ToolCallStatus.FAILED
            trace.finished_at = datetime.now()
            trace.error_message = f"参数必须是对象类型，实际类型: {type(parsed_args).__name__}"
            return trace

        tool = self.tools[function_call.name]

        try:
            result = tool.execute(**parsed_args)
            trace.result = result

            if result.success:
                trace.status = ToolCallStatus.SUCCESS
            else:
                trace.status = ToolCallStatus.FAILED
                trace.error_message = result.error_message or f"工具执行失败: {result.error_type}"

        except Exception as e:
            trace.status = ToolCallStatus.FAILED
            trace.error_message = f"工具执行时发生未捕获异常: {type(e).__name__}: {str(e)}"

        trace.finished_at = datetime.now()
        return trace
