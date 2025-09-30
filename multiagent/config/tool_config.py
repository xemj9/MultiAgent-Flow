"""工具配置管理。"""

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Union
from enum import Enum
import re

from .base_config import BaseConfig


class ToolType(Enum):
    """工具类型枚举"""
    TEXT_PROCESSING = "text_processing"
    DATA_ANALYSIS = "data_analysis"
    WEB_SCRAPING = "web_scraping"
    API_CLIENT = "api_client"
    FILE_PROCESSING = "file_processing"
    KNOWLEDGE_BASE = "knowledge_base"
    CUSTOM = "custom"


class ToolCategory(Enum):
    """工具类别枚举"""
    CORE = "core"
    EXTENSION = "extension"
    EXPERIMENTAL = "experimental"
    DEPRECATED = "deprecated"


@dataclass
class ToolExecutionConfig:
    """工具执行配置"""
    timeout: float = 30.0
    max_retries: int = 3
    retry_delay: float = 1.0
    max_concurrent: int = 10
    enable_async: bool = True
    
    def validate(self) -> None:
        """验证执行配置"""
        if self.timeout <= 0:
            raise ValueError("Timeout must be positive")
        if self.max_retries < 0:
            raise ValueError("Max retries cannot be negative")
        if self.retry_delay < 0:
            raise ValueError("Retry delay cannot be negative")
        if self.max_concurrent <= 0:
            raise ValueError("Max concurrent must be positive")


@dataclass
class ToolCacheConfig:
    """工具缓存配置"""
    enabled: bool = True
    ttl: int = 3600  # 缓存生存时间（秒）
    max_size: int = 1000  # 最大缓存条目数
    cache_key_pattern: str = "{tool_name}:{method}:{args_hash}"
    
    def validate(self) -> None:
        """验证缓存配置"""
        if self.ttl <= 0:
            raise ValueError("Cache TTL must be positive")
        if self.max_size <= 0:
            raise ValueError("Cache size must be positive")
        if not self.cache_key_pattern:
            raise ValueError("Cache key pattern cannot be empty")


@dataclass
class ToolSecurityConfig:
    """工具安全配置"""
    enable_sandbox: bool = False
    allowed_domains: List[str] = field(default_factory=list)
    blocked_domains: List[str] = field(default_factory=list)
    max_file_size: int = 10 * 1024 * 1024  # 10MB
    allowed_file_types: List[str] = field(default_factory=lambda: ['.txt', '.json', '.csv'])
    enable_rate_limiting: bool = True
    rate_limit_requests: int = 100
    rate_limit_window: int = 3600  # 1小时
    
    def validate(self) -> None:
        """验证安全配置"""
        if self.max_file_size <= 0:
            raise ValueError("Max file size must be positive")
        if self.rate_limit_requests <= 0:
            raise ValueError("Rate limit requests must be positive")
        if self.rate_limit_window <= 0:
            raise ValueError("Rate limit window must be positive")
        
        # 验证域名格式
        domain_pattern = re.compile(r'^[a-zA-Z0-9]([a-zA-Z0-9\-]{0,61}[a-zA-Z0-9])?(\.[a-zA-Z0-9]([a-zA-Z0-9\-]{0,61}[a-zA-Z0-9])?)*$')
        for domain in self.allowed_domains + self.blocked_domains:
            if not domain_pattern.match(domain):
                raise ValueError(f"Invalid domain format: {domain}")


@dataclass
class ToolDependencyConfig:
    """工具依赖配置"""
    required_packages: List[str] = field(default_factory=list)
    optional_packages: List[str] = field(default_factory=list)
    min_python_version: str = "3.8"
    max_python_version: Optional[str] = None
    system_requirements: List[str] = field(default_factory=list)
    
    def validate(self) -> None:
        """验证依赖配置"""
        # 验证Python版本格式
        version_pattern = re.compile(r'^\d+\.\d+(\.\d+)?$')
        if not version_pattern.match(self.min_python_version):
            raise ValueError(f"Invalid Python version format: {self.min_python_version}")
        
        if self.max_python_version and not version_pattern.match(self.max_python_version):
            raise ValueError(f"Invalid Python version format: {self.max_python_version}")
        
        # 验证包名格式
        package_pattern = re.compile(r'^[a-zA-Z0-9]([a-zA-Z0-9\-_]*[a-zA-Z0-9])?$')
        for package in self.required_packages + self.optional_packages:
            # 移除版本号部分进行验证
            package_name = package.split('>=')[0].split('==')[0].split('<=')[0].strip()
            if not package_pattern.match(package_name):
                raise ValueError(f"Invalid package name format: {package_name}")


