"""Base tool classes and registry for MultiAgent-Flow."""

import asyncio
import uuid
from abc import ABC, abstractmethod
from datetime import datetime
from typing import Any, Dict, List, Optional, Type
import weakref

from ..utils.logging_config import get_logger
from ..utils.resource_manager import ManagedResource, get_resource_manager
from ..config.tool_config import ToolConfig


logger = get_logger('tools')


class ToolExecutionError(Exception):
    """Tool execution error."""
    pass


class ToolValidationError(Exception):
    """Tool validation error."""
    pass


class ToolConfigurationError(Exception):
    """Tool configuration error."""
    pass


class BaseTool(ManagedResource, ABC):
    """Base class for all tools."""
    
    def __init__(self, name: str = None, config: Optional[ToolConfig] = None):
        """Initialize the tool.
        
        Args:
            name: Tool name
            config: Tool configuration
        """
        super().__init__()
        self.name = name or self.__class__.__name__
        self.config = config or ToolConfig()
        self.logger = get_logger(f'tool.{self.name}')
        self.created_at = datetime.now()
        self._initialized = False
        self._disposed = False
        self._resource_manager = get_resource_manager()
        
        # 注册到资源管理器
        asyncio.create_task(self._register_to_manager())
    
    async def _register_to_manager(self) -> None:
        """注册到资源管理器"""
        try:
            await self._resource_manager.register_resource(self, auto_cleanup=True)
            self.logger.debug(f"Tool {self.name} registered to resource manager")
        except Exception as e:
            self.logger.error(f"Failed to register to resource manager: {e}")
    
    @property
    def is_initialized(self) -> bool:
        """Check if tool is initialized."""
        return self._initialized
    
    @property
    def is_disposed(self) -> bool:
        """Check if tool is disposed."""
        return self._disposed
    
    async def initialize(self) -> None:
        """Initialize the tool."""
        if self._initialized:
            return
        
        try:
            # 验证配置
            await self.validate_config()
            
            # 执行工具特定的设置
            await self._setup()
            
            self._initialized = True
            self.logger.info(f"Tool {self.name} initialized successfully")
            
        except Exception as e:
            self.logger.error(f"Tool {self.name} initialization failed: {e}")
            raise ToolConfigurationError(f"Failed to initialize tool {self.name}: {e}")
    
    async def validate_config(self) -> None:
        """验证工具配置
        
        Raises:
            ToolConfigurationError: 配置无效时抛出
        """
        try:
            # 验证基础配置
            self.config.validate()
            
            # 验证工具特定配置
            await self._validate_tool_specific_config()
            
        except Exception as e:
            raise ToolConfigurationError(f"Configuration validation failed for {self.name}: {e}")
    
    async def _validate_tool_specific_config(self) -> None:
        """验证工具特定配置，子类可重写"""
        pass
    
    async def _setup(self) -> None:
        """Setup the tool. Override in subclasses."""
        pass
    
    async def cleanup(self) -> None:
        """Cleanup tool resources."""
        if self._disposed:
            return
        
        try:
            await self._cleanup_resources()
            self._disposed = True
            self.logger.info(f"Tool {self.name} cleaned up successfully")
        except Exception as e:
            self.logger.error(f"Tool {self.name} cleanup failed: {e}")
    
    async def _cleanup_resources(self) -> None:
        """Cleanup tool-specific resources. Override in subclasses."""
        pass
    
    async def health_check(self) -> bool:
        """Perform health check.
        
        Returns:
            True if healthy, False otherwise
        """
        try:
            if not self._initialized or self._disposed:
                return False
            
            # 执行工具特定的健康检查
            return await self._tool_health_check()
            
        except Exception as e:
            self.logger.error(f"Health check failed for {self.name}: {e}")
            return False
    
    async def _tool_health_check(self) -> bool:
        """Tool-specific health check. Override in subclasses."""
        return True
    
    @abstractmethod
    async def execute(self, **kwargs) -> Any:
        """Execute the tool with given parameters.
        
        Args:
            **kwargs: Tool parameters
            
        Returns:
            Tool execution result
        """
        pass
    
    async def safe_execute(self, **kwargs) -> Any:
        """Safely execute the tool with error handling.
        
        Args:
            **kwargs: Tool parameters
            
        Returns:
            Tool execution result
            
        Raises:
            ToolExecutionError: If execution fails
            ToolValidationError: If parameter validation fails
        """
        try:
            # 检查工具状态
            if not self._initialized:
                await self.initialize()
            
            if self._disposed:
                raise ToolExecutionError(f"Tool {self.name} is disposed")
            
            # 验证参数
            if not await self.validate_parameters(**kwargs):
                raise ToolValidationError(f"Invalid parameters for tool {self.name}")
            
            # 执行工具
            return await self.execute(**kwargs)
            
        except ToolValidationError:
            raise
        except ToolExecutionError:
            raise
        except Exception as e:
            error_msg = f"Tool {self.name} execution failed: {str(e)}"
            self.logger.error(error_msg)
            raise ToolExecutionError(error_msg) from e
    
    async def validate_parameters(self, **kwargs) -> bool:
        """Validate tool parameters.
        
        Args:
            **kwargs: Parameters to validate
            
        Returns:
            True if valid, False otherwise
        """
        # Basic validation - can be overridden by subclasses
        return True
    
    def get_schema(self) -> Dict[str, Any]:
        """Get tool schema for documentation and validation.
        
        Returns:
            Tool schema dictionary
        """
        schema = {
            "name": self.name,
            "description": self.__doc__ or f"Tool: {self.name}",
            "parameters": self._get_parameter_schema(),
            "returns": self._get_return_schema(),
            "config": self.config.to_dict()
        }
        
        # 添加元数据信息
        if hasattr(self.__class__, '_tool_metadata'):
            metadata = self.__class__._tool_metadata
            schema["metadata"] = {
                "version": metadata.version,
                "author": metadata.author,
                "category": metadata.category,
                "tags": metadata.tags,
                "dependencies": metadata.dependencies
            }
        
        return schema
    
    def _get_parameter_schema(self) -> Dict[str, Any]:
        """Get parameter schema. Override in subclasses."""
        return {"type": "object", "properties": {}}
    
    def _get_return_schema(self) -> Dict[str, Any]:
        """Get return value schema. Override in subclasses."""
        return {"type": "object"}
    
    async def get_health_status(self) -> Dict[str, Any]:
        """获取详细健康状态信息"""
        is_healthy = await self.health_check()
        
        return {
            "name": self.name,
            "status": "healthy" if is_healthy else "unhealthy",
            "created_at": self.created_at.isoformat(),
            "initialized": self._initialized,
            "disposed": self._disposed,
            "resource_id": self.resource_id,
            "config": self.config.to_dict() if hasattr(self.config, 'to_dict') else str(self.config)
        }
    
    def __repr__(self) -> str:
        return f"{self.__class__.__name__}(name='{self.name}', resource_id='{self.resource_id}')"
    
    async def __aenter__(self):
        """异步上下文管理器入口"""
        if not self._initialized:
            await self.initialize()
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """异步上下文管理器出口"""
        await self.cleanup()


