import unittest

from fc_agent import FunctionCallAgent, StubModel
from fc_agent.tools import ArithmeticTool, FileReaderTool, PlaceholderSearchTool


class TestStubModelFlow(unittest.TestCase):
    def setUp(self):
        self.model = StubModel()
        self.tools = [
            ArithmeticTool(),
            FileReaderTool(),
            PlaceholderSearchTool(),
        ]
        self.agent = FunctionCallAgent(model=self.model, tools=self.tools)

    def test_stub_model_returns_fixed_content(self):
        result = self.agent.run(user_message="你好")

        self.assertTrue(result.success)
        self.assertIsNotNone(result.final_message)
        self.assertIn("演示用的 AI 助手", result.final_message)

    def test_stub_model_substring_assertion(self):
        fixed_substring = "我是一个演示用的 AI 助手"

        result = self.agent.run(user_message="随便说点什么")

        self.assertTrue(result.success)
        self.assertIsNotNone(result.final_message)
        self.assertIn(
            fixed_substring,
            result.final_message,
            f"期望最终回复包含子串 '{fixed_substring}'，实际内容: {result.final_message}",
        )

    def test_stub_model_trigger_calculate_tool(self):
        result = self.agent.run(user_message="帮我计算一下")

        self.assertTrue(result.success)
        self.assertEqual(len(result.tool_call_traces), 1)

        trace = result.tool_call_traces[0]
        self.assertEqual(trace.tool_name, "calculate")
        self.assertIn("100 + 200", trace.raw_arguments)

        self.assertIsNotNone(result.final_message)
        self.assertIn("工具", result.final_message)
        self.assertIn("离线桩模型", result.final_message)

    def test_stub_model_trigger_search_tool(self):
        result = self.agent.run(user_message="今天天气怎么样")

        self.assertTrue(result.success)
        self.assertEqual(len(result.tool_call_traces), 1)

        trace = result.tool_call_traces[0]
        self.assertEqual(trace.tool_name, "search")

        self.assertIsNotNone(result.final_message)

    def test_custom_response_in_stub_model(self):
        custom_msg = "这是一个自定义的响应消息，用于测试目的。"
        custom_model = StubModel(custom_response=custom_msg)
        agent = FunctionCallAgent(model=custom_model, tools=self.tools)

        result = agent.run(user_message="测试")

        self.assertTrue(result.success)
        self.assertIsNotNone(result.final_message)
        self.assertEqual(result.final_message, custom_msg)


if __name__ == "__main__":
    unittest.main()
