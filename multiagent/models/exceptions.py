"""
模型客户端异常类定义

定义模型调用过程中可能出现的各种异常。
"""

from typing import Optional, Dict, Any


class ModelException(Exception):
    """模型客户端基础异常类"""
    
    def __init__(
        self, 
        message: str, 
        error_code: Optional[str] = None,
        details: Optional[Dict[str, Any]] = None
    ):
        super().__init__(message)
        self.message = message
        self.error_code = error_code
        self.details = details or {}
    
    def __str__(self) -> str:
        if self.error_code:
            return f"[{self.error_code}] {self.message}"
        return self.message


class ConfigurationError(ModelException):
    """配置错误异常"""
    
    def __init__(
        self, 
        message: str, 
        field: Optional[str] = None,
        value: Optional[Any] = None,
        expected: Optional[str] = None,
        **kwargs
    ):
        super().__init__(message, **kwargs)
        self.field = field
        self.value = value
        self.expected = expected
    
    def __str__(self) -> str:
        base_msg = super().__str__()
        if self.field:
            base_msg += f" (field: {self.field}"
            if self.value is not None:
                base_msg += f", value: {self.value}"
            if self.expected:
                base_msg += f", expected: {self.expected}"
            base_msg += ")"
        return base_msg


class ValidationError(ConfigurationError):
    """配置验证错误异常"""
    
    def __init__(
        self, 
        message: str,
        field: Optional[str] = None,
        value: Optional[Any] = None,
        constraint: Optional[str] = None,
        **kwargs
    ):
        super().__init__(
            message, 
            field=field, 
            value=value, 
            expected=constraint,
            error_code="VALIDATION_ERROR",
            **kwargs
        )
        self.constraint = constraint


class AuthenticationError(ModelException):
    """认证错误异常"""
    pass


class RateLimitError(ModelException):
    """速率限制异常"""
    
    def __init__(
        self, 
        message: str, 
        retry_after: Optional[int] = None,
        **kwargs
    ):
        super().__init__(message, **kwargs)
        self.retry_after = retry_after


class QuotaExceededError(ModelException):
    """配额超限异常"""
    pass


class ModelNotFoundError(ModelException):
    """模型不存在异常"""
    pass


class InvalidRequestError(ModelException):
    """无效请求异常"""
    pass


class NetworkError(ModelException):
    """网络错误异常"""
    
    def __init__(
        self, 
        message: str, 
        status_code: Optional[int] = None,
        **kwargs
    ):
        super().__init__(message, **kwargs)
        self.status_code = status_code


class TimeoutError(ModelException):
    """超时异常"""
    pass


class ServerError(ModelException):
    """服务器错误异常"""
    
    def __init__(
        self, 
        message: str, 
        status_code: Optional[int] = None,
        **kwargs
    ):
        super().__init__(message, **kwargs)
        self.status_code = status_code


class ContentFilterError(ModelException):
    """内容过滤异常"""
    pass


class TokenLimitError(ModelException):
    """Token限制异常"""
    
    def __init__(
        self, 
        message: str, 
        max_tokens: Optional[int] = None,
        current_tokens: Optional[int] = None,
        **kwargs
    ):
        super().__init__(message, **kwargs)
        self.max_tokens = max_tokens
        self.current_tokens = current_tokens


class StreamingError(ModelException):
    """流式响应异常"""
    pass


def map_http_error(status_code: int, message: str, details: Optional[Dict[str, Any]] = None) -> ModelException:
    """将HTTP状态码映射为相应的异常类型
    
    Args:
        status_code: HTTP状态码
        message: 错误消息
        details: 错误详情
        
    Returns:
        ModelException: 相应的异常实例
    """
    if status_code == 400:
        return InvalidRequestError(message, error_code="BAD_REQUEST", details=details)
    elif status_code == 401:
        return AuthenticationError(message, error_code="UNAUTHORIZED", details=details)
    elif status_code == 403:
        return AuthenticationError(message, error_code="FORBIDDEN", details=details)
    elif status_code == 404:
        return ModelNotFoundError(message, error_code="NOT_FOUND", details=details)
    elif status_code == 429:
        retry_after = details.get("retry_after") if details else None
        return RateLimitError(message, error_code="RATE_LIMIT", retry_after=retry_after, details=details)
    elif status_code == 500:
        return ServerError(message, error_code="INTERNAL_ERROR", status_code=status_code, details=details)
    elif status_code == 502:
        return ServerError(message, error_code="BAD_GATEWAY", status_code=status_code, details=details)
    elif status_code == 503:
        return ServerError(message, error_code="SERVICE_UNAVAILABLE", status_code=status_code, details=details)
    elif status_code == 504:
        return TimeoutError(message, error_code="GATEWAY_TIMEOUT", details=details)
    else:
        return NetworkError(message, error_code="HTTP_ERROR", status_code=status_code, details=details)