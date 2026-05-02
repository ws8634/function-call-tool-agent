import json
import os
import sys
import time
from typing import Any, Dict, List, Optional

import requests

from fc_agent.models.base import BaseModel, ChatMessage, MessageRole, ModelResponse, FunctionCall


class RealModel(BaseModel):
    DEFAULT_TIMEOUT = 30

    def __init__(
        self,
        api_key: Optional[str] = None,
        base_url: Optional[str] = None,
        model: Optional[str] = None,
        timeout: int = DEFAULT_TIMEOUT,
    ):
        self.api_key = api_key or os.getenv("OPENAI_API_KEY") or os.getenv("MODEL_API_KEY")
        self.base_url = base_url or os.getenv("OPENAI_BASE_URL") or os.getenv("MODEL_BASE_URL")
        self.model = model or os.getenv("MODEL_NAME") or "gpt-3.5-turbo"
        self.timeout = timeout

        if not self.api_key:
            print("错误: 未设置 API 密钥。请设置 OPENAI_API_KEY 或 MODEL_API_KEY 环境变量。", file=sys.stderr)
            sys.exit(1)

        if not self.base_url:
            self.base_url = "https://api.openai.com/v1"

        if self.base_url.endswith("/"):
            self.base_url = self.base_url.rstrip("/")

    def chat(
        self,
        messages: List[ChatMessage],
        tools: Optional[List[Dict[str, Any]]] = None,
        **kwargs,
    ) -> ModelResponse:
        url = f"{self.base_url}/chat/completions"
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }

        payload: Dict[str, Any] = {
            "model": self.model,
            "messages": [msg.to_dict() for msg in messages],
        }

        if tools:
            payload["tools"] = tools

        for key, value in kwargs.items():
            if key not in payload:
                payload[key] = value

        try:
            response = requests.post(
                url,
                headers=headers,
                json=payload,
                timeout=self.timeout,
            )
        except requests.exceptions.Timeout:
            print("错误: 请求超时", file=sys.stderr)
            return ModelResponse(
                success=False,
                error_type="TimeoutError",
                error_message=f"请求超时（{self.timeout}秒）",
            )
        except requests.exceptions.RequestException as e:
            print(f"错误: 网络请求失败 - {str(e)}", file=sys.stderr)
            return ModelResponse(
                success=False,
                error_type="NetworkError",
                error_message=str(e),
            )

        if response.status_code != 200:
            print(f"错误: HTTP 状态码错误 - {response.status_code}", file=sys.stderr)
            try:
                error_body = response.json()
                print(f"错误详情: {json.dumps(error_body, ensure_ascii=False)}", file=sys.stderr)
            except json.JSONDecodeError:
                print(f"错误响应: {response.text[:500]}", file=sys.stderr)
            return ModelResponse(
                success=False,
                error_type=f"HTTPError_{response.status_code}",
                error_message=f"HTTP 状态码 {response.status_code}",
                raw_response=response.text,
            )

        try:
            response_data = response.json()
        except json.JSONDecodeError as e:
            print("错误: 无法解析响应体为 JSON", file=sys.stderr)
            print(f"原始响应: {response.text[:500]}", file=sys.stderr)
            return ModelResponse(
                success=False,
                error_type="JSONParseError",
                error_message=f"响应体解析失败: {str(e)}",
                raw_response=response.text,
            )

        try:
            choices = response_data.get("choices", [])
            if not choices:
                return ModelResponse(
                    success=False,
                    error_type="EmptyResponse",
                    error_message="响应中没有 choices 字段",
                    raw_response=response_data,
                )

            choice = choices[0]
            message_data = choice.get("message", {})

            role_str = message_data.get("role", "assistant")
            try:
                role = MessageRole(role_str)
            except ValueError:
                role = MessageRole.ASSISTANT

            content = message_data.get("content")

            tool_calls_data = message_data.get("tool_calls", [])
            tool_calls = []
            for tc_data in tool_calls_data:
                func_data = tc_data.get("function", {})
                tool_calls.append(
                    FunctionCall(
                        name=func_data.get("name", ""),
                        arguments=func_data.get("arguments", "{}"),
                        id=tc_data.get("id"),
                    )
                )

            return ModelResponse(
                success=True,
                message=ChatMessage(
                    role=role,
                    content=content,
                    tool_calls=tool_calls,
                ),
                raw_response=response_data,
            )
        except Exception as e:
            print(f"错误: 处理响应数据时发生异常 - {str(e)}", file=sys.stderr)
            return ModelResponse(
                success=False,
                error_type="ResponseProcessingError",
                error_message=str(e),
                raw_response=response_data,
            )