@dataclass
class ToolConfig(BaseConfig):
    """工具配置类"""
    
    # 基本信息
    tool_type: ToolType = ToolType.CUSTOM
    category: ToolCategory = ToolCategory.EXTENSION
    enabled: bool = True
    available_tools: List[str] = field(default_factory=list)
    
    # 配置设置
    settings: Dict[str, Any] = field(default_factory=dict)
    
    # 执行配置
    execution: ToolExecutionConfig = field(default_factory=ToolExecutionConfig)
    
    # 缓存配置
    cache: ToolCacheConfig = field(default_factory=ToolCacheConfig)
    
    # 日志配置
    log_level: str = "INFO"
    log_format: str = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
    enable_detailed_logging: bool = False
    
    # 安全配置
    security: ToolSecurityConfig = field(default_factory=ToolSecurityConfig)
    
    # 性能配置
    performance: Dict[str, Any] = field(default_factory=dict)
    
    # 依赖配置
    dependencies: ToolDependencyConfig = field(default_factory=ToolDependencyConfig)
    
    # 版本控制
    version: str = "1.0.0"
    compatibility_version: str = "1.0.0"
    
    def validate(self) -> None:
        """验证配置参数"""
        # 验证基本配置
        if not isinstance(self.tool_type, ToolType):
            if isinstance(self.tool_type, str):
                try:
                    self.tool_type = ToolType(self.tool_type)
                except ValueError:
                    raise ValueError(f"Invalid tool type: {self.tool_type}")
        
        if not isinstance(self.category, ToolCategory):
            if isinstance(self.category, str):
                try:
                    self.category = ToolCategory(self.category)
                except ValueError:
                    raise ValueError(f"Invalid tool category: {self.category}")
        
        # 验证日志级别
        valid_levels = ["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"]
        if self.log_level.upper() not in valid_levels:
            raise ValueError(f"Invalid log level: {self.log_level}")
        
        # 验证版本格式
        version_pattern = re.compile(r'^\d+\.\d+\.\d+$')
        if not version_pattern.match(self.version):
            raise ValueError(f"Invalid version format: {self.version}")
        if not version_pattern.match(self.compatibility_version):
            raise ValueError(f"Invalid compatibility version format: {self.compatibility_version}")
        
        # 验证子配置
        self.execution.validate()
        self.cache.validate()
        self.security.validate()
        self.dependencies.validate()
        
        # 验证工具列表
        if self.available_tools:
            tool_name_pattern = re.compile(r'^[a-zA-Z][a-zA-Z0-9_]*$')
            for tool_name in self.available_tools:
                if not tool_name_pattern.match(tool_name):
                    raise ValueError(f"Invalid tool name format: {tool_name}")
    
    def is_compatible_with(self, other_version: str) -> bool:
        """检查版本兼容性
        
        Args:
            other_version: 其他版本号
            
        Returns:
            bool: 是否兼容
        """
        try:
            current_major, current_minor, _ = map(int, self.compatibility_version.split('.'))
            other_major, other_minor, _ = map(int, other_version.split('.'))
            
            # 主版本号必须相同，次版本号向后兼容
            return (current_major == other_major and 
                   current_minor >= other_minor)
        except (ValueError, AttributeError):
            return False
    
    def get_setting(self, key: str, default: Any = None) -> Any:
        """获取设置值"""
        return self.settings.get(key, default)
        
    def set_setting(self, key: str, value: Any) -> None:
        """设置配置值"""
        self.settings[key] = value
        
    def get_security_setting(self, key: str, default: Any = None) -> Any:
        """获取安全设置"""
        return getattr(self.security, key, default)
        
    def get_performance_setting(self, key: str, default: Any = None) -> Any:
        """获取性能设置"""
        return self.performance.get(key, default)
    
    def get_execution_setting(self, key: str, default: Any = None) -> Any:
        """获取执行设置"""
        return getattr(self.execution, key, default)
    
    def get_cache_setting(self, key: str, default: Any = None) -> Any:
        """获取缓存设置"""
        return getattr(self.cache, key, default)
    
    def update_from_metadata(self, metadata: Dict[str, Any]) -> None:
        """从元数据更新配置
        
        Args:
            metadata: 工具元数据
        """
        if 'version' in metadata:
            self.version = metadata['version']
        if 'category' in metadata:
            try:
                self.category = ToolCategory(metadata['category'])
            except ValueError:
                pass
        if 'dependencies' in metadata:
            self.dependencies.required_packages = metadata['dependencies']
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典格式"""
        result = super().to_dict()
        
        # 转换枚举类型
        result['tool_type'] = self.tool_type.value
        result['category'] = self.category.value
        
        # 转换嵌套配置对象
        result['execution'] = {
            'timeout': self.execution.timeout,
            'max_retries': self.execution.max_retries,
            'retry_delay': self.execution.retry_delay,
            'max_concurrent': self.execution.max_concurrent,
            'enable_async': self.execution.enable_async
        }
        
        result['cache'] = {
            'enabled': self.cache.enabled,
            'ttl': self.cache.ttl,
            'max_size': self.cache.max_size,
            'cache_key_pattern': self.cache.cache_key_pattern
        }
        
        result['security'] = {
            'enable_sandbox': self.security.enable_sandbox,
            'allowed_domains': self.security.allowed_domains,
            'blocked_domains': self.security.blocked_domains,
            'max_file_size': self.security.max_file_size,
            'allowed_file_types': self.security.allowed_file_types,
            'enable_rate_limiting': self.security.enable_rate_limiting,
            'rate_limit_requests': self.security.rate_limit_requests,
            'rate_limit_window': self.security.rate_limit_window
        }
        
        result['dependencies'] = {
            'required_packages': self.dependencies.required_packages,
            'optional_packages': self.dependencies.optional_packages,
            'min_python_version': self.dependencies.min_python_version,
            'max_python_version': self.dependencies.max_python_version,
            'system_requirements': self.dependencies.system_requirements
        }
        
        return result