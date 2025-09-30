"""
统一配置管理系统
提供环境变量、配置文件、默认值的统一管理和优先级处理
"""

import os
import yaml
import json
from pathlib import Path
from typing import Any, Dict, Optional, Union, List
from dataclasses import dataclass, field
from enum import Enum
import logging

logger = logging.getLogger(__name__)


class ConfigSource(Enum):
    """配置来源枚举"""
    DEFAULT = "default"
    CONFIG_FILE = "config_file"
    ENVIRONMENT_FILE = "environment_file"
    ENVIRONMENT_VAR = "environment_var"
    RUNTIME = "runtime"


@dataclass
class ConfigValue:
    """配置值包装器，记录来源和优先级"""
    value: Any
    source: ConfigSource
    priority: int = field(init=False)
    
    def __post_init__(self):
        # 设置优先级：数字越大优先级越高
        priority_map = {
            ConfigSource.DEFAULT: 1,
            ConfigSource.CONFIG_FILE: 2,
            ConfigSource.ENVIRONMENT_FILE: 3,
            ConfigSource.ENVIRONMENT_VAR: 4,
            ConfigSource.RUNTIME: 5
        }
        self.priority = priority_map[self.source]


class UnifiedConfigManager:
    """统一配置管理器"""
    
    def __init__(self, 
                 config_dir: str = "configs",
                 environment: Optional[str] = None,
                 config_file: Optional[str] = None):
        """
        初始化统一配置管理器
        
        Args:
            config_dir: 配置文件目录
            environment: 环境名称（dev, prod, staging等）
            config_file: 主配置文件路径
        """
        self.config_dir = Path(config_dir)
        self.environment = environment or os.getenv("ENVIRONMENT", "development")
        self.config_file = config_file
        
        # 配置存储：key -> ConfigValue
        self._config_values: Dict[str, ConfigValue] = {}
        
        # 配置变更监听器
        self._change_listeners: List[callable] = []
        
        # 加载配置
        self._load_all_configs()
    
    def _load_all_configs(self):
        """按优先级加载所有配置"""
        logger.info("开始加载配置...")
        
        # 1. 加载默认配置
        self._load_default_configs()
        
        # 2. 加载主配置文件
        if self.config_file:
            self._load_config_file(self.config_file, ConfigSource.CONFIG_FILE)
        
        # 3. 加载环境特定配置
        self._load_environment_config()
        
        # 4. 加载环境变量
        self._load_environment_variables()
        
        logger.info(f"配置加载完成，共加载 {len(self._config_values)} 个配置项")
    
    def _load_default_configs(self):
        """加载默认配置"""
        defaults = {
            # 应用配置
            "app.name": "MultiAgent-Flow",
            "app.version": "0.1.0",
            "app.debug": False,
            "app.log_level": "INFO",
            
            # 服务器配置
            "server.host": "localhost",
            "server.port": 8000,
            "server.workers": 1,
            "server.reload": False,
            
            # CORS配置
            "cors.allow_origins": ["http://localhost:3000"],
            "cors.allow_credentials": True,
            "cors.allow_methods": ["GET", "POST"],
            "cors.allow_headers": ["Content-Type", "Authorization"],
            "cors.max_age": 600,
            
            # 认证配置
            "auth.enable": True,
            "auth.mode": "api_key",  # jwt, api_key, both
            "auth.jwt_secret": "change-me-in-production",
            "auth.jwt_expiration_hours": 24,
            "auth.api_keys": [],
            
            # 智能体配置
            "agent.default_model": "qianfan",
            "agent.default_temperature": 0.7,
            "agent.default_max_tokens": 4000,
            "agent.timeout": 30,
            
            # 缓存配置
            "cache.enable": True,
            "cache.ttl": 3600,
            "cache.max_size": 1000,
            
            # 日志配置
            "logging.level": "INFO",
            "logging.format": "%(asctime)s - %(name)s - %(levelname)s - %(message)s",
            "logging.file_enabled": True,
            "logging.console_enabled": True,
        }
        
        for key, value in defaults.items():
            self._set_config_value(key, value, ConfigSource.DEFAULT)
    
    def _load_config_file(self, file_path: str, source: ConfigSource):
        """加载配置文件"""
        config_path = Path(file_path)
        if not config_path.exists():
            logger.warning(f"配置文件不存在: {file_path}")
            return
        
        try:
            with open(config_path, 'r', encoding='utf-8') as f:
                if config_path.suffix.lower() in ['.yaml', '.yml']:
                    data = yaml.safe_load(f)
                elif config_path.suffix.lower() == '.json':
                    data = json.load(f)
                else:
                    logger.error(f"不支持的配置文件格式: {config_path.suffix}")
                    return
            
            # 扁平化嵌套字典
            flat_config = self._flatten_dict(data)
            
            for key, value in flat_config.items():
                self._set_config_value(key, value, source)
            
            logger.info(f"成功加载配置文件: {file_path}")
            
        except Exception as e:
            logger.error(f"加载配置文件失败 {file_path}: {str(e)}")
    
    def _load_environment_config(self):
        """加载环境特定配置"""
        env_config_path = self.config_dir / "environments" / f"{self.environment}.yaml"
        if env_config_path.exists():
            self._load_config_file(str(env_config_path), ConfigSource.ENVIRONMENT_FILE)
        else:
            logger.warning(f"环境配置文件不存在: {env_config_path}")
    
    def _load_environment_variables(self):
        """加载环境变量"""
        # 定义环境变量映射
        env_mappings = {
            "ENVIRONMENT": "app.environment",
            "DEBUG": "app.debug",
            "LOG_LEVEL": "app.log_level",
            "HOST": "server.host",
            "PORT": "server.port",
            "WORKERS": "server.workers",
            "ALLOWED_ORIGINS": "cors.allow_origins",
            "ENABLE_AUTH": "auth.enable",
            "AUTH_MODE": "auth.mode",
            "JWT_SECRET_KEY": "auth.jwt_secret",
            "JWT_EXPIRATION_HOURS": "auth.jwt_expiration_hours",
            "VALID_API_KEYS": "auth.api_keys",
        }
        
        for env_var, config_key in env_mappings.items():
            env_value = os.getenv(env_var)
            if env_value is not None:
                # 类型转换
                converted_value = self._convert_env_value(env_value, config_key)
                self._set_config_value(config_key, converted_value, ConfigSource.ENVIRONMENT_VAR)
    
    def _convert_env_value(self, value: str, config_key: str) -> Any:
        """转换环境变量值到适当的类型"""
        # 布尔值转换
        if config_key in ["app.debug", "auth.enable", "server.reload"]:
            return value.lower() in ("true", "1", "yes", "on")
        
        # 整数转换
        if config_key in ["server.port", "server.workers", "auth.jwt_expiration_hours", "cache.ttl"]:
            try:
                return int(value)
            except ValueError:
                logger.warning(f"无法将环境变量 {config_key} 转换为整数: {value}")
                return value
        
        # 浮点数转换
        if config_key in ["agent.default_temperature"]:
            try:
                return float(value)
            except ValueError:
                logger.warning(f"无法将环境变量 {config_key} 转换为浮点数: {value}")
                return value
        
        # 列表转换（逗号分隔）
        if config_key in ["cors.allow_origins", "auth.api_keys"]:
            return [item.strip() for item in value.split(",") if item.strip()]
        
        return value
    
    def _flatten_dict(self, data: Dict[str, Any], parent_key: str = "", sep: str = ".") -> Dict[str, Any]:
        """扁平化嵌套字典"""
        items = []
        for key, value in data.items():
            new_key = f"{parent_key}{sep}{key}" if parent_key else key
            if isinstance(value, dict):
                items.extend(self._flatten_dict(value, new_key, sep).items())
            else:
                items.append((new_key, value))
        return dict(items)
    
    def _set_config_value(self, key: str, value: Any, source: ConfigSource):
        """设置配置值（考虑优先级）"""
        config_value = ConfigValue(value, source)
        
        # 如果已存在配置且新配置优先级不高，则不覆盖
        if key in self._config_values:
            existing = self._config_values[key]
            if config_value.priority <= existing.priority:
                return
        
        old_value = self._config_values.get(key)
        self._config_values[key] = config_value
        
        # 通知监听器
        if old_value and old_value.value != value:
            self._notify_change_listeners(key, old_value.value, value)
    
    def get(self, key: str, default: Any = None) -> Any:
        """获取配置值"""
        if key in self._config_values:
            return self._config_values[key].value
        return default
    
    def set(self, key: str, value: Any):
        """运行时设置配置值"""
        self._set_config_value(key, value, ConfigSource.RUNTIME)
    
    def get_source(self, key: str) -> Optional[ConfigSource]:
        """获取配置值的来源"""
        if key in self._config_values:
            return self._config_values[key].source
        return None
    
    def get_all_with_prefix(self, prefix: str) -> Dict[str, Any]:
        """获取指定前缀的所有配置"""
        result = {}
        for key, config_value in self._config_values.items():
            if key.startswith(prefix):
                # 移除前缀
                short_key = key[len(prefix):].lstrip(".")
                result[short_key] = config_value.value
        return result
    
    def add_change_listener(self, listener: callable):
        """添加配置变更监听器"""
        self._change_listeners.append(listener)
    
    def remove_change_listener(self, listener: callable):
        """移除配置变更监听器"""
        if listener in self._change_listeners:
            self._change_listeners.remove(listener)
    
    def _notify_change_listeners(self, key: str, old_value: Any, new_value: Any):
        """通知配置变更监听器"""
        for listener in self._change_listeners:
            try:
                listener(key, old_value, new_value)
            except Exception as e:
                logger.error(f"配置变更监听器执行失败: {str(e)}")
    
    def reload(self):
        """重新加载所有配置"""
        self._config_values.clear()
        self._load_all_configs()
        logger.info("配置重新加载完成")
    
    def to_dict(self) -> Dict[str, Any]:
        """导出所有配置为字典"""
        return {key: config_value.value for key, config_value in self._config_values.items()}
    
    def get_config_summary(self) -> Dict[str, Dict[str, Any]]:
        """获取配置摘要（包含来源信息）"""
        summary = {}
        for key, config_value in self._config_values.items():
            summary[key] = {
                "value": config_value.value,
                "source": config_value.source.value,
                "priority": config_value.priority
            }
        return summary


# 全局配置管理器实例
_global_config_manager: Optional[UnifiedConfigManager] = None


def get_config_manager() -> UnifiedConfigManager:
    """获取全局配置管理器实例"""
    global _global_config_manager
    if _global_config_manager is None:
        _global_config_manager = UnifiedConfigManager()
    return _global_config_manager


def init_config_manager(config_dir: str = "configs", 
                       environment: Optional[str] = None,
                       config_file: Optional[str] = None) -> UnifiedConfigManager:
    """初始化全局配置管理器"""
    global _global_config_manager
    _global_config_manager = UnifiedConfigManager(config_dir, environment, config_file)
    return _global_config_manager


def get_config(key: str, default: Any = None) -> Any:
    """获取配置值的便捷函数"""
    return get_config_manager().get(key, default)


def set_config(key: str, value: Any):
    """设置配置值的便捷函数"""
    get_config_manager().set(key, value)