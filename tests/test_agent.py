import pytest

from agent import Agent, AgentRunResult, EXIT_MAX_ROUNDS
from models.base import ChatResponse, ToolCall, Message, MessageRole
from models.stub import StubChatModel, MaxRoundsStubChatModel, DemoStubChatModel
from tool_executor import ToolExecutor
from tools import ArithmeticTool, SearchTool
from trace import Tracer
from config import Config


class TestStubModel:
    
    def test_stub_model_response_contains_expected_substring(self):
        model = StubChatModel()
        tracer = Tracer()
        executor = ToolExecutor(tracer=tracer)
        executor.register_tools([ArithmeticTool()])
        
        agent = Agent(model=model, tool_executor=executor)
        result = agent.run("Hello")
        
        assert result.final_message is not None
        assert Config.STUB_EXPECTED_SUBSTRING in result.final_message
        assert result.exit_code == 0
    
    def test_predefined_responses(self):
        responses = [
            ChatResponse(
                content="First response",
                tool_calls=[],
                finish_reason="stop"
            ),
            ChatResponse(
                content="Second response",
                tool_calls=[],
                finish_reason="stop"
            )
        ]
        model = StubChatModel(predefined_responses=responses)
        
        tracer = Tracer()
        executor = ToolExecutor(tracer=tracer)
        executor.register_tools([ArithmeticTool()])
        
        agent = Agent(model=model, tool_executor=executor)
        result1 = agent.run("First")
        assert result1.final_message == "First response"
        
        result2 = agent.run("Second")
        assert result2.final_message == "Second response"
        
        result3 = agent.run("Third")
        assert Config.STUB_EXPECTED_SUBSTRING in (result3.final_message or "")


class TestMaxRounds:
    
    def test_max_rounds_reached(self):
        max_rounds = 3
        model = MaxRoundsStubChatModel(rounds_to_generate=10)
        tracer = Tracer()
        executor = ToolExecutor(tracer=tracer)
        executor.register_tools([ArithmeticTool()])
        
        agent = Agent(
            model=model,
            tool_executor=executor,
            max_rounds=max_rounds
        )
        result = agent.run("Keep calling tools")
        
        assert result.max_rounds_reached is True
        assert result.exit_code == EXIT_MAX_ROUNDS
        assert tracer.has_max_rounds_reached() is True
        
        entries = tracer.get_entries()
        assert len(entries) == max_rounds
    
    def test_default_max_rounds(self):
        model = MaxRoundsStubChatModel(rounds_to_generate=Config.DEFAULT_MAX_ROUNDS + 5)
        tracer = Tracer()
        executor = ToolExecutor(tracer=tracer)
        executor.register_tools([ArithmeticTool()])
        
        agent = Agent(model=model, tool_executor=executor)
        result = agent.run("Keep calling tools")
        
        assert result.max_rounds_reached is True
        assert result.exit_code == EXIT_MAX_ROUNDS
        
        entries = tracer.get_entries()
        assert len(entries) == Config.DEFAULT_MAX_ROUNDS


class TestDemoFlow:
    
    def test_demo_flow(self):
        model = DemoStubChatModel()
        tracer = Tracer()
        executor = ToolExecutor(tracer=tracer)
        executor.register_tools([ArithmeticTool(), SearchTool()])
        
        agent = Agent(model=model, tool_executor=executor)
        result = agent.run("Test message")
        
        entries = tracer.get_entries()
        assert len(entries) == 2
        
        assert entries[0].function_name == "calculate"
        assert entries[0].status.value == "success"
        assert entries[0].result == 14
        
        assert entries[1].function_name == "search"
        assert entries[1].status.value == "success"
        
        assert result.final_message is not None
        assert "离线桩模型" in result.final_message


class TestCustomSystemMessage:
    
    def test_custom_system_message(self):
        custom_system = "You are a custom assistant."
        
        class CustomCheckModel(StubChatModel):
            def chat(self, messages, tools=None):
                self.received_messages = messages
                return ChatResponse(
                    content="Got system message",
                    tool_calls=[],
                    finish_reason="stop"
                )
        
        model = CustomCheckModel()
        tracer = Tracer()
        executor = ToolExecutor(tracer=tracer)
        executor.register_tools([ArithmeticTool()])
        
        agent = Agent(
            model=model,
            tool_executor=executor,
            system_message=custom_system
        )
        agent.run("Hello")
        
        system_messages = [
            m for m in model.received_messages 
            if m.role == MessageRole.SYSTEM
        ]
        assert len(system_messages) == 1
        assert system_messages[0].content == custom_system
