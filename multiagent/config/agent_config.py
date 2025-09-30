"""Agent configuration classes."""

from dataclasses import dataclass, field
from typing import Dict, Any, Optional, List
from .base_config import BaseConfig


@dataclass
class AgentConfig(BaseConfig):
    """智能体配置类"""
    
    # 模型配置
    model_provider: str = "openai"  # openai, baidu_qianfan, baidu_aip
    model_name: str = "gpt-3.5-turbo"
    temperature: float = 0.7
    max_tokens: int = 2000
    timeout: int = 30
    
    # 系统提示
    system_prompt: str = "You are a helpful AI assistant."
    
    # 工具配置
    enabled_tools: List[str] = field(default_factory=list)
    tool_configs: Dict[str, Dict[str, Any]] = field(default_factory=dict)
    
    # 行为配置
    max_retries: int = 3
    retry_delay: float = 1.0
    enable_memory: bool = True
    memory_size: int = 100
    
    # 安全配置
    content_filter: bool = True
    rate_limit: Optional[int] = None
    
    # 日志配置（简化，使用统一日志系统）
    log_level: Optional[str] = None  # 如果为None，使用全局配置
    log_conversations: bool = True
    
    # 性能配置
    enable_cache: bool = True
    cache_ttl: int = 3600

    def validate(self) -> None:
        """验证配置"""
        if self.temperature < 0 or self.temperature > 2:
            raise ValueError("Temperature must be between 0 and 2")
        
        if self.max_tokens <= 0:
            raise ValueError("Max tokens must be positive")
        
        if self.timeout <= 0:
            raise ValueError("Timeout must be positive")
        
        if self.max_retries < 0:
            raise ValueError("Max retries cannot be negative")
        
        if self.retry_delay < 0:
            raise ValueError("Retry delay cannot be negative")
        
        if self.memory_size <= 0:
            raise ValueError("Memory size must be positive")
        
        if self.cache_ttl <= 0:
            raise ValueError("Cache TTL must be positive")
        
        # 验证日志级别
        if self.log_level:
            valid_levels = ["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"]
            if self.log_level.upper() not in valid_levels:
                raise ValueError(f"Invalid log level: {self.log_level}")

    def to_dict(self) -> Dict[str, Any]:
        """转换为字典"""
        return {
            "name": self.name,
            "description": self.description,
            "version": self.version,
            "model_provider": self.model_provider,
            "model_name": self.model_name,
            "temperature": self.temperature,
            "max_tokens": self.max_tokens,
            "timeout": self.timeout,
            "system_prompt": self.system_prompt,
            "enabled_tools": self.enabled_tools,
            "tool_configs": self.tool_configs,
            "max_retries": self.max_retries,
            "retry_delay": self.retry_delay,
            "enable_memory": self.enable_memory,
            "memory_size": self.memory_size,
            "content_filter": self.content_filter,
            "rate_limit": self.rate_limit,
            "log_level": self.log_level,
            "log_conversations": self.log_conversations,
            "enable_cache": self.enable_cache,
            "cache_ttl": self.cache_ttl,
            "custom_config": self.custom_config,
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "AgentConfig":
        """从字典创建配置"""
        return cls(**data)
    
    @classmethod
    def from_file(cls, config_path: str) -> "AgentConfig":
        """从文件加载配置"""
        import yaml
        
        config_file = Path(config_path)
        if not config_file.exists():
            raise FileNotFoundError(f"Config file not found: {config_path}")
            
        with open(config_file, 'r', encoding='utf-8') as f:
            if config_file.suffix.lower() == '.yaml' or config_file.suffix.lower() == '.yml':
                data = yaml.safe_load(f)
            elif config_file.suffix.lower() == '.json':
                import json
                data = json.load(f)
            else:
                raise ValueError(f"Unsupported config file format: {config_file.suffix}")
                
        return cls.from_dict(data.get('agent', data))
    
    def save_to_file(self, config_path: str) -> None:
        """保存配置到文件"""
        import yaml
        
        config_file = Path(config_path)
        config_file.parent.mkdir(parents=True, exist_ok=True)
        
        with open(config_file, 'w', encoding='utf-8') as f:
            yaml.dump({"agent": self.to_dict()}, f, default_flow_style=False, allow_unicode=True)
    
    def update(self, **kwargs) -> "AgentConfig":
        """更新配置"""
        for key, value in kwargs.items():
            if hasattr(self, key):
                setattr(self, key, value)
            else:
                self.custom_config[key] = value
        
        self.validate()
        return self
    
    def merge(self, other: "AgentConfig") -> "AgentConfig":
        """合并另一个配置"""
        merged_data = self.to_dict()
        other_data = other.to_dict()
        
        # 合并字典
        for key, value in other_data.items():
            if isinstance(value, dict) and key in merged_data:
                merged_data[key].update(value)
            else:
                merged_data[key] = value
                
        return self.from_dict(merged_data)