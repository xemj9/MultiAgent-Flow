"""
统一错误处理系统
提供一致的异常处理、错误响应格式和日志记录
"""

import traceback
import uuid
from datetime import datetime
from typing import Any, Dict, Optional, Union, List
from enum import Enum
import logging
from dataclasses import dataclass, asdict

from fastapi import HTTPException, Request
from fastapi.responses import JSONResponse


class ErrorSeverity(Enum):
    """错误严重程度"""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class ErrorCategory(Enum):
    """错误分类"""
    VALIDATION = "validation"
    AUTHENTICATION = "authentication"
    AUTHORIZATION = "authorization"
    CONFIGURATION = "configuration"
    NETWORK = "network"
    MODEL = "model"
    AGENT = "agent"
    SYSTEM = "system"
    BUSINESS = "business"


@dataclass
class ErrorContext:
    """错误上下文信息"""
    error_id: str
    timestamp: datetime
    category: ErrorCategory
    severity: ErrorSeverity
    message: str
    details: Optional[Dict[str, Any]] = None
    user_id: Optional[str] = None
    request_id: Optional[str] = None
    trace_id: Optional[str] = None
    stack_trace: Optional[str] = None
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典"""
        result = asdict(self)
        result['timestamp'] = self.timestamp.isoformat()
        result['category'] = self.category.value
        result['severity'] = self.severity.value
        return result


class UnifiedError(Exception):
    """统一异常基类"""
    
    def __init__(
        self,
        message: str,
        category: ErrorCategory,
        severity: ErrorSeverity = ErrorSeverity.MEDIUM,
        details: Optional[Dict[str, Any]] = None,
        user_id: Optional[str] = None,
        request_id: Optional[str] = None,
        trace_id: Optional[str] = None,
        original_exception: Optional[Exception] = None
    ):
        super().__init__(message)
        
        self.context = ErrorContext(
            error_id=str(uuid.uuid4()),
            timestamp=datetime.now(),
            category=category,
            severity=severity,
            message=message,
            details=details or {},
            user_id=user_id,
            request_id=request_id,
            trace_id=trace_id,
            stack_trace=traceback.format_exc() if original_exception else None
        )
        
        self.original_exception = original_exception
    
    def to_http_exception(self) -> HTTPException:
        """转换为HTTP异常"""
        status_code_map = {
            ErrorCategory.VALIDATION: 400,
            ErrorCategory.AUTHENTICATION: 401,
            ErrorCategory.AUTHORIZATION: 403,
            ErrorCategory.CONFIGURATION: 500,
            ErrorCategory.NETWORK: 502,
            ErrorCategory.MODEL: 503,
            ErrorCategory.AGENT: 503,
            ErrorCategory.SYSTEM: 500,
            ErrorCategory.BUSINESS: 422
        }
        
        status_code = status_code_map.get(self.context.category, 500)
        
        return HTTPException(
            status_code=status_code,
            detail={
                "error_id": self.context.error_id,
                "message": self.context.message,
                "category": self.context.category.value,
                "severity": self.context.severity.value,
                "timestamp": self.context.timestamp.isoformat(),
                "details": self.context.details
            }
        )


class ErrorHandler:
    """统一错误处理器"""
    
    def __init__(self, logger: Optional[logging.Logger] = None):
        self.logger = logger or logging.getLogger(__name__)
        self._error_callbacks: List[callable] = []
    
    def add_error_callback(self, callback: callable):
        """添加错误回调函数"""
        self._error_callbacks.append(callback)
    
    def handle_error(
        self,
        error: Union[Exception, UnifiedError],
        context: Optional[Dict[str, Any]] = None
    ) -> UnifiedError:
        """处理错误并返回统一错误对象"""
        
        if isinstance(error, UnifiedError):
            unified_error = error
        else:
            # 将普通异常转换为统一错误
            unified_error = self._convert_to_unified_error(error, context)
        
        # 记录错误日志
        self._log_error(unified_error)
        
        # 执行错误回调
        for callback in self._error_callbacks:
            try:
                callback(unified_error)
            except Exception as e:
                self.logger.error(f"错误回调执行失败: {e}")
        
        return unified_error
    
    def _convert_to_unified_error(
        self,
        error: Exception,
        context: Optional[Dict[str, Any]] = None
    ) -> UnifiedError:
        """将普通异常转换为统一错误"""
        
        context = context or {}
        
        # 根据异常类型确定分类和严重程度
        category, severity = self._classify_error(error)
        
        return UnifiedError(
            message=str(error),
            category=category,
            severity=severity,
            details=context,
            user_id=context.get("user_id"),
            request_id=context.get("request_id"),
            trace_id=context.get("trace_id"),
            original_exception=error
        )
    
    def _classify_error(self, error: Exception) -> tuple[ErrorCategory, ErrorSeverity]:
        """分类错误"""
        
        error_type = type(error).__name__
        error_message = str(error).lower()
        
        # 根据异常类型分类
        if "validation" in error_type.lower() or "invalid" in error_message:
            return ErrorCategory.VALIDATION, ErrorSeverity.LOW
        
        if "auth" in error_type.lower() or "unauthorized" in error_message:
            return ErrorCategory.AUTHENTICATION, ErrorSeverity.MEDIUM
        
        if "permission" in error_message or "forbidden" in error_message:
            return ErrorCategory.AUTHORIZATION, ErrorSeverity.MEDIUM
        
        if "config" in error_type.lower() or "configuration" in error_message:
            return ErrorCategory.CONFIGURATION, ErrorSeverity.HIGH
        
        if "network" in error_type.lower() or "connection" in error_message:
            return ErrorCategory.NETWORK, ErrorSeverity.MEDIUM
        
        if "model" in error_message or "api" in error_message:
            return ErrorCategory.MODEL, ErrorSeverity.MEDIUM
        
        if "agent" in error_message:
            return ErrorCategory.AGENT, ErrorSeverity.MEDIUM
        
        # 默认分类
        return ErrorCategory.SYSTEM, ErrorSeverity.HIGH
    
    def _log_error(self, error: UnifiedError):
        """记录错误日志"""
        
        log_level_map = {
            ErrorSeverity.LOW: logging.WARNING,
            ErrorSeverity.MEDIUM: logging.ERROR,
            ErrorSeverity.HIGH: logging.ERROR,
            ErrorSeverity.CRITICAL: logging.CRITICAL
        }
        
        log_level = log_level_map.get(error.context.severity, logging.ERROR)
        
        log_message = (
            f"[{error.context.error_id}] {error.context.category.value.upper()}: "
            f"{error.context.message}"
        )
        
        extra_info = {
            "error_id": error.context.error_id,
            "category": error.context.category.value,
            "severity": error.context.severity.value,
            "user_id": error.context.user_id,
            "request_id": error.context.request_id,
            "trace_id": error.context.trace_id,
            "details": error.context.details
        }
        
        self.logger.log(log_level, log_message, extra=extra_info)
        
        # 如果有堆栈跟踪，单独记录
        if error.context.stack_trace:
            self.logger.debug(f"Stack trace for {error.context.error_id}:\n{error.context.stack_trace}")


class WebErrorHandler:
    """Web层错误处理器"""
    
    def __init__(self, error_handler: ErrorHandler, debug_mode: bool = False):
        self.error_handler = error_handler
        self.debug_mode = debug_mode
    
    async def handle_http_error(self, request: Request, exc: Exception) -> JSONResponse:
        """处理HTTP错误"""
        
        # 从请求中提取上下文信息
        context = {
            "request_id": getattr(request.state, "request_id", None),
            "user_id": getattr(request.state, "user_id", None),
            "path": str(request.url.path),
            "method": request.method,
            "client_ip": request.client.host if request.client else None
        }
        
        # 处理错误
        unified_error = self.error_handler.handle_error(exc, context)
        
        # 构建响应
        response_data = {
            "success": False,
            "error": {
                "id": unified_error.context.error_id,
                "message": unified_error.context.message,
                "category": unified_error.context.category.value,
                "timestamp": unified_error.context.timestamp.isoformat()
            }
        }
        
        # 调试模式下包含更多信息
        if self.debug_mode:
            response_data["error"]["details"] = unified_error.context.details
            response_data["error"]["severity"] = unified_error.context.severity.value
            if unified_error.context.stack_trace:
                response_data["error"]["stack_trace"] = unified_error.context.stack_trace
        
        # 确定HTTP状态码
        http_exception = unified_error.to_http_exception()
        
        return JSONResponse(
            status_code=http_exception.status_code,
            content=response_data
        )


# 全局错误处理器实例
_global_error_handler: Optional[ErrorHandler] = None


def get_error_handler() -> ErrorHandler:
    """获取全局错误处理器"""
    global _global_error_handler
    if _global_error_handler is None:
        _global_error_handler = ErrorHandler()
    return _global_error_handler


def init_error_handler(logger: Optional[logging.Logger] = None) -> ErrorHandler:
    """初始化全局错误处理器"""
    global _global_error_handler
    _global_error_handler = ErrorHandler(logger)
    return _global_error_handler


# 便捷函数
def handle_error(
    error: Union[Exception, UnifiedError],
    context: Optional[Dict[str, Any]] = None
) -> UnifiedError:
    """处理错误的便捷函数"""
    return get_error_handler().handle_error(error, context)


def create_validation_error(
    message: str,
    field: Optional[str] = None,
    value: Optional[Any] = None,
    **kwargs
) -> UnifiedError:
    """创建验证错误"""
    details = {}
    if field:
        details["field"] = field
    if value is not None:
        details["value"] = str(value)
    
    return UnifiedError(
        message=message,
        category=ErrorCategory.VALIDATION,
        severity=ErrorSeverity.LOW,
        details=details,
        **kwargs
    )


def create_auth_error(message: str, **kwargs) -> UnifiedError:
    """创建认证错误"""
    return UnifiedError(
        message=message,
        category=ErrorCategory.AUTHENTICATION,
        severity=ErrorSeverity.MEDIUM,
        **kwargs
    )


def create_config_error(message: str, **kwargs) -> UnifiedError:
    """创建配置错误"""
    return UnifiedError(
        message=message,
        category=ErrorCategory.CONFIGURATION,
        severity=ErrorSeverity.HIGH,
        **kwargs
    )