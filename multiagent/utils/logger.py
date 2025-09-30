"""Logging utilities for MultiAgent-Flow."""

import logging
import sys
from pathlib import Path
from typing import Optional

# 导入统一的日志管理器
from .logging_config import get_logger as get_unified_logger, setup_logging, LoggingConfig


def get_logger(name: str, level: Optional[str] = None, log_file: Optional[str] = None) -> logging.Logger:
    """Get a configured logger using unified logging system.
    
    Args:
        name: Logger name
        level: Logging level (optional, uses global config if not specified)
        log_file: Optional log file path (deprecated, use global config)
        
    Returns:
        Configured logger instance
    """
    # 使用统一的日志系统
    return get_unified_logger(name, level)


def setup_logger(name: str, level: str = "INFO", log_file: Optional[str] = None) -> logging.Logger:
    """设置并获取配置好的日志记录器（get_logger的别名）
    
    Args:
        name: 日志记录器名称
        level: 日志级别
        log_file: 可选的日志文件路径（已弃用）
        
    Returns:
        配置好的日志记录器实例
    """
    return get_logger(name, level, log_file)


def configure_logging(config: Optional[LoggingConfig] = None) -> None:
    """配置全局日志设置
    
    Args:
        config: 日志配置对象
    """
    setup_logging(config)


# 为了向后兼容，保持原有的函数名
setup_logging_legacy = configure_logging