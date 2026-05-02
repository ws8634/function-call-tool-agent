import re
from typing import Any

from fc_agent.tools.base import BaseTool, ToolResult


class ArithmeticTool(BaseTool):
    name = "calculate"
    description = "执行基本算术运算，支持加、减、乘、除。输入必须是合法的算术表达式，只包含数字、小数点和基本运算符。"
    parameters = {
        "type": "object",
        "properties": {
            "expression": {
                "type": "string",
                "description": "算术表达式，例如 '2 + 3'、'10 * 5'、'100 / 4'",
            }
        },
        "required": ["expression"],
    }

    MAX_LENGTH = 100
    ALLOWED_CHARS = set("0123456789.+-*/() ")

    def execute(self, **kwargs) -> ToolResult:
        try:
            expression = kwargs.get("expression")

            if not isinstance(expression, str):
                return ToolResult(
                    success=False,
                    error_type="InvalidInputType",
                    error_message=f"表达式必须是字符串类型，实际类型: {type(expression).__name__}",
                )

            if len(expression) > self.MAX_LENGTH:
                return ToolResult(
                    success=False,
                    error_type="ExpressionTooLong",
                    error_message=f"表达式长度超过限制，最大允许 {self.MAX_LENGTH} 个字符，实际 {len(expression)} 个字符",
                )

            for char in expression:
                if char not in self.ALLOWED_CHARS:
                    return ToolResult(
                        success=False,
                        error_type="IllegalCharacter",
                        error_message=f"表达式包含非法字符: '{char}'，只允许使用数字、小数点和运算符 +-*/()",
                    )

            if not re.search(r"\d", expression):
                return ToolResult(
                    success=False,
                    error_type="InvalidExpression",
                    error_message="表达式不包含任何数字",
                )

            safe_expr = expression.replace(" ", "")
            if not safe_expr:
                return ToolResult(
                    success=False,
                    error_type="EmptyExpression",
                    error_message="表达式为空",
                )

            if re.search(r"[+\-*/]{2,}", safe_expr):
                return ToolResult(
                    success=False,
                    error_type="InvalidExpression",
                    error_message="表达式包含连续运算符",
                )

            try:
                result = eval(safe_expr, {"__builtins__": {}}, {})
                return ToolResult(success=True, data=result)
            except ZeroDivisionError:
                return ToolResult(
                    success=False,
                    error_type="DivisionByZero",
                    error_message="除数不能为零",
                )
            except SyntaxError as e:
                return ToolResult(
                    success=False,
                    error_type="SyntaxError",
                    error_message=f"表达式语法错误: {str(e)}",
                )
            except Exception as e:
                return ToolResult(
                    success=False,
                    error_type="CalculationError",
                    error_message=f"计算过程中发生错误: {str(e)}",
                )

        except Exception as e:
            return ToolResult(
                success=False,
                error_type="UnexpectedError",
                error_message=f"执行算术工具时发生意外错误: {str(e)}",
            )
