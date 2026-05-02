import json
import os
import sys
import urllib.request
import urllib.error
from typing import Any, Dict, List, Optional

from .base import ChatModel, ChatResponse, ToolCall, Message
from config import Config


EXIT_TIMEOUT = 2
EXIT_NON_2XX = 3
EXIT_JSON_PARSE_ERROR = 4


class RealChatModel(ChatModel):
    def __init__(
        self,
        api_key: Optional[str] = None,
        base_url: Optional[str] = None,
        model_name: Optional[str] = None,
        timeout: int = Config.REQUEST_TIMEOUT
    ):
        self._api_key = api_key or os.getenv("OPENAI_API_KEY") or os.getenv("LLM_API_KEY")
        self._base_url = base_url or os.getenv("OPENAI_BASE_URL") or os.getenv("LLM_BASE_URL") or "https://api.openai.com/v1"
        self._model_name = model_name or os.getenv("OPENAI_MODEL") or os.getenv("LLM_MODEL") or "gpt-3.5-turbo"
        self._timeout = timeout
        
        if self._base_url.endswith("/"):
            self._base_url = self._base_url[:-1]

    def get_model_name(self) -> str:
        return self._model_name

    def _build_chat_url(self) -> str:
        return f"{self._base_url}/chat/completions"

    def _build_headers(self) -> Dict[str, str]:
        headers = {
            "Content-Type": "application/json"
        }
        if self._api_key:
            headers["Authorization"] = f"Bearer {self._api_key}"
        return headers

    def _build_request_body(
        self,
        messages: List[Message],
        tools: Optional[List[Dict[str, Any]]] = None
    ) -> Dict[str, Any]:
        body: Dict[str, Any] = {
            "model": self._model_name,
            "messages": [msg.to_dict() for msg in messages]
        }
        if tools:
            body["tools"] = tools
        return body

    def _parse_response(self, response_data: Dict[str, Any]) -> ChatResponse:
        try:
            choices = response_data.get("choices", [])
            if not choices:
                return ChatResponse(
                    content="",
                    tool_calls=[],
                    model_name=self._model_name,
                    finish_reason="stop"
                )
            
            choice = choices[0]
            message = choice.get("message", {})
            content = message.get("content")
            finish_reason = choice.get("finish_reason", "stop")
            
            tool_calls = []
            if "tool_calls" in message:
                for tc_data in message["tool_calls"]:
                    func_data = tc_data.get("function", {})
                    args_raw = func_data.get("arguments", "{}")
                    try:
                        if isinstance(args_raw, str):
                            arguments = json.loads(args_raw)
                        else:
                            arguments = args_raw
                    except json.JSONDecodeError:
                        arguments = {"raw": args_raw}
                    
                    tool_calls.append(ToolCall(
                        id=tc_data.get("id", ""),
                        function_name=func_data.get("name", ""),
                        arguments=arguments
                    ))
            
            return ChatResponse(
                content=content,
                tool_calls=tool_calls,
                model_name=self._model_name,
                finish_reason=finish_reason
            )
        except Exception as e:
            raise ValueError(f"Failed to parse response: {str(e)}")

    def chat(self, messages: List[Message], tools: Optional[List[Dict[str, Any]]] = None) -> ChatResponse:
        url = self._build_chat_url()
        headers = self._build_headers()
        body = self._build_request_body(messages, tools)
        
        try:
            request = urllib.request.Request(
                url,
                data=json.dumps(body).encode("utf-8"),
                headers=headers,
                method="POST"
            )
            
            with urllib.request.urlopen(request, timeout=self._timeout) as response:
                status_code = response.getcode()
                if status_code != 200:
                    error_body = response.read().decode("utf-8")
                    print(f"HTTP Error {status_code}: {error_body}", file=sys.stderr)
                    sys.exit(EXIT_NON_2XX)
                
                response_body = response.read().decode("utf-8")
            
            try:
                response_data = json.loads(response_body)
            except json.JSONDecodeError as e:
                print(f"Failed to parse JSON response: {str(e)}", file=sys.stderr)
                sys.exit(EXIT_JSON_PARSE_ERROR)
            
            return self._parse_response(response_data)
            
        except urllib.error.HTTPError as e:
            status_code = e.code
            try:
                error_body = e.read().decode("utf-8")
            except:
                error_body = str(e.reason)
            print(f"HTTP Error {status_code}: {error_body}", file=sys.stderr)
            sys.exit(EXIT_NON_2XX)
            
        except urllib.error.URLError as e:
            if isinstance(e.reason, TimeoutError):
                print(f"Request timed out after {self._timeout} seconds", file=sys.stderr)
                sys.exit(EXIT_TIMEOUT)
            print(f"URL Error: {str(e.reason)}", file=sys.stderr)
            sys.exit(EXIT_NON_2XX)
            
        except TimeoutError:
            print(f"Request timed out after {self._timeout} seconds", file=sys.stderr)
            sys.exit(EXIT_TIMEOUT)
