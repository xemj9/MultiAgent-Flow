"""
配置管理模块

提供统一的配置加载和管理功能，支持多种配置源和优先级处理。
"""

from .agent_config import AgentConfig
from .model_config import ModelConfig, ModelProvider
from .tool_config import ToolConfig
from .logging_config import LoggingConfig
from .cache_config import (
    CacheConfig, 
    CacheType, 
    EvictionPolicy,
    ToolCacheConfig,
    ModelCacheConfig,
    AgentCacheConfig
)
from .base_config import ConfigManager
from .settings import Settings
from .unified_config import (
    UnifiedConfigManager,
    ConfigSource,
    ConfigValue,
    get_config_manager,
    init_config_manager,
    get_config,
    set_config
)

# 错误处理组件
from ..utils.error_handler import (
    ErrorHandler,
    WebErrorHandler,
    UnifiedError,
    ErrorSeverity,
    ErrorCategory,
    ErrorContext,
    init_error_handler,
    create_validation_error,
    create_auth_error,
    create_network_error,
    handle_error
)

# 安全错误处理组件
from ..utils.secure_error_handler import (
    SecurityErrorHandler,
    SecurityEvent,
    SecurityEventType,
    SensitiveDataSanitizer,
    SecurityAuditLogger,
    RateLimiter,
    get_secure_error_handler,
    init_secure_error_handler,
    handle_secure_error,
    create_security_validation_error
)

# 改进的缓存组件
from ..utils.improved_cache import (
    ImprovedMemoryCache,
    MemoryMonitor,
    MemoryInfo,
    ImprovedCacheEntry,
    ImprovedCacheStats,
    get_improved_cache_manager,
    cleanup_improved_cache
)

# 向后兼容的配置加载函数
def load_config(config_path: str = "configs", 
                environment: Optional[str] = None,
                config_file: Optional[str] = None,
                auto_reload: bool = False,
                validate_config: bool = True) -> Dict[str, Any]:
    """智能配置加载函数
    
    Args:
        config_path: 配置文件目录路径，默认为 "configs"
        environment: 环境名称（dev, prod, staging等），自动从环境变量获取
        config_file: 主配置文件路径，可选
        auto_reload: 是否启用配置自动重载
        validate_config: 是否验证配置完整性
        
    Returns:
        Dict[str, Any]: 配置字典
        
    Raises:
        ConfigurationError: 配置加载或验证失败时抛出
    """
    import os
    import logging
    from pathlib import Path
    from typing import Optional, Dict, Any
    
    logger = logging.getLogger(__name__)
    
    try:
        # 1. 环境检测
        if environment is None:
            environment = os.getenv("ENVIRONMENT", os.getenv("ENV", "development"))
        
        logger.info(f"正在加载配置，环境: {environment}, 配置目录: {config_path}")
        
        # 2. 配置目录验证
        config_dir = Path(config_path)
        if not config_dir.exists():
            logger.warning(f"配置目录不存在，创建默认目录: {config_dir}")
            config_dir.mkdir(parents=True, exist_ok=True)
            _create_default_config_structure(config_dir)
        
        # 3. 加载基础配置
        config_data = _load_basic_config(config_dir, environment)
        
        # 4. 配置验证
        if validate_config:
            _validate_basic_configuration(config_data)
        
        logger.info(f"配置加载完成，共加载 {len(config_data)} 个配置项")
        
        return config_data
        
    except Exception as e:
        logger.error(f"配置加载失败: {str(e)}")
        # 返回最小配置
        return _get_minimal_config()


def _load_basic_config(config_dir: Path, environment: str) -> Dict[str, Any]:
    """加载基础配置"""
    import yaml
    import json
    
    config_data = {}
    
    # 尝试加载主配置文件
    main_config_files = [
        config_dir / "config.yaml",
        config_dir / "config.yml", 
        config_dir / "config.json",
        config_dir / "main.yaml"
    ]
    
    for config_file in main_config_files:
        if config_file.exists():
            try:
                with open(config_file, 'r', encoding='utf-8') as f:
                    if config_file.suffix in ['.yaml', '.yml']:
                        data = yaml.safe_load(f)
                    else:
                        data = json.load(f)
                    
                    if data:
                        config_data.update(data)
                        break
            except Exception as e:
                logging.warning(f"加载配置文件 {config_file} 失败: {e}")
    
    # 尝试加载环境特定配置
    env_config_files = [
        config_dir / "environments" / f"{environment}.yaml",
        config_dir / "environments" / f"{environment}.yml",
        config_dir / f"{environment}.yaml"
    ]
    
    for env_file in env_config_files:
        if env_file.exists():
            try:
                with open(env_file, 'r', encoding='utf-8') as f:
                    env_data = yaml.safe_load(f)
                    if env_data:
                        config_data.update(env_data)
                        break
            except Exception as e:
                logging.warning(f"加载环境配置文件 {env_file} 失败: {e}")
    
    # 从环境变量覆盖配置
    _override_from_env(config_data)
    
    return config_data


