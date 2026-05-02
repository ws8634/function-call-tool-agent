import json
import unittest
from unittest.mock import MagicMock, patch

from fc_agent.agent import FunctionCallAgent, ToolCallStatus
from fc_agent.models.base import (
    BaseModel,
    ChatMessage,
    FunctionCall,
    MessageRole,
    ModelResponse,
)
from fc_agent.tools import ArithmeticTool
from fc_agent.tools.base import BaseTool, ToolResult


class MockTool(BaseTool):
    name = "mock_tool"
    description = "A mock tool for testing"
    parameters = {
        "type": "object",
        "properties": {"param": {"type": "string"}},
        "required": ["param"],
    }

    def __init__(self, succeed: bool = True, result_data=None):
        self.succeed = succeed
        self.result_data = result_data or "default result"

    def execute(self, **kwargs) -> ToolResult:
        if self.succeed:
            return ToolResult(success=True, data=self.result_data)
        else:
            return ToolResult(
                success=False,
                error_type="MockError",
                error_message="Mock tool failed intentionally",
            )


class MockModel(BaseModel):
    def __init__(self, responses=None):
        self.responses = responses or []
        self.call_count = 0

    def chat(self, messages, tools=None, **kwargs):
        if self.call_count < len(self.responses):
            response = self.responses[self.call_count]
            self.call_count += 1
            return response
        return ModelResponse(
            success=True,
            message=ChatMessage(
                role=MessageRole.ASSISTANT,
                content="End of conversation",
            ),
        )


class TestFunctionCallAgent(unittest.TestCase):
    def test_tool_not_found(self):
        tool = ArithmeticTool()
        mock_response_with_invalid_tool = ModelResponse(
            success=True,
            message=ChatMessage(
                role=MessageRole.ASSISTANT,
                content=None,
                tool_calls=[
                    FunctionCall(
                        name="nonexistent_tool",
                        arguments='{"expression": "2 + 3"}',
                        id="call_001",
                    )
                ],
            ),
        )

        final_response = ModelResponse(
            success=True,
            message=ChatMessage(
                role=MessageRole.ASSISTANT,
                content="Conversation ended",
            ),
        )

        model = MockModel(responses=[mock_response_with_invalid_tool, final_response])
        agent = FunctionCallAgent(model=model, tools=[tool])

        result = agent.run(user_message="Test")

        self.assertEqual(len(result.tool_call_traces), 1)
        trace = result.tool_call_traces[0]
        self.assertEqual(trace.status, ToolCallStatus.FAILED)
        self.assertEqual(trace.tool_name, "nonexistent_tool")
        self.assertIn("不存在", trace.error_message or "")
        self.assertIn("可用工具", trace.error_message or "")

    def test_invalid_json_arguments(self):
        tool = ArithmeticTool()
        invalid_json_response = ModelResponse(
            success=True,
            message=ChatMessage(
                role=MessageRole.ASSISTANT,
                content=None,
                tool_calls=[
                    FunctionCall(
                        name="calculate",
                        arguments='{invalid json here',
                        id="call_001",
                    )
                ],
            ),
        )

        final_response = ModelResponse(
            success=True,
            message=ChatMessage(
                role=MessageRole.ASSISTANT,
                content="Done",
            ),
        )

        model = MockModel(responses=[invalid_json_response, final_response])
        agent = FunctionCallAgent(model=model, tools=[tool])

        result = agent.run(user_message="Test")

        self.assertEqual(len(result.tool_call_traces), 1)
        trace = result.tool_call_traces[0]
        self.assertEqual(trace.status, ToolCallStatus.FAILED)
        self.assertIn("JSON 解析失败", trace.error_message or "")

    def test_non_object_arguments(self):
        tool = ArithmeticTool()
        non_object_response = ModelResponse(
            success=True,
            message=ChatMessage(
                role=MessageRole.ASSISTANT,
                content=None,
                tool_calls=[
                    FunctionCall(
                        name="calculate",
                        arguments='"just a string, not an object"',
                        id="call_001",
                    )
                ],
            ),
        )

        final_response = ModelResponse(
            success=True,
            message=ChatMessage(
                role=MessageRole.ASSISTANT,
                content="Done",
            ),
        )

        model = MockModel(responses=[non_object_response, final_response])
        agent = FunctionCallAgent(model=model, tools=[tool])

        result = agent.run(user_message="Test")

        self.assertEqual(len(result.tool_call_traces), 1)
        trace = result.tool_call_traces[0]
        self.assertEqual(trace.status, ToolCallStatus.FAILED)
        self.assertIn("必须是对象类型", trace.error_message or "")

    def test_successful_tool_call(self):
        mock_tool = MockTool(succeed=True, result_data="test_output")
        tool_call_response = ModelResponse(
            success=True,
            message=ChatMessage(
                role=MessageRole.ASSISTANT,
                content=None,
                tool_calls=[
                    FunctionCall(
                        name="mock_tool",
                        arguments='{"param": "value"}',
                        id="call_001",
                    )
                ],
            ),
        )

        final_response = ModelResponse(
            success=True,
            message=ChatMessage(
                role=MessageRole.ASSISTANT,
                content="Here is the result: test_output",
            ),
        )

        model = MockModel(responses=[tool_call_response, final_response])
        agent = FunctionCallAgent(model=model, tools=[mock_tool])

        result = agent.run(user_message="Test")

        self.assertEqual(len(result.tool_call_traces), 1)
        trace = result.tool_call_traces[0]
        self.assertEqual(trace.status, ToolCallStatus.SUCCESS)
        self.assertEqual(trace.tool_name, "mock_tool")
        self.assertEqual(trace.parsed_arguments, {"param": "value"})
        self.assertIsNotNone(trace.result)
        self.assertTrue(trace.result.success)
        self.assertEqual(trace.result.data, "test_output")

    def test_multiple_tool_calls_in_order(self):
        mock_tool1 = MockTool(succeed=True, result_data="result1")
        mock_tool1.name = "tool1"
        mock_tool2 = MockTool(succeed=True, result_data="result2")
        mock_tool2.name = "tool2"

        multiple_calls_response = ModelResponse(
            success=True,
            message=ChatMessage(
                role=MessageRole.ASSISTANT,
                content=None,
                tool_calls=[
                    FunctionCall(
                        name="tool1",
                        arguments='{"param": "v1"}',
                        id="call_001",
                    ),
                    FunctionCall(
                        name="tool2",
                        arguments='{"param": "v2"}',
                        id="call_002",
                    ),
                ],
            ),
        )

        final_response = ModelResponse(
            success=True,
            message=ChatMessage(
                role=MessageRole.ASSISTANT,
                content="All done",
            ),
        )

        model = MockModel(responses=[multiple_calls_response, final_response])
        agent = FunctionCallAgent(model=model, tools=[mock_tool1, mock_tool2])

        result = agent.run(user_message="Test")

        self.assertEqual(len(result.tool_call_traces), 2)
        self.assertEqual(result.tool_call_traces[0].tool_name, "tool1")
        self.assertEqual(result.tool_call_traces[1].tool_name, "tool2")
        self.assertEqual(result.tool_call_traces[0].status, ToolCallStatus.SUCCESS)
        self.assertEqual(result.tool_call_traces[1].status, ToolCallStatus.SUCCESS)


if __name__ == "__main__":
    unittest.main()
