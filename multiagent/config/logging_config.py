"""日志配置类"""

from dataclasses import dataclass, field
from typing import Dict, Any, Optional
from .base_config import BaseConfig


@dataclass
class LoggingConfig(BaseConfig):
    """日志配置类"""
    
    # 基本日志配置
    level: str = "INFO"
    format: str = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
    date_format: str = "%Y-%m-%d %H:%M:%S"
    
    # 文件日志配置
    log_to_file: bool = True
    log_file: Optional[str] = None
    log_dir: str = "logs"
    max_file_size: int = 10 * 1024 * 1024  # 10MB
    backup_count: int = 5
    
    # 控制台日志配置
    log_to_console: bool = True
    console_level: Optional[str] = None
    
    # 组件特定配置
    agent_log_level: Optional[str] = None
    tool_log_level: Optional[str] = None
    
    # 功能开关
    log_conversations: bool = True
    log_tool_execution: bool = True
    log_performance: bool = False
    
    # 过滤配置
    filters: Dict[str, Any] = field(default_factory=dict)
    
    def validate(self) -> None:
        """验证配置"""
        valid_levels = ["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"]
        
        if self.level.upper() not in valid_levels:
            raise ValueError(f"Invalid log level: {self.level}")
        
        if self.console_level and self.console_level.upper() not in valid_levels:
            raise ValueError(f"Invalid console log level: {self.console_level}")
        
        if self.agent_log_level and self.agent_log_level.upper() not in valid_levels:
            raise ValueError(f"Invalid agent log level: {self.agent_log_level}")
        
        if self.tool_log_level and self.tool_log_level.upper() not in valid_levels:
            raise ValueError(f"Invalid tool log level: {self.tool_log_level}")
        
        if self.max_file_size <= 0:
            raise ValueError("Max file size must be positive")
        
        if self.backup_count < 0:
            raise ValueError("Backup count cannot be negative")