def _override_from_env(config_data: Dict[str, Any]) -> None:
    """从环境变量覆盖配置"""
    import os
    
    # 常见的环境变量映射
    env_mappings = {
        "MODEL_PROVIDER": "model_provider",
        "MODEL_NAME": "model_name", 
        "TEMPERATURE": "temperature",
        "MAX_TOKENS": "max_tokens",
        "SYSTEM_PROMPT": "system_prompt",
        "OPENAI_API_KEY": "openai_api_key",
        "QIANFAN_ACCESS_KEY": "qianfan_access_key",
        "QIANFAN_SECRET_KEY": "qianfan_secret_key",
        "DEEPSEEK_API_KEY": "deepseek_api_key"
    }
    
    for env_key, config_key in env_mappings.items():
        env_value = os.getenv(env_key)
        if env_value is not None:
            # 尝试转换数据类型
            if config_key in ["temperature", "max_tokens"]:
                try:
                    if config_key == "temperature":
                        config_data[config_key] = float(env_value)
                    else:
                        config_data[config_key] = int(env_value)
                except ValueError:
                    config_data[config_key] = env_value
            else:
                config_data[config_key] = env_value


def _create_default_config_structure(config_dir: Path) -> None:
    """创建默认配置目录结构"""
    import yaml
    
    # 创建子目录
    subdirs = ["agents", "models", "tools", "environments"]
    for subdir in subdirs:
        (config_dir / subdir).mkdir(exist_ok=True)
    
    # 创建默认主配置文件
    default_config = {
        "model_provider": "qianfan",
        "model_name": "ERNIE-Bot-turbo",
        "temperature": 0.7,
        "max_tokens": 4000,
        "system_prompt": "你是一个专业的中文AI助手，请用中文回答用户的问题。",
        "enabled_tools": [],
        "enable_cache": True,
        "cache_ttl": 3600
    }
    
    config_file = config_dir / "config.yaml"
    if not config_file.exists():
        with open(config_file, 'w', encoding='utf-8') as f:
            yaml.dump(default_config, f, default_flow_style=False, allow_unicode=True)
    
    # 创建开发环境配置
    dev_config = {
        "model_provider": "qianfan",
        "temperature": 0.8,
        "log_level": "DEBUG"
    }
    
    dev_config_file = config_dir / "environments" / "development.yaml"
    if not dev_config_file.exists():
        with open(dev_config_file, 'w', encoding='utf-8') as f:
            yaml.dump(dev_config, f, default_flow_style=False, allow_unicode=True)


def _validate_basic_configuration(config_data: Dict[str, Any]) -> None:
    """验证基础配置"""
    required_keys = ["model_provider"]
    
    for key in required_keys:
        if key not in config_data:
            logging.warning(f"缺少必需的配置项: {key}")
    
    # 验证数值范围
    if "temperature" in config_data:
        temp = config_data["temperature"]
        if not isinstance(temp, (int, float)) or temp < 0 or temp > 2:
            logging.warning(f"temperature 值无效: {temp}，应在0-2之间")
    
    if "max_tokens" in config_data:
        max_tokens = config_data["max_tokens"]
        if not isinstance(max_tokens, int) or max_tokens <= 0:
            logging.warning(f"max_tokens 值无效: {max_tokens}，应为正整数")


def _get_minimal_config() -> Dict[str, Any]:
    """获取最小配置"""
    return {
        "model_provider": "qianfan",
        "model_name": "ERNIE-Bot-turbo",
        "temperature": 0.7,
        "max_tokens": 4000,
        "system_prompt": "你是一个专业的中文AI助手，请用中文回答用户的问题。",
        "enabled_tools": [],
        "enable_cache": True,
        "cache_ttl": 3600
    }


__all__ = [
    # 配置类
    "AgentConfig",
    "ModelConfig",
    "ModelProvider",
    "ToolConfig",
    "LoggingConfig",
    "CacheConfig",
    "CacheType",
    "EvictionPolicy",
    "ToolCacheConfig",
    "ModelCacheConfig",
    "AgentCacheConfig",
    "ConfigManager",
    "Settings",
    
    # 统一配置管理
    "UnifiedConfigManager",
    "ConfigSource",
    "ConfigValue",
    "get_config_manager",
    "init_config_manager",
    "get_config",
    "set_config",
    
    # 配置加载函数
    "load_config",
    
    # 错误处理
    "ErrorHandler",
    "WebErrorHandler",
    "UnifiedError",
    "ErrorSeverity",
    "ErrorCategory",
    "ErrorContext",
    "init_error_handler",
    "create_validation_error",
    "create_auth_error",
    "create_network_error",
    "handle_error",
    
    # 安全错误处理
    "SecurityErrorHandler",
    "SecurityEvent",
    "SecurityEventType",
    "SensitiveDataSanitizer",
    "SecurityAuditLogger",
    "RateLimiter",
    "get_secure_error_handler",
    "init_secure_error_handler",
    "handle_secure_error",
    "create_security_validation_error",
    
    # 改进的缓存
    "ImprovedMemoryCache",
    "MemoryMonitor",
    "MemoryInfo",
    "ImprovedCacheEntry",
    "ImprovedCacheStats",
    "get_improved_cache_manager",
    "cleanup_improved_cache"
]