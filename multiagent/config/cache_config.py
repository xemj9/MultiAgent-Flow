"""缓存配置模块"""

from dataclasses import dataclass, field
from typing import Dict, Any, Optional, List
from enum import Enum

from .base_config import BaseConfig


class CacheType(Enum):
    """缓存类型枚举"""
    MEMORY = "memory"
    REDIS = "redis"
    FILE = "file"
    HYBRID = "hybrid"


class EvictionPolicy(Enum):
    """淘汰策略枚举"""
    LRU = "lru"  # 最近最少使用
    LFU = "lfu"  # 最少使用频率
    FIFO = "fifo"  # 先进先出
    RANDOM = "random"  # 随机


@dataclass
class CacheConfig(BaseConfig):
    """缓存配置类"""
    
    # 基本配置
    cache_type: CacheType = CacheType.MEMORY
    enabled: bool = True
    
    # 容量配置
    max_size: int = 1000  # 最大条目数
    max_memory: Optional[int] = None  # 最大内存使用（字节）
    
    # TTL配置
    default_ttl: Optional[float] = 3600  # 默认TTL（秒）
    max_ttl: Optional[float] = 86400  # 最大TTL（秒）
    
    # 淘汰策略
    eviction_policy: EvictionPolicy = EvictionPolicy.LRU
    
    # 清理配置
    cleanup_interval: float = 300  # 清理间隔（秒）
    cleanup_batch_size: int = 100  # 批量清理大小
    
    # 键配置
    key_prefix: str = ""
    key_separator: str = ":"
    hash_long_keys: bool = True
    max_key_length: int = 250
    
    # 统计配置
    enable_stats: bool = True
    stats_interval: float = 60  # 统计间隔（秒）
    
    # Redis配置（如果使用Redis）
    redis_host: str = "localhost"
    redis_port: int = 6379
    redis_db: int = 0
    redis_password: Optional[str] = None
    redis_connection_pool_size: int = 10
    
    # 文件缓存配置（如果使用文件缓存）
    file_cache_dir: str = "cache"
    file_cache_mode: int = 0o755
    
    # 高级配置
    compression_enabled: bool = False
    compression_threshold: int = 1024  # 压缩阈值（字节）
    serialization_format: str = "pickle"  # pickle, json, msgpack
    
    # 预热配置
    preload_enabled: bool = False
    preload_keys: List[str] = field(default_factory=list)
    
    # 监控配置
    monitoring_enabled: bool = True
    alert_on_high_miss_rate: bool = True
    miss_rate_threshold: float = 0.8
    
    def validate(self) -> None:
        """验证配置"""
        if self.max_size <= 0:
            raise ValueError("max_size must be positive")
        
        if self.default_ttl is not None and self.default_ttl <= 0:
            raise ValueError("default_ttl must be positive")
        
        if self.max_ttl is not None and self.max_ttl <= 0:
            raise ValueError("max_ttl must be positive")
        
        if self.default_ttl and self.max_ttl and self.default_ttl > self.max_ttl:
            raise ValueError("default_ttl cannot be greater than max_ttl")
        
        if self.cleanup_interval <= 0:
            raise ValueError("cleanup_interval must be positive")
        
        if self.cleanup_batch_size <= 0:
            raise ValueError("cleanup_batch_size must be positive")
        
        if self.max_key_length <= 0:
            raise ValueError("max_key_length must be positive")
        
        if self.stats_interval <= 0:
            raise ValueError("stats_interval must be positive")
        
        # Redis配置验证
        if self.cache_type == CacheType.REDIS:
            if not self.redis_host:
                raise ValueError("redis_host is required for Redis cache")
            if self.redis_port <= 0 or self.redis_port > 65535:
                raise ValueError("redis_port must be between 1 and 65535")
            if self.redis_db < 0:
                raise ValueError("redis_db must be non-negative")
            if self.redis_connection_pool_size <= 0:
                raise ValueError("redis_connection_pool_size must be positive")
        
        # 文件缓存配置验证
        if self.cache_type == CacheType.FILE:
            if not self.file_cache_dir:
                raise ValueError("file_cache_dir is required for file cache")
        
        # 压缩配置验证
        if self.compression_threshold <= 0:
            raise ValueError("compression_threshold must be positive")
        
        # 序列化格式验证
        if self.serialization_format not in ["pickle", "json", "msgpack"]:
            raise ValueError("serialization_format must be one of: pickle, json, msgpack")
        
        # 监控配置验证
        if self.miss_rate_threshold < 0 or self.miss_rate_threshold > 1:
            raise ValueError("miss_rate_threshold must be between 0 and 1")
    
    def get_cache_settings(self) -> Dict[str, Any]:
        """获取缓存设置字典"""
        return {
            "cache_type": self.cache_type.value,
            "enabled": self.enabled,
            "max_size": self.max_size,
            "max_memory": self.max_memory,
            "default_ttl": self.default_ttl,
            "max_ttl": self.max_ttl,
            "eviction_policy": self.eviction_policy.value,
            "cleanup_interval": self.cleanup_interval,
            "cleanup_batch_size": self.cleanup_batch_size,
            "key_prefix": self.key_prefix,
            "key_separator": self.key_separator,
            "hash_long_keys": self.hash_long_keys,
            "max_key_length": self.max_key_length,
            "enable_stats": self.enable_stats,
            "stats_interval": self.stats_interval,
            "compression_enabled": self.compression_enabled,
            "compression_threshold": self.compression_threshold,
            "serialization_format": self.serialization_format,
            "monitoring_enabled": self.monitoring_enabled,
        }
    
    def get_redis_settings(self) -> Dict[str, Any]:
        """获取Redis设置"""
        if self.cache_type != CacheType.REDIS:
            return {}
        
        return {
            "host": self.redis_host,
            "port": self.redis_port,
            "db": self.redis_db,
            "password": self.redis_password,
            "connection_pool_size": self.redis_connection_pool_size,
        }
    
    def get_file_settings(self) -> Dict[str, Any]:
        """获取文件缓存设置"""
        if self.cache_type != CacheType.FILE:
            return {}
        
        return {
            "cache_dir": self.file_cache_dir,
            "mode": self.file_cache_mode,
        }


