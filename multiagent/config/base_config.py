"""Base configuration classes for MultiAgent-Flow."""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Dict, Any, Optional, Type, TypeVar
from pathlib import Path
import yaml
import json

T = TypeVar('T', bound='BaseConfig')


@dataclass
class BaseConfig(ABC):
    """配置基类，提供统一的配置接口"""
    
    # 基本信息
    name: str = ""
    description: str = ""
    version: str = "1.0.0"
    
    # 自定义配置
    custom_config: Dict[str, Any] = field(default_factory=dict)
    
    def __post_init__(self):
        """初始化后处理"""
        self.validate()
    
    @abstractmethod
    def validate(self) -> None:
        """验证配置参数，子类必须实现"""
        pass
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典"""
        result = {}
        for key, value in self.__dict__.items():
            if hasattr(value, 'value'):  # 处理枚举类型
                result[key] = value.value
            else:
                result[key] = value
        return result
    
    @classmethod
    def from_dict(cls: Type[T], data: Dict[str, Any]) -> T:
        """从字典创建配置"""
        # 过滤掉不存在的字段
        valid_fields = {f.name for f in cls.__dataclass_fields__.values()}
        filtered_data = {k: v for k, v in data.items() if k in valid_fields}
        return cls(**filtered_data)
    
    @classmethod
    def from_file(cls: Type[T], config_path: str) -> T:
        """从文件加载配置"""
        config_file = Path(config_path)
        if not config_file.exists():
            raise FileNotFoundError(f"Config file not found: {config_path}")
        
        with open(config_file, 'r', encoding='utf-8') as f:
            if config_file.suffix.lower() in ['.yaml', '.yml']:
                data = yaml.safe_load(f)
            elif config_file.suffix.lower() == '.json':
                data = json.load(f)
            else:
                raise ValueError(f"Unsupported config file format: {config_file.suffix}")
        
        # 支持嵌套配置格式
        config_key = cls.__name__.lower().replace('config', '')
        if config_key in data:
            data = data[config_key]
        
        return cls.from_dict(data)
    
    def save_to_file(self, config_path: str) -> None:
        """保存配置到文件"""
        config_file = Path(config_path)
        config_file.parent.mkdir(parents=True, exist_ok=True)
        
        config_key = self.__class__.__name__.lower().replace('config', '')
        data = {config_key: self.to_dict()}
        
        with open(config_file, 'w', encoding='utf-8') as f:
            if config_file.suffix.lower() in ['.yaml', '.yml']:
                yaml.dump(data, f, default_flow_style=False, allow_unicode=True)
            elif config_file.suffix.lower() == '.json':
                json.dump(data, f, indent=2, ensure_ascii=False)
            else:
                raise ValueError(f"Unsupported config file format: {config_file.suffix}")
    
    def update(self, **kwargs) -> None:
        """更新配置"""
        for key, value in kwargs.items():
            if hasattr(self, key):
                setattr(self, key, value)
            else:
                self.custom_config[key] = value
        self.validate()
    
    def merge(self: T, other: T) -> T:
        """合并另一个配置"""
        merged_data = self.to_dict()
        other_data = other.to_dict()
        
        # 深度合并字典字段
        for key, value in other_data.items():
            if isinstance(value, dict) and key in merged_data and isinstance(merged_data[key], dict):
                merged_data[key].update(value)
            elif value is not None:
                merged_data[key] = value
        
        return self.__class__.from_dict(merged_data)


class ConfigManager:
    """统一的配置管理器"""
    
    def __init__(self, config_dir: str = "configs"):
        self.config_dir = Path(config_dir)
        self._configs: Dict[str, Dict[str, BaseConfig]] = {}
    
    def load_config(self, config_type: str, config_name: str, config_class: Type[T]) -> T:
        """加载配置"""
        if config_type not in self._configs:
            self._configs[config_type] = {}
        
        if config_name in self._configs[config_type]:
            return self._configs[config_type][config_name]
        
        config_path = self.config_dir / config_type / f"{config_name}.yaml"
        
        if not config_path.exists():
            raise FileNotFoundError(f"Configuration file not found: {config_path}")
        
        config = config_class.from_file(str(config_path))
        self._configs[config_type][config_name] = config
        
        return config
    
    def save_config(self, config_type: str, config_name: str, config: BaseConfig) -> None:
        """保存配置"""
        config_path = self.config_dir / config_type / f"{config_name}.yaml"
        config_path.parent.mkdir(parents=True, exist_ok=True)
        
        config.save_to_file(str(config_path))
        
        if config_type not in self._configs:
            self._configs[config_type] = {}
        self._configs[config_type][config_name] = config
    
    def list_configs(self, config_type: str) -> list[str]:
        """列出可用的配置"""
        config_dir = self.config_dir / config_type
        if not config_dir.exists():
            return []
        
        return [f.stem for f in config_dir.glob("*.yaml")]
    
    def get_default_config(self, config_class: Type[T]) -> T:
        """获取默认配置"""
        return config_class()