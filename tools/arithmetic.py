import ast
import operator
from typing import Any, Dict

from .base import BaseTool, ToolResult, ToolError, ToolStatus
from config import Config


class ArithmeticTool(BaseTool):
    name = "calculate"
    description = "Perform basic arithmetic calculations. Supports +, -, *, /, and parentheses."
    
    _ALLOWED_OPERATORS = {
        ast.Add: operator.add,
        ast.Sub: operator.sub,
        ast.Mult: operator.mul,
        ast.Div: operator.truediv,
        ast.Pow: operator.pow,
        ast.USub: operator.neg,
    }
    
    parameters = {
        "type": "object",
        "properties": {
            "expression": {
                "type": "string",
                "description": f"Arithmetic expression to calculate. Max {Config.MAX_ARITHMETIC_LENGTH} characters."
            }
        },
        "required": ["expression"]
    }

    def _validate_expression(self, expression: str) -> None:
        if not isinstance(expression, str):
            raise ToolError(
                message="Expression must be a string",
                error_type="invalid_type"
            )
        
        expr_str = str(expression)
        
        if len(expr_str) > Config.MAX_ARITHMETIC_LENGTH:
            raise ToolError(
                message=f"Expression too long: {len(expr_str)} chars, max {Config.MAX_ARITHMETIC_LENGTH}",
                error_type="expression_too_long"
            )
        
        total_chars = len(expr_str)
        if total_chars > Config.MAX_ARITHMETIC_CHARS:
            raise ToolError(
                message=f"Expression character count exceeds limit: {total_chars}, max {Config.MAX_ARITHMETIC_CHARS}",
                error_type="character_limit_exceeded"
            )
        
        for char in expr_str:
            if not (char.isdigit() or char in "+-*/(). "):
                raise ToolError(
                    message=f"Invalid character in expression: '{char}'",
                    error_type="invalid_character"
                )

    def _safe_eval(self, node: ast.AST) -> Any:
        if isinstance(node, ast.Constant):
            if isinstance(node.value, (int, float)):
                return node.value
            raise ToolError(
                message=f"Invalid constant type: {type(node.value)}",
                error_type="invalid_constant"
            )
        elif isinstance(node, ast.Num):
            return node.n
        elif isinstance(node, ast.BinOp):
            left = self._safe_eval(node.left)
            right = self._safe_eval(node.right)
            op_type = type(node.op)
            if op_type not in self._ALLOWED_OPERATORS:
                raise ToolError(
                    message=f"Forbidden operator: {op_type.__name__}",
                    error_type="forbidden_operator"
                )
            op_func = self._ALLOWED_OPERATORS[op_type]
            try:
                return op_func(left, right)
            except ZeroDivisionError:
                raise ToolError(
                    message="Division by zero",
                    error_type="division_by_zero"
                )
            except Exception as e:
                raise ToolError(
                    message=f"Operation failed: {str(e)}",
                    error_type="operation_failed"
                )
        elif isinstance(node, ast.UnaryOp):
            op_type = type(node.op)
            if op_type not in self._ALLOWED_OPERATORS:
                raise ToolError(
                    message=f"Forbidden unary operator: {op_type.__name__}",
                    error_type="forbidden_operator"
                )
            op_func = self._ALLOWED_OPERATORS[op_type]
            return op_func(self._safe_eval(node.operand))
        else:
            raise ToolError(
                message=f"Invalid AST node type: {type(node).__name__}",
                error_type="invalid_expression"
            )

    def execute(self, **kwargs) -> ToolResult:
        expression = kwargs.get("expression")
        if expression is None:
            raise ToolError(
                message="Missing required parameter: 'expression'",
                error_type="missing_parameter"
            )
        
        self._validate_expression(expression)
        
        try:
            parsed = ast.parse(expression, mode='eval')
            result = self._safe_eval(parsed.body)
            return ToolResult(
                status=ToolStatus.SUCCESS,
                data=result
            )
        except SyntaxError as e:
            raise ToolError(
                message=f"Syntax error in expression: {str(e)}",
                error_type="syntax_error"
            )