@dataclass
class ToolCacheConfig(CacheConfig):
    """工具缓存配置"""
    
    # 工具特定配置
    cache_tool_results: bool = True
    cache_tool_metadata: bool = True
    tool_result_ttl: Optional[float] = 1800  # 30分钟
    tool_metadata_ttl: Optional[float] = 3600  # 1小时
    
    # 缓存策略
    cache_by_input_hash: bool = True
    cache_by_tool_version: bool = True
    ignore_cache_for_tools: List[str] = field(default_factory=list)
    
    def validate(self) -> None:
        """验证工具缓存配置"""
        super().validate()
        
        if self.tool_result_ttl is not None and self.tool_result_ttl <= 0:
            raise ValueError("tool_result_ttl must be positive")
        
        if self.tool_metadata_ttl is not None and self.tool_metadata_ttl <= 0:
            raise ValueError("tool_metadata_ttl must be positive")


@dataclass
class ModelCacheConfig(CacheConfig):
    """模型缓存配置"""
    
    # 模型特定配置
    cache_model_responses: bool = True
    cache_embeddings: bool = True
    model_response_ttl: Optional[float] = 3600  # 1小时
    embedding_ttl: Optional[float] = 86400  # 24小时
    
    # 缓存策略
    cache_by_prompt_hash: bool = True
    cache_by_model_params: bool = True
    ignore_cache_for_models: List[str] = field(default_factory=list)
    
    # 响应缓存配置
    cache_streaming_responses: bool = False
    max_response_size: int = 1024 * 1024  # 1MB
    
    def validate(self) -> None:
        """验证模型缓存配置"""
        super().validate()
        
        if self.model_response_ttl is not None and self.model_response_ttl <= 0:
            raise ValueError("model_response_ttl must be positive")
        
        if self.embedding_ttl is not None and self.embedding_ttl <= 0:
            raise ValueError("embedding_ttl must be positive")
        
        if self.max_response_size <= 0:
            raise ValueError("max_response_size must be positive")


@dataclass
class AgentCacheConfig(CacheConfig):
    """智能体缓存配置"""
    
    # 智能体特定配置
    cache_agent_responses: bool = True
    cache_conversation_history: bool = True
    agent_response_ttl: Optional[float] = 1800  # 30分钟
    conversation_ttl: Optional[float] = 7200  # 2小时
    
    # 缓存策略
    cache_by_input_hash: bool = True
    cache_by_agent_config: bool = True
    ignore_cache_for_agents: List[str] = field(default_factory=list)
    
    # 会话缓存配置
    max_conversation_length: int = 100
    conversation_cleanup_interval: float = 3600  # 1小时
    
    def validate(self) -> None:
        """验证智能体缓存配置"""
        super().validate()
        
        if self.agent_response_ttl is not None and self.agent_response_ttl <= 0:
            raise ValueError("agent_response_ttl must be positive")
        
        if self.conversation_ttl is not None and self.conversation_ttl <= 0:
            raise ValueError("conversation_ttl must be positive")
        
        if self.max_conversation_length <= 0:
            raise ValueError("max_conversation_length must be positive")
        
        if self.conversation_cleanup_interval <= 0:
            raise ValueError("conversation_cleanup_interval must be positive")