class ToolRegistry:
    """Enhanced tool registry for managing multiple tools."""
    
    def __init__(self):
        self._tools: Dict[str, BaseTool] = {}
        self._tool_configs: Dict[str, ToolConfig] = {}
        self._tool_metadata: Dict[str, Dict[str, Any]] = {}
        self.logger = get_logger('tool_registry')
        self._resource_manager = get_resource_manager()
        self._config_cache: Dict[str, ToolConfig] = {}
    
    def register(self, tool: BaseTool, config: Optional[ToolConfig] = None) -> None:
        """Register a tool with optional configuration.
        
        Args:
            tool: Tool instance to register
            config: Optional tool configuration
        """
        if tool.name in self._tools:
            self.logger.warning(f"Tool {tool.name} already registered, replacing")
        
        # 使用提供的配置或工具自带的配置
        tool_config = config or tool.config
        
        self._tools[tool.name] = tool
        self._tool_configs[tool.name] = tool_config
        
        # 存储元数据
        if hasattr(tool.__class__, '_tool_metadata'):
            self._tool_metadata[tool.name] = {
                'metadata': tool.__class__._tool_metadata,
                'config_class': getattr(tool.__class__, '_config_class', None)
            }
        
        self.logger.info(f"Registered tool: {tool.name}")
    
    def register_with_config(self, tool_class: Type[BaseTool], config: ToolConfig, **kwargs) -> BaseTool:
        """使用配置注册工具类
        
        Args:
            tool_class: 工具类
            config: 工具配置
            **kwargs: 工具初始化参数
            
        Returns:
            创建的工具实例
        """
        # 验证配置
        config.validate()
        
        # 创建工具实例
        tool_instance = tool_class(config=config, **kwargs)
        
        # 注册工具
        self.register(tool_instance, config)
        
        return tool_instance
    
    def unregister(self, name: str) -> bool:
        """Unregister a tool.
        
        Args:
            name: Tool name to unregister
            
        Returns:
            True if unregistered, False if not found
        """
        if name in self._tools:
            tool = self._tools.pop(name)
            self._tool_configs.pop(name, None)
            self._tool_metadata.pop(name, None)
            asyncio.create_task(tool.cleanup())
            self.logger.info(f"Unregistered tool: {name}")
            return True
        return False
    
    def get(self, name: str) -> Optional[BaseTool]:
        """Get a tool by name.
        
        Args:
            name: Tool name
            
        Returns:
            Tool instance or None if not found
        """
        return self._tools.get(name)
    
    def get_config(self, name: str) -> Optional[ToolConfig]:
        """获取工具配置
        
        Args:
            name: 工具名称
            
        Returns:
            工具配置或None
        """
        return self._tool_configs.get(name)
    
    def update_config(self, name: str, config: ToolConfig) -> bool:
        """更新工具配置
        
        Args:
            name: 工具名称
            config: 新配置
            
        Returns:
            是否成功更新
        """
        if name not in self._tools:
            return False
        
        try:
            config.validate()
            self._tool_configs[name] = config
            
            # 更新工具的配置
            tool = self._tools[name]
            tool.config = config
            
            self.logger.info(f"Updated config for tool: {name}")
            return True
            
        except Exception as e:
            self.logger.error(f"Failed to update config for tool {name}: {e}")
            return False
    
    def list_tools(self) -> List[str]:
        """List all registered tool names.
        
        Returns:
            List of tool names
        """
        return list(self._tools.keys())
    
    def get_tools_by_category(self, category: str) -> List[str]:
        """按类别获取工具列表
        
        Args:
            category: 工具类别
            
        Returns:
            工具名称列表
        """
        tools = []
        for name, config in self._tool_configs.items():
            if config.category.value == category:
                tools.append(name)
        return tools
    
    def get_tools_by_type(self, tool_type: str) -> List[str]:
        """按类型获取工具列表
        
        Args:
            tool_type: 工具类型
            
        Returns:
            工具名称列表
        """
        tools = []
        for name, config in self._tool_configs.items():
            if config.tool_type.value == tool_type:
                tools.append(name)
        return tools
    
    async def initialize_all(self) -> None:
        """Initialize all registered tools."""
        for tool in self._tools.values():
            if not tool.is_initialized:
                try:
                    await tool.initialize()
                except Exception as e:
                    self.logger.error(f"Failed to initialize tool {tool.name}: {e}")
    
    async def cleanup_all(self) -> None:
        """Cleanup all registered tools."""
        cleanup_tasks = []
        for tool in self._tools.values():
            if not tool.is_disposed:
                cleanup_tasks.append(tool.cleanup())
        
        if cleanup_tasks:
            await asyncio.gather(*cleanup_tasks, return_exceptions=True)
        
        self._tools.clear()
        self._tool_configs.clear()
        self._tool_metadata.clear()
    
    async def health_check_all(self) -> Dict[str, bool]:
        """对所有工具进行健康检查"""
        results = {}
        for name, tool in self._tools.items():
            try:
                results[name] = await tool.health_check()
            except Exception as e:
                self.logger.error(f"Tool {name} 健康检查出错: {e}")
                results[name] = False
        return results
    
    async def validate_all_configs(self) -> Dict[str, bool]:
        """验证所有工具配置
        
        Returns:
            工具名称到验证结果的映射
        """
        results = {}
        for name, tool in self._tools.items():
            try:
                await tool.validate_config()
                results[name] = True
            except Exception as e:
                self.logger.error(f"Config validation failed for tool {name}: {e}")
                results[name] = False
        return results
    
    def get_schemas(self) -> Dict[str, Dict[str, Any]]:
        """Get schemas for all registered tools.
        
        Returns:
            Dictionary mapping tool names to their schemas
        """
        return {name: tool.get_schema() for name, tool in self._tools.items()}
    
    def get_registry_info(self) -> Dict[str, Any]:
        """获取注册表详细信息
        
        Returns:
            注册表信息字典
        """
        return {
            "total_tools": len(self._tools),
            "tools": {
                name: {
                    "status": "initialized" if tool.is_initialized else "not_initialized",
                    "config": config.to_dict(),
                    "metadata": self._tool_metadata.get(name, {})
                }
                for name, tool in self._tools.items()
                for config in [self._tool_configs.get(name, ToolConfig())]
            }
        }
    
    async def __aenter__(self):
        """异步上下文管理器入口"""
        await self.initialize_all()
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """异步上下文管理器出口"""
        await self.cleanup_all()


# 全局工具注册表
_global_registry: Optional[ToolRegistry] = None


def get_tool_registry() -> ToolRegistry:
    """Get the global tool registry."""
    global _global_registry
    if _global_registry is None:
        _global_registry = ToolRegistry()
    return _global_registry


# 工具注册表别名，用于向后兼容
tool_registry = get_tool_registry()