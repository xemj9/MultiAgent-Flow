"""
Models package for MultiAgent-Flow framework.

提供统一的模型客户端接口和工厂类。
"""

from .base_client import BaseModelClient
from .response import ModelResponse
from .factory import ModelFactory
from .exceptions import (
    ModelException,
    ConfigurationError,
    AuthenticationError,
    RateLimitError,
    QuotaExceededError,
    ModelNotFoundError,
    InvalidRequestError,
    NetworkError,
    TimeoutError,
    ServerError,
    ContentFilterError,
    TokenLimitError,
    StreamingError,
    ValidationError,
    map_http_error
)

# 尝试导入具体的客户端实现
try:
    from .openai_client import OpenAIClient
    __all_clients__ = ["OpenAIClient"]
except ImportError:
    __all_clients__ = []

try:
    from .qianfan_client import QianfanClient
    __all_clients__.append("QianfanClient")
except ImportError:
    pass

try:
    from .deepseek_client import DeepSeekClient
    __all_clients__.append("DeepSeekClient")
except ImportError:
    pass

__all__ = [
    # 核心类
    "BaseModelClient",
    "ModelResponse", 
    "ModelFactory",
    
    # 异常类
    "ModelException",
    "ConfigurationError",
    "AuthenticationError", 
    "RateLimitError",
    "QuotaExceededError",
    "ModelNotFoundError",
    "InvalidRequestError",
    "NetworkError",
    "TimeoutError",
    "ServerError",
    "ContentFilterError",
    "TokenLimitError",
    "StreamingError",
    "ValidationError",
    "map_http_error",
] + __all_clients__

# 版本信息
__version__ = "0.1.0"