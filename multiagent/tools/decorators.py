"""工具装饰器和自动注册机制。"""

import asyncio
import functools
import inspect
from typing import Any, Callable, Dict, List, Optional, Type, Union
from dataclasses import dataclass
from datetime import datetime

from ..utils.logging_config import get_logger
from .base import BaseTool, get_tool_registry


logger = get_logger('tool_decorators')


@dataclass
class ToolMetadata:
    """工具元数据"""
    name: str
    description: str
    version: str = "1.0.0"
    author: str = ""
    category: str = "general"
    tags: List[str] = None
    dependencies: List[str] = None
    min_python_version: str = "3.8"
    auto_register: bool = True
    
    def __post_init__(self):
        if self.tags is None:
            self.tags = []
        if self.dependencies is None:
            self.dependencies = []


def tool(
    name: Optional[str] = None,
    description: Optional[str] = None,
    version: str = "1.0.0",
    author: str = "",
    category: str = "general",
    tags: Optional[List[str]] = None,
    dependencies: Optional[List[str]] = None,
    min_python_version: str = "3.8",
    auto_register: bool = True,
    config_class: Optional[Type] = None
):
    """工具装饰器，用于自动注册工具类
    
    Args:
        name: 工具名称，默认使用类名
        description: 工具描述，默认使用类的docstring
        version: 工具版本
        author: 工具作者
        category: 工具类别
        tags: 工具标签
        dependencies: 工具依赖
        min_python_version: 最小Python版本要求
        auto_register: 是否自动注册到全局注册表
        config_class: 配置类
    
    Returns:
        装饰后的工具类
    """
    def decorator(cls: Type[BaseTool]) -> Type[BaseTool]:
        # 验证类是否继承自BaseTool
        if not issubclass(cls, BaseTool):
            raise TypeError(f"Class {cls.__name__} must inherit from BaseTool")
        
        # 设置工具元数据
        tool_name = name or cls.__name__
        tool_description = description or cls.__doc__ or f"Tool: {tool_name}"
        
        metadata = ToolMetadata(
            name=tool_name,
            description=tool_description,
            version=version,
            author=author,
            category=category,
            tags=tags or [],
            dependencies=dependencies or [],
            min_python_version=min_python_version,
            auto_register=auto_register
        )
        
        # 将元数据附加到类
        cls._tool_metadata = metadata
        cls._config_class = config_class
        
        # 重写类的初始化方法以支持自动注册
        original_init = cls.__init__
        
        @functools.wraps(original_init)
        def __init__(self, *args, **kwargs):
            original_init(self, *args, **kwargs)
            
            # 设置工具名称（如果未设置）
            if not hasattr(self, 'name') or not self.name:
                self.name = tool_name
            
            # 自动注册到全局注册表
            if auto_register:
                registry = get_tool_registry()
                registry.register(self)
                logger.debug(f"自动注册工具: {self.name}")
        
        cls.__init__ = __init__
        
        # 添加元数据访问方法
        @classmethod
        def get_metadata(cls) -> ToolMetadata:
            """获取工具元数据"""
            return cls._tool_metadata
        
        @classmethod
        def get_config_class(cls) -> Optional[Type]:
            """获取配置类"""
            return getattr(cls, '_config_class', None)
        
        cls.get_metadata = get_metadata
        cls.get_config_class = get_config_class
        
        logger.info(f"装饰工具类: {cls.__name__} -> {tool_name}")
        return cls
    
    return decorator


def validate_tool_dependencies(tool_class: Type[BaseTool]) -> bool:
    """验证工具依赖
    
    Args:
        tool_class: 工具类
        
    Returns:
        bool: 依赖是否满足
    """
    if not hasattr(tool_class, '_tool_metadata'):
        return True
    
    metadata = tool_class._tool_metadata
    
    # 检查Python版本
    import sys
    current_version = f"{sys.version_info.major}.{sys.version_info.minor}"
    if current_version < metadata.min_python_version:
        logger.error(f"工具 {metadata.name} 需要Python {metadata.min_python_version}+，当前版本: {current_version}")
        return False
    
    # 检查依赖包
    for dependency in metadata.dependencies:
        try:
            __import__(dependency)
        except ImportError:
            logger.error(f"工具 {metadata.name} 缺少依赖: {dependency}")
            return False
    
    return True


def auto_discover_tools(package_path: str) -> List[Type[BaseTool]]:
    """自动发现工具类
    
    Args:
        package_path: 包路径
        
    Returns:
        发现的工具类列表
    """
    import importlib
    import pkgutil
    
    discovered_tools = []
    
    try:
        package = importlib.import_module(package_path)
        
        for importer, modname, ispkg in pkgutil.iter_modules(package.__path__, package.__name__ + "."):
            if not ispkg:
                try:
                    module = importlib.import_module(modname)
                    
                    # 查找模块中的工具类
                    for name in dir(module):
                        obj = getattr(module, name)
                        if (inspect.isclass(obj) and 
                            issubclass(obj, BaseTool) and 
                            obj != BaseTool and
                            hasattr(obj, '_tool_metadata')):
                            
                            discovered_tools.append(obj)
                            logger.info(f"发现工具: {obj.__name__} 在 {modname}")
                            
                except Exception as e:
                    logger.warning(f"导入模块 {modname} 失败: {e}")
                    
    except Exception as e:
        logger.error(f"自动发现工具失败: {e}")
    
    return discovered_tools


