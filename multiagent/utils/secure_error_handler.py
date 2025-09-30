"""
安全的错误处理和日志记录系统

解决错误处理中的安全漏洞和信息泄露风险，提供安全的错误响应和审计日志。
"""

import re
import hashlib
import json
import time
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional, Set, Union, Pattern
from dataclasses import dataclass, field
from enum import Enum
import logging
from collections import defaultdict, deque
import threading
import ipaddress

from .error_handler import (
    ErrorHandler, 
    UnifiedError, 
    ErrorCategory, 
    ErrorSeverity,
    ErrorContext
)
from .logging_config import get_logger


class SecurityEventType(Enum):
    """安全事件类型"""
    AUTHENTICATION_FAILURE = "auth_failure"
    AUTHORIZATION_FAILURE = "authz_failure"
    SUSPICIOUS_REQUEST = "suspicious_request"
    RATE_LIMIT_EXCEEDED = "rate_limit_exceeded"
    DATA_VALIDATION_FAILURE = "validation_failure"
    SYSTEM_ERROR = "system_error"
    SECURITY_SCAN_DETECTED = "security_scan"
    INJECTION_ATTEMPT = "injection_attempt"


@dataclass
class SecurityEvent:
    """安全事件"""
    event_id: str
    event_type: SecurityEventType
    timestamp: datetime
    source_ip: Optional[str] = None
    user_id: Optional[str] = None
    request_path: Optional[str] = None
    user_agent: Optional[str] = None
    details: Dict[str, Any] = field(default_factory=dict)
    severity: ErrorSeverity = ErrorSeverity.MEDIUM
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典"""
        return {
            "event_id": self.event_id,
            "event_type": self.event_type.value,
            "timestamp": self.timestamp.isoformat(),
            "source_ip": self.source_ip,
            "user_id": self.user_id,
            "request_path": self.request_path,
            "user_agent": self.user_agent,
            "details": self.details,
            "severity": self.severity.value
        }


class SensitiveDataSanitizer:
    """敏感数据清理器"""
    
    def __init__(self):
        # 敏感信息模式
        self.sensitive_patterns: List[Pattern] = [
            re.compile(r'(?i)(password|pwd|secret|key|token|auth)["\s]*[:=]["\s]*([^\s"]+)', re.IGNORECASE),
            re.compile(r'(?i)(api[_-]?key|access[_-]?token)["\s]*[:=]["\s]*([^\s"]+)', re.IGNORECASE),
            re.compile(r'(?i)(bearer\s+)([a-zA-Z0-9\-._~+/]+=*)', re.IGNORECASE),
            re.compile(r'(?i)(basic\s+)([a-zA-Z0-9+/]+=*)', re.IGNORECASE),
            re.compile(r'(?i)(\b(?:sk|pk)_[a-zA-Z0-9]{20,})', re.IGNORECASE),
            re.compile(r'(?i)([a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,})', re.IGNORECASE),
            re.compile(r'(?i)(\b(?:\d{4}[-\s]?){3}\d{4}\b)', re.IGNORECASE),  # 信用卡号
            re.compile(r'(?i)(\b\d{3}-\d{2}-\d{4}\b)', re.IGNORECASE),  # SSN
        ]
        
        # 系统路径模式
        self.path_patterns: List[Pattern] = [
            re.compile(r'(/[a-zA-Z0-9_\-./]+/[a-zA-Z0-9_\-./]*)', re.IGNORECASE),
            re.compile(r'([C-Z]:\\[a-zA-Z0-9_\-\\./]*)', re.IGNORECASE),
        ]
    
    def sanitize_message(self, message: str) -> str:
        """清理错误消息中的敏感信息"""
        sanitized = message
        
        # 清理敏感信息
        for pattern in self.sensitive_patterns:
            sanitized = pattern.sub(lambda m: f"{m.group(1)}***REDACTED***", sanitized)
        
        # 清理系统路径（保留相对路径结构）
        for pattern in self.path_patterns:
            sanitized = pattern.sub(self._sanitize_path, sanitized)
        
        return sanitized
    
    def _sanitize_path(self, match) -> str:
        """清理路径信息"""
        path = match.group(1)
        
        # 保留文件名，隐藏完整路径
        if '/' in path:
            parts = path.split('/')
            return f".../{parts[-1]}" if parts[-1] else ".../"
        elif '\\' in path:
            parts = path.split('\\')
            return f"...\\{parts[-1]}" if parts[-1] else "...\\"
        
        return path
    
    def sanitize_dict(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """清理字典中的敏感信息"""
        if not isinstance(data, dict):
            return data
        
        sanitized = {}
        sensitive_keys = {
            'password', 'pwd', 'secret', 'key', 'token', 'auth', 'authorization',
            'api_key', 'access_token', 'refresh_token', 'private_key', 'cert'
        }
        
        for key, value in data.items():
            key_lower = key.lower()
            
            if any(sensitive_key in key_lower for sensitive_key in sensitive_keys):
                sanitized[key] = "***REDACTED***"
            elif isinstance(value, str):
                sanitized[key] = self.sanitize_message(value)
            elif isinstance(value, dict):
                sanitized[key] = self.sanitize_dict(value)
            elif isinstance(value, list):
                sanitized[key] = [
                    self.sanitize_dict(item) if isinstance(item, dict)
                    else self.sanitize_message(str(item)) if isinstance(item, str)
                    else item
                    for item in value
                ]
            else:
                sanitized[key] = value
        
        return sanitized


class SecurityAuditLogger:
    """安全审计日志记录器"""
    
    def __init__(self, logger_name: str = "security_audit"):
        self.logger = get_logger(logger_name)
        self.sanitizer = SensitiveDataSanitizer()
        
        # 配置安全日志格式
        security_formatter = logging.Formatter(
            '%(asctime)s - SECURITY - %(levelname)s - %(message)s'
        )
        
        # 创建安全日志处理器
        security_handler = logging.FileHandler('logs/security_audit.log')
        security_handler.setFormatter(security_formatter)
        security_handler.setLevel(logging.WARNING)
        
        self.logger.addHandler(security_handler)
    
    def log_security_event(self, event: SecurityEvent):
        """记录安全事件"""
        # 清理敏感信息
        sanitized_details = self.sanitizer.sanitize_dict(event.details)
        
        log_data = {
            "event_id": event.event_id,
            "event_type": event.event_type.value,
            "timestamp": event.timestamp.isoformat(),
            "source_ip": event.source_ip,
            "user_id": event.user_id,
            "request_path": event.request_path,
            "user_agent": event.user_agent,
            "details": sanitized_details,
            "severity": event.severity.value
        }
        
        # 根据严重程度选择日志级别
        log_level_map = {
            ErrorSeverity.LOW: logging.INFO,
            ErrorSeverity.MEDIUM: logging.WARNING,
            ErrorSeverity.HIGH: logging.ERROR,
            ErrorSeverity.CRITICAL: logging.CRITICAL
        }
        
        log_level = log_level_map.get(event.severity, logging.WARNING)
        
        self.logger.log(
            log_level,
            f"Security Event: {json.dumps(log_data, ensure_ascii=False)}"
        )


class RateLimiter:
    """速率限制器"""
    
    def __init__(self, max_requests: int = 100, window_seconds: int = 3600):
        self.max_requests = max_requests
        self.window_seconds = window_seconds
        self.requests: Dict[str, deque] = defaultdict(deque)
        self.lock = threading.Lock()
    
    def is_allowed(self, identifier: str) -> bool:
        """检查是否允许请求"""
        current_time = time.time()
        
        with self.lock:
            # 清理过期请求
            request_times = self.requests[identifier]
            while request_times and current_time - request_times[0] > self.window_seconds:
                request_times.popleft()
            
            # 检查是否超过限制
            if len(request_times) >= self.max_requests:
                return False
            
            # 记录新请求
            request_times.append(current_time)
            return True
    
    def get_remaining_requests(self, identifier: str) -> int:
        """获取剩余请求数"""
        current_time = time.time()
        
        with self.lock:
            request_times = self.requests[identifier]
            # 清理过期请求
            while request_times and current_time - request_times[0] > self.window_seconds:
                request_times.popleft()
            
            return max(0, self.max_requests - len(request_times))


class SecurityErrorHandler(ErrorHandler):
    """安全的错误处理器"""
    
    def __init__(self, logger: Optional[logging.Logger] = None):
        super().__init__(logger)
        
        self.sanitizer = SensitiveDataSanitizer()
        self.audit_logger = SecurityAuditLogger()
        self.rate_limiter = RateLimiter()
        
        # 安全配置
        self.enable_detailed_errors = False  # 生产环境应为False
        self.max_error_message_length = 500
        self.blocked_ips: Set[str] = set()
        
        # 攻击检测模式
        self.attack_patterns = [
            re.compile(r'(?i)(union|select|insert|update|delete|drop|create|alter)', re.IGNORECASE),
            re.compile(r'(?i)(<script|javascript:|vbscript:|onload=|onerror=)', re.IGNORECASE),
            re.compile(r'(?i)(\.\.\/|\.\.\\|%2e%2e%2f|%2e%2e%5c)', re.IGNORECASE),
            re.compile(r'(?i)(\${|<%|%{)', re.IGNORECASE),
        ]
    
    def handle_error(
        self,
        error: Union[Exception, UnifiedError],
        context: Optional[Dict[str, Any]] = None
    ) -> UnifiedError:
        """安全地处理错误"""
        
        context = context or {}
        
        # 检查IP是否被阻止
        source_ip = context.get("client_ip")
        if source_ip and source_ip in self.blocked_ips:
            return self._create_blocked_ip_error(source_ip)
        
        # 速率限制检查
        rate_limit_key = source_ip or "unknown"
        if not self.rate_limiter.is_allowed(rate_limit_key):
            self._log_security_event(
                SecurityEventType.RATE_LIMIT_EXCEEDED,
                context,
                {"rate_limit_key": rate_limit_key}
            )
            return self._create_rate_limit_error()
        
        # 检测潜在攻击
        self._detect_attacks(context)
        
        # 处理错误
        if isinstance(error, UnifiedError):
            unified_error = error
        else:
            unified_error = self._convert_to_unified_error(error, context)
        
        # 清理敏感信息
        unified_error = self._sanitize_error(unified_error)
        
        # 记录安全相关错误
        if self._is_security_related(unified_error):
            self._log_security_event_from_error(unified_error, context)
        
        # 记录普通错误日志
        self._log_error(unified_error)
        
        return unified_error
    
    def _detect_attacks(self, context: Dict[str, Any]):
        """检测潜在攻击"""
        
        # 检查请求参数
        for key, value in context.items():
            if isinstance(value, str):
                for pattern in self.attack_patterns:
                    if pattern.search(value):
                        self._log_security_event(
                            SecurityEventType.INJECTION_ATTEMPT,
                            context,
                            {
                                "detected_pattern": pattern.pattern,
                                "field": key,
                                "value_hash": hashlib.sha256(value.encode()).hexdigest()[:16]
                            }
                        )
                        break
    
    def _sanitize_error(self, error: UnifiedError) -> UnifiedError:
        """清理错误中的敏感信息"""
        
        # 清理错误消息
        sanitized_message = self.sanitizer.sanitize_message(error.context.message)
        
        # 限制消息长度
        if len(sanitized_message) > self.max_error_message_length:
            sanitized_message = sanitized_message[:self.max_error_message_length] + "..."
        
        # 清理详细信息
        sanitized_details = self.sanitizer.sanitize_dict(error.context.details or {})
        
        # 创建新的错误上下文
        sanitized_context = ErrorContext(
            error_id=error.context.error_id,
            timestamp=error.context.timestamp,
            category=error.context.category,
            severity=error.context.severity,
            message=sanitized_message,
            details=sanitized_details,
            user_id=error.context.user_id,
            request_id=error.context.request_id,
            trace_id=error.context.trace_id,
            stack_trace=None if not self.enable_detailed_errors else error.context.stack_trace
        )
        
        # 创建新的统一错误
        sanitized_error = UnifiedError.__new__(UnifiedError)
        sanitized_error.context = sanitized_context
        sanitized_error.original_exception = error.original_exception
        
        return sanitized_error
    
    def _is_security_related(self, error: UnifiedError) -> bool:
        """判断是否为安全相关错误"""
        security_categories = {
            ErrorCategory.AUTHENTICATION,
            ErrorCategory.AUTHORIZATION,
            ErrorCategory.VALIDATION
        }
        
        return error.context.category in security_categories
    
    def _log_security_event_from_error(self, error: UnifiedError, context: Dict[str, Any]):
        """从错误记录安全事件"""
        
        event_type_map = {
            ErrorCategory.AUTHENTICATION: SecurityEventType.AUTHENTICATION_FAILURE,
            ErrorCategory.AUTHORIZATION: SecurityEventType.AUTHORIZATION_FAILURE,
            ErrorCategory.VALIDATION: SecurityEventType.DATA_VALIDATION_FAILURE
        }
        
        event_type = event_type_map.get(
            error.context.category,
            SecurityEventType.SYSTEM_ERROR
        )
        
        self._log_security_event(event_type, context, {
            "error_id": error.context.error_id,
            "error_message": error.context.message
        })
    
    def _log_security_event(
        self,
        event_type: SecurityEventType,
        context: Dict[str, Any],
        additional_details: Optional[Dict[str, Any]] = None
    ):
        """记录安全事件"""
        
        details = additional_details or {}
        details.update({
            "request_method": context.get("method"),
            "request_headers": context.get("headers", {})
        })
        
        event = SecurityEvent(
            event_id=f"sec_{int(time.time() * 1000)}_{hash(str(context)) % 10000:04d}",
            event_type=event_type,
            timestamp=datetime.now(),
            source_ip=context.get("client_ip"),
            user_id=context.get("user_id"),
            request_path=context.get("path"),
            user_agent=context.get("headers", {}).get("user-agent"),
            details=details,
            severity=self._get_event_severity(event_type)
        )
        
        self.audit_logger.log_security_event(event)
    
    def _get_event_severity(self, event_type: SecurityEventType) -> ErrorSeverity:
        """获取事件严重程度"""
        severity_map = {
            SecurityEventType.AUTHENTICATION_FAILURE: ErrorSeverity.MEDIUM,
            SecurityEventType.AUTHORIZATION_FAILURE: ErrorSeverity.HIGH,
            SecurityEventType.SUSPICIOUS_REQUEST: ErrorSeverity.MEDIUM,
            SecurityEventType.RATE_LIMIT_EXCEEDED: ErrorSeverity.LOW,
            SecurityEventType.DATA_VALIDATION_FAILURE: ErrorSeverity.LOW,
            SecurityEventType.SYSTEM_ERROR: ErrorSeverity.HIGH,
            SecurityEventType.SECURITY_SCAN_DETECTED: ErrorSeverity.HIGH,
            SecurityEventType.INJECTION_ATTEMPT: ErrorSeverity.CRITICAL
        }
        
        return severity_map.get(event_type, ErrorSeverity.MEDIUM)
    
    def _create_rate_limit_error(self) -> UnifiedError:
        """创建速率限制错误"""
        return UnifiedError(
            message="请求过于频繁，请稍后再试",
            category=ErrorCategory.SYSTEM,
            severity=ErrorSeverity.LOW,
            details={"error_type": "rate_limit_exceeded"}
        )
    
    def _create_blocked_ip_error(self, ip: str) -> UnifiedError:
        """创建IP被阻止错误"""
        return UnifiedError(
            message="访问被拒绝",
            category=ErrorCategory.AUTHORIZATION,
            severity=ErrorSeverity.HIGH,
            details={"error_type": "ip_blocked", "blocked_ip": ip}
        )
    
    def block_ip(self, ip: str):
        """阻止IP地址"""
        try:
            # 验证IP地址格式
            ipaddress.ip_address(ip)
            self.blocked_ips.add(ip)
            self.logger.warning(f"IP地址已被阻止: {ip}")
        except ValueError:
            self.logger.error(f"无效的IP地址格式: {ip}")
    
    def unblock_ip(self, ip: str):
        """解除IP地址阻止"""
        if ip in self.blocked_ips:
            self.blocked_ips.remove(ip)
            self.logger.info(f"IP地址已解除阻止: {ip}")


# 全局安全错误处理器实例
_global_secure_error_handler: Optional[SecurityErrorHandler] = None


def get_secure_error_handler() -> SecurityErrorHandler:
    """获取全局安全错误处理器"""
    global _global_secure_error_handler
    if _global_secure_error_handler is None:
        _global_secure_error_handler = SecurityErrorHandler()
    return _global_secure_error_handler


def init_secure_error_handler(
    logger: Optional[logging.Logger] = None,
    enable_detailed_errors: bool = False
) -> SecurityErrorHandler:
    """初始化全局安全错误处理器"""
    global _global_secure_error_handler
    _global_secure_error_handler = SecurityErrorHandler(logger)
    _global_secure_error_handler.enable_detailed_errors = enable_detailed_errors
    return _global_secure_error_handler


# 便捷函数
def handle_secure_error(
    error: Union[Exception, UnifiedError],
    context: Optional[Dict[str, Any]] = None
) -> UnifiedError:
    """安全地处理错误的便捷函数"""
    return get_secure_error_handler().handle_error(error, context)


def create_security_validation_error(
    message: str,
    field: Optional[str] = None,
    **kwargs
) -> UnifiedError:
    """创建安全验证错误"""
    sanitizer = SensitiveDataSanitizer()
    sanitized_message = sanitizer.sanitize_message(message)
    
    details = {}
    if field:
        details["field"] = field
    
    return UnifiedError(
        message=sanitized_message,
        category=ErrorCategory.VALIDATION,
        severity=ErrorSeverity.MEDIUM,
        details=details,
        **kwargs
    )