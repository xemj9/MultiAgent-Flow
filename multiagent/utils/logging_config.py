"""统一的日志配置和管理系统"""

import logging
import logging.config
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, Any, Optional, List
from datetime import datetime


@dataclass
class LoggingConfig:
    """统一的日志配置类"""
    
    # 基本配置
    level: str = "INFO"
    format: str = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
    date_format: str = "%Y-%m-%d %H:%M:%S"
    
    # 文件配置
    log_to_file: bool = True
    log_file: Optional[str] = None
    log_dir: str = "logs"
    max_file_size: int = 10 * 1024 * 1024  # 10MB
    backup_count: int = 5
    
    # 控制台配置
    log_to_console: bool = True
    console_level: Optional[str] = None
    
    # 过滤器配置
    filters: Dict[str, Any] = field(default_factory=dict)
    
    # 特定记录器配置
    loggers: Dict[str, Dict[str, Any]] = field(default_factory=dict)
    
    def __post_init__(self):
        """初始化后处理"""
        if self.console_level is None:
            self.console_level = self.level
        
        if self.log_file is None:
            timestamp = datetime.now().strftime("%Y%m%d")
            self.log_file = f"multiagent_{timestamp}.log"


class LoggingManager:
    """统一的日志管理器"""
    
    def __init__(self, config: LoggingConfig = None):
        self.config = config or LoggingConfig()
        self._loggers: Dict[str, logging.Logger] = {}
        self._configured = False
    
    def configure(self) -> None:
        """配置日志系统"""
        if self._configured:
            return
        
        # 创建日志目录
        log_dir = Path(self.config.log_dir)
        log_dir.mkdir(parents=True, exist_ok=True)
        
        # 构建日志配置字典
        config_dict = self._build_config_dict()
        
        # 应用配置
        logging.config.dictConfig(config_dict)
        
        self._configured = True
    
    def _build_config_dict(self) -> Dict[str, Any]:
        """构建日志配置字典"""
        config_dict = {
            'version': 1,
            'disable_existing_loggers': False,
            'formatters': {
                'standard': {
                    'format': self.config.format,
                    'datefmt': self.config.date_format
                }
            },
            'handlers': {},
            'loggers': {},
            'root': {
                'level': self.config.level,
                'handlers': []
            }
        }
        
        # 添加控制台处理器
        if self.config.log_to_console:
            config_dict['handlers']['console'] = {
                'class': 'logging.StreamHandler',
                'level': self.config.console_level,
                'formatter': 'standard',
                'stream': 'ext://sys.stdout'
            }
            config_dict['root']['handlers'].append('console')
        
        # 添加文件处理器
        if self.config.log_to_file:
            log_file_path = Path(self.config.log_dir) / self.config.log_file
            config_dict['handlers']['file'] = {
                'class': 'logging.handlers.RotatingFileHandler',
                'level': self.config.level,
                'formatter': 'standard',
                'filename': str(log_file_path),
                'maxBytes': self.config.max_file_size,
                'backupCount': self.config.backup_count,
                'encoding': 'utf-8'
            }
            config_dict['root']['handlers'].append('file')
        
        # 添加特定记录器配置
        for logger_name, logger_config in self.config.loggers.items():
            config_dict['loggers'][logger_name] = logger_config
        
        return config_dict
    
    def get_logger(self, name: str, level: Optional[str] = None) -> logging.Logger:
        """获取配置好的日志记录器"""
        if not self._configured:
            self.configure()
        
        if name in self._loggers:
            return self._loggers[name]
        
        logger = logging.getLogger(name)
        
        # 设置特定级别
        if level:
            logger.setLevel(getattr(logging, level.upper()))
        
        self._loggers[name] = logger
        return logger
    
    def update_config(self, **kwargs) -> None:
        """更新日志配置"""
        for key, value in kwargs.items():
            if hasattr(self.config, key):
                setattr(self.config, key, value)
        
        # 重新配置
        self._configured = False
        self.configure()
    
    def add_logger_config(self, name: str, config: Dict[str, Any]) -> None:
        """添加特定记录器配置"""
        self.config.loggers[name] = config
        
        # 重新配置
        self._configured = False
        self.configure()


# 全局日志管理器实例
_global_logging_manager: Optional[LoggingManager] = None


def get_logging_manager() -> LoggingManager:
    """获取全局日志管理器"""
    global _global_logging_manager
    if _global_logging_manager is None:
        _global_logging_manager = LoggingManager()
    return _global_logging_manager


def setup_logging(config: LoggingConfig = None) -> LoggingManager:
    """设置全局日志系统"""
    global _global_logging_manager
    _global_logging_manager = LoggingManager(config)
    _global_logging_manager.configure()
    return _global_logging_manager


def get_logger(name: str, level: Optional[str] = None) -> logging.Logger:
    """获取统一配置的日志记录器"""
    manager = get_logging_manager()
    return manager.get_logger(name, level)