class ToolManager:
    """增强的工具管理器"""
    
    def __init__(self):
        self.logger = get_logger('tool_manager')
        self._registry = get_tool_registry()
        self._tool_stats: Dict[str, Dict[str, Any]] = {}
        self._tool_versions: Dict[str, str] = {}
    
    async def register_tool_with_validation(self, tool_class: Type[BaseTool], **kwargs) -> bool:
        """注册工具并进行验证
        
        Args:
            tool_class: 工具类
            **kwargs: 工具初始化参数
            
        Returns:
            bool: 是否成功注册
        """
        try:
            # 验证依赖
            if not validate_tool_dependencies(tool_class):
                return False
            
            # 创建工具实例
            tool_instance = tool_class(**kwargs)
            
            # 验证工具配置
            if hasattr(tool_instance, 'validate_config'):
                await tool_instance.validate_config()
            
            # 注册到注册表
            self._registry.register(tool_instance)
            
            # 记录版本信息
            if hasattr(tool_class, '_tool_metadata'):
                metadata = tool_class._tool_metadata
                self._tool_versions[tool_instance.name] = metadata.version
            
            # 初始化统计信息
            self._tool_stats[tool_instance.name] = {
                'registered_at': datetime.now().isoformat(),
                'execution_count': 0,
                'success_count': 0,
                'error_count': 0,
                'total_execution_time': 0.0
            }
            
            self.logger.info(f"成功注册工具: {tool_instance.name}")
            return True
            
        except Exception as e:
            self.logger.error(f"注册工具失败: {e}")
            return False
    
    def get_tool_info(self, tool_name: str) -> Optional[Dict[str, Any]]:
        """获取工具详细信息
        
        Args:
            tool_name: 工具名称
            
        Returns:
            工具信息字典
        """
        tool = self._registry.get(tool_name)
        if not tool:
            return None
        
        info = {
            'name': tool.name,
            'status': 'initialized' if tool.is_initialized else 'not_initialized',
            'resource_id': tool.resource_id,
            'created_at': tool.created_at.isoformat(),
            'stats': self._tool_stats.get(tool_name, {}),
            'version': self._tool_versions.get(tool_name, 'unknown')
        }
        
        # 添加元数据信息
        if hasattr(tool.__class__, '_tool_metadata'):
            metadata = tool.__class__._tool_metadata
            info['metadata'] = {
                'description': metadata.description,
                'author': metadata.author,
                'category': metadata.category,
                'tags': metadata.tags,
                'dependencies': metadata.dependencies
            }
        
        return info
    
    def get_tools_by_category(self, category: str) -> List[str]:
        """按类别获取工具列表
        
        Args:
            category: 工具类别
            
        Returns:
            工具名称列表
        """
        tools = []
        for tool_name in self._registry.list_tools():
            tool = self._registry.get(tool_name)
            if (tool and hasattr(tool.__class__, '_tool_metadata') and 
                tool.__class__._tool_metadata.category == category):
                tools.append(tool_name)
        return tools
    
    def get_tools_by_tag(self, tag: str) -> List[str]:
        """按标签获取工具列表
        
        Args:
            tag: 工具标签
            
        Returns:
            工具名称列表
        """
        tools = []
        for tool_name in self._registry.list_tools():
            tool = self._registry.get(tool_name)
            if (tool and hasattr(tool.__class__, '_tool_metadata') and 
                tag in tool.__class__._tool_metadata.tags):
                tools.append(tool_name)
        return tools
    
    async def update_tool_stats(self, tool_name: str, execution_time: float, success: bool):
        """更新工具执行统计
        
        Args:
            tool_name: 工具名称
            execution_time: 执行时间
            success: 是否成功
        """
        if tool_name in self._tool_stats:
            stats = self._tool_stats[tool_name]
            stats['execution_count'] += 1
            stats['total_execution_time'] += execution_time
            
            if success:
                stats['success_count'] += 1
            else:
                stats['error_count'] += 1
    
    def get_tool_statistics(self) -> Dict[str, Any]:
        """获取工具统计信息
        
        Returns:
            统计信息字典
        """
        return {
            'total_tools': len(self._registry.list_tools()),
            'tool_stats': self._tool_stats.copy(),
            'tool_versions': self._tool_versions.copy()
        }


# 全局工具管理器实例
_global_tool_manager: Optional[ToolManager] = None


def get_tool_manager() -> ToolManager:
    """获取全局工具管理器实例"""
    global _global_tool_manager
    if _global_tool_manager is None:
        _global_tool_manager = ToolManager()
    return _global_tool_manager