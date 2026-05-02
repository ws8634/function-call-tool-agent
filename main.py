#!/usr/bin/env python3
import argparse
import json
import os
import sys
from typing import Optional

from agent import Agent, AgentRunResult, EXIT_MAX_ROUNDS
from models.base import ChatModel, MessageRole
from models.stub import StubChatModel, DemoStubChatModel, MaxRoundsStubChatModel
from models.real import RealChatModel
from tool_executor import ToolExecutor
from tools import ArithmeticTool, FileReadTool, FileWriteTool, SearchTool
from trace import Tracer
from config import Config


def create_default_tool_executor(tracer: Optional[Tracer] = None) -> ToolExecutor:
    executor = ToolExecutor(tracer=tracer)
    executor.register_tools([
        ArithmeticTool(),
        FileReadTool(),
        FileWriteTool(),
        SearchTool(),
    ])
    return executor


def export_schema() -> None:
    executor = create_default_tool_executor()
    schema = executor.get_tools_schema()
    print(json.dumps(schema, indent=2, ensure_ascii=False))


def run_agent(
    model: ChatModel,
    user_message: str,
    system_message: Optional[str] = None,
    max_rounds: int = Config.DEFAULT_MAX_ROUNDS
) -> AgentRunResult:
    tracer = Tracer()
    executor = create_default_tool_executor(tracer=tracer)
    
    agent = Agent(
        model=model,
        tool_executor=executor,
        max_rounds=max_rounds,
        system_message=system_message
    )
    
    result = agent.run(user_message)
    return result


def format_output(result: AgentRunResult) -> None:
    result.tracer.print_stdout_format()
    
    final_msg = result.final_message or ""
    print(f"[FINAL] {final_msg}")
    
    if result.max_rounds_reached:
        print(f"[TRACE] Max rounds reached: {Config.DEFAULT_MAX_ROUNDS}", file=sys.stderr)


def run_stub_demo(user_message: Optional[str] = None) -> int:
    model = DemoStubChatModel()
    default_message = "你好，请帮我计算 2 + 3 * 4，然后搜索一下 Python 相关的信息。"
    actual_message = user_message if user_message is not None else default_message
    
    result = run_agent(model, actual_message)
    format_output(result)
    
    return result.exit_code


def run_max_rounds_demo(user_message: Optional[str] = None) -> int:
    model = MaxRoundsStubChatModel(rounds_to_generate=Config.DEFAULT_MAX_ROUNDS + 2)
    default_message = "Keep calling tools forever."
    actual_message = user_message if user_message is not None else default_message
    
    result = run_agent(model, actual_message)
    format_output(result)
    
    return result.exit_code


DEFAULT_REAL_USER_MESSAGE = "你好，请帮我计算 1 + 1。"

def run_real_model(
    user_message: Optional[str] = None,
    system_message: Optional[str] = None,
    api_key: Optional[str] = None,
    base_url: Optional[str] = None,
    model_name: Optional[str] = None
) -> int:
    model = RealChatModel(
        api_key=api_key,
        base_url=base_url,
        model_name=model_name
    )
    actual_message = user_message if user_message is not None else DEFAULT_REAL_USER_MESSAGE
    
    result = run_agent(
        model=model,
        user_message=actual_message,
        system_message=system_message
    )
    format_output(result)
    
    return result.exit_code


def main():
    parser = argparse.ArgumentParser(description="Function Calling Agent")
    parser.add_argument(
        "--schema",
        action="store_true",
        help="Export tools schema as JSON and exit"
    )
    parser.add_argument(
        "--max-rounds",
        action="store_true",
        help="Run max rounds demo (triggers exit code 5)"
    )
    parser.add_argument(
        "--real",
        action="store_true",
        help="Use real LLM model (requires API key in env)"
    )
    parser.add_argument(
        "--message",
        type=str,
        default=None,
        help="User first message (applies to both stub and real mode)"
    )
    parser.add_argument(
        "--system-message",
        type=str,
        default=None,
        help="Custom system prompt (separate from user message)"
    )
    parser.add_argument(
        "--api-key",
        type=str,
        default=None,
        help="API key (overrides env vars)"
    )
    parser.add_argument(
        "--base-url",
        type=str,
        default=None,
        help="Base URL for API (overrides env vars)"
    )
    parser.add_argument(
        "--model",
        type=str,
        default=None,
        help="Model name (overrides env vars)"
    )
    
    args = parser.parse_args()
    
    if args.schema:
        export_schema()
        sys.exit(0)
    
    if args.max_rounds:
        exit_code = run_max_rounds_demo(user_message=args.message)
        sys.exit(exit_code)
    
    if args.real:
        exit_code = run_real_model(
            user_message=args.message,
            system_message=args.system_message,
            api_key=args.api_key,
            base_url=args.base_url,
            model_name=args.model
        )
        sys.exit(exit_code)
    
    exit_code = run_stub_demo(user_message=args.message)
    sys.exit(exit_code)


if __name__ == "__main__":
    main()
