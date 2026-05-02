"""
Model implementations (offline stub and real API).
"""

from fc_agent.models.base import (
    BaseModel,
    ChatMessage,
    FunctionCall,
    MessageRole,
    ModelResponse,
)
from fc_agent.models.stub_model import StubModel
from fc_agent.models.real_model import RealModel

__all__ = [
    "BaseModel",
    "ChatMessage",
    "FunctionCall",
    "MessageRole",
    "ModelResponse",
    "StubModel",
    "RealModel",
]
