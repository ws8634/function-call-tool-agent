import argparse
import json
import os
import sys
from typing import Optional

from fc_agent import __version__
from fc_agent.agent import FunctionCallAgent
from fc_agent.models import RealModel, StubModel
from fc_agent.tools import ArithmeticTool, FileReaderTool, PlaceholderSearchTool


DEFAULT_USER_MESSAGE = "你好，请介绍一下你自己。"


def create_default_tools() -> list:
    allowed_root = os.getcwd()
    return [
        ArithmeticTool(),
        FileReaderTool(allowed_root=allowed_root),
        PlaceholderSearchTool(),
    ]


def export_schema(args) -> None:
    tools = create_default_tools()
    schemas = [tool.get_schema() for tool in tools]
    output = {
        "version": __version__,
        "tools": schemas,
    }
    print(json.dumps(output, ensure_ascii=False, indent=2))
    sys.exit(0)


def run_demo(args) -> None:
    user_message = args.message or DEFAULT_USER_MESSAGE
    use_real_model = args.real

    if use_real_model:
        model = RealModel()
    else:
        model = StubModel()

    tools = create_default_tools()
    agent = FunctionCallAgent(model=model, tools=tools)

    result = agent.run(user_message=user_message)

    result.print_summary()

    if not result.success:
        sys.exit(1)


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Function Call Tool Agent - AI 工具调用演示程序",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )

    parser.add_argument(
        "--version",
        action="version",
        version=f"fc-agent {__version__}",
    )

    parser.add_argument(
        "-m",
        "--message",
        type=str,
        help="设置用户的第一条消息（默认：'你好，请介绍一下你自己。'）",
        default=None,
    )

    parser.add_argument(
        "--export-schema",
        action="store_true",
        help="导出所有工具的 JSON Schema 然后退出",
    )

    parser.add_argument(
        "--real",
        action="store_true",
        help="使用真实的模型 API（需要设置 OPENAI_API_KEY 等环境变量）",
    )

    args = parser.parse_args()

    if args.export_schema:
        export_schema(args)
    else:
        run_demo(args)


if __name__ == "__main__":
    main()
