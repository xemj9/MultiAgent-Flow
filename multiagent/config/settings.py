"""Configuration settings for MultiAgent-Flow."""

from typing import Any, Dict, List, Optional
from pathlib import Path
from .base_config import ConfigManager
from .agent_config import AgentConfig
from .tool_config import ToolConfig
from .logging_config import LoggingConfig


class Settings(ConfigManager):
    """全局设置管理器，继承自ConfigManager"""
    
    def __init__(self, config_dir: str = "configs"):
        super().__init__(config_dir)
        self._logging_config: Optional[LoggingConfig] = None
    
    def load_agent_config(self, config_name: str) -> AgentConfig:
        """加载智能体配置"""
        return self.load_config("agents", config_name, AgentConfig)
    
    def load_tool_config(self, config_name: str) -> ToolConfig:
        """加载工具配置"""
        return self.load_config("tools", config_name, ToolConfig)
    
    def load_logging_config(self, config_name: str = "default") -> LoggingConfig:
        """加载日志配置"""
        if self._logging_config is None:
            try:
                self._logging_config = self.load_config("logging", config_name, LoggingConfig)
            except FileNotFoundError:
                # 如果没有找到配置文件，使用默认配置
                self._logging_config = LoggingConfig()
        return self._logging_config
    
    def save_agent_config(self, config_name: str, config: AgentConfig) -> None:
        """保存智能体配置"""
        self.save_config("agents", config_name, config)
    
    def save_tool_config(self, config_name: str, config: ToolConfig) -> None:
        """保存工具配置"""
        self.save_config("tools", config_name, config)
    
    def save_logging_config(self, config_name: str, config: LoggingConfig) -> None:
        """保存日志配置"""
        self.save_config("logging", config_name, config)
        self._logging_config = config
    
    def list_agent_configs(self) -> List[str]:
        """列出可用的智能体配置"""
        return self.list_configs("agents")
    
    def list_tool_configs(self) -> List[str]:
        """列出可用的工具配置"""
        return self.list_configs("tools")
    
    def list_logging_configs(self) -> List[str]:
        """列出可用的日志配置"""
        return self.list_configs("logging")
    
    def get_default_agent_config(self) -> AgentConfig:
        """获取默认智能体配置"""
        return self.get_default_config(AgentConfig)
    
    def get_default_tool_config(self) -> ToolConfig:
        """获取默认工具配置"""
        return self.get_default_config(ToolConfig)
    
    def get_default_logging_config(self) -> LoggingConfig:
        """获取默认日志配置"""
        return self.get_default_config(LoggingConfig)