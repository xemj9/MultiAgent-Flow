"""统一资源管理器模块，提供资源生命周期管理和泄漏防护。"""

import asyncio
import logging
import weakref
from abc import ABC, abstractmethod
from contextlib import asynccontextmanager
from typing import Any, Dict, List, Optional, Set, Type, TypeVar, Union
from datetime import datetime, timedelta
import gc
import threading
from dataclasses import dataclass, field

from .logging_config import get_logger

T = TypeVar('T')


@dataclass
class ResourceInfo:
    """资源信息记录"""
    resource_id: str
    resource_type: str
    created_at: datetime
    last_accessed: datetime = field(default_factory=datetime.now)
    access_count: int = 0
    metadata: Dict[str, Any] = field(default_factory=dict)


class ManagedResource(ABC):
    """可管理资源的抽象基类"""
    
    def __init__(self, resource_id: str):
        self.resource_id = resource_id
        self._initialized = False
        self._disposed = False
        
    @abstractmethod
    async def initialize(self) -> None:
        """初始化资源"""
        pass
        
    @abstractmethod
    async def cleanup(self) -> None:
        """清理资源"""
        pass
        
    @property
    def is_initialized(self) -> bool:
        return self._initialized
        
    @property
    def is_disposed(self) -> bool:
        return self._disposed


class ResourceManager:
    """统一资源管理器"""
    
    _instance: Optional['ResourceManager'] = None
    _lock = threading.Lock()
    
    def __new__(cls) -> 'ResourceManager':
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = super().__new__(cls)
        return cls._instance
    
    def __init__(self):
        if hasattr(self, '_initialized'):
            return
            
        self.logger = get_logger('resource_manager')
        self._resources: Dict[str, ManagedResource] = {}
        self._resource_info: Dict[str, ResourceInfo] = {}
        self._weak_refs: Dict[str, weakref.ReferenceType] = {}
        self._cleanup_tasks: Set[asyncio.Task] = set()
        self._monitoring_task: Optional[asyncio.Task] = None
        self._shutdown_event = asyncio.Event()
        self._lock = asyncio.Lock()
        
        # 配置参数
        self.max_idle_time = timedelta(minutes=30)  # 最大空闲时间
        self.cleanup_interval = timedelta(minutes=5)  # 清理检查间隔
        self.max_resources = 1000  # 最大资源数量
        
        self._initialized = True
        
    async def register_resource(
        self, 
        resource: ManagedResource,
        auto_cleanup: bool = True
    ) -> str:
        """注册资源到管理器
        
        Args:
            resource: 要注册的资源
            auto_cleanup: 是否自动清理
            
        Returns:
            资源ID
        """
        async with self._lock:
            resource_id = resource.resource_id
            
            if resource_id in self._resources:
                self.logger.warning(f"资源 {resource_id} 已存在，将替换")
                await self._cleanup_resource(resource_id)
            
            # 检查资源数量限制
            if len(self._resources) >= self.max_resources:
                await self._cleanup_oldest_resources(10)
            
            self._resources[resource_id] = resource
            self._resource_info[resource_id] = ResourceInfo(
                resource_id=resource_id,
                resource_type=type(resource).__name__,
                created_at=datetime.now()
            )
            
            if auto_cleanup:
                # 创建弱引用用于自动清理
                def cleanup_callback(ref):
                    asyncio.create_task(self._cleanup_resource(resource_id))
                
                self._weak_refs[resource_id] = weakref.ref(resource, cleanup_callback)
            
            self.logger.debug(f"注册资源: {resource_id} ({type(resource).__name__})")
            
            # 启动监控任务
            if self._monitoring_task is None or self._monitoring_task.done():
                self._monitoring_task = asyncio.create_task(self._monitor_resources())
            
            return resource_id
    
    async def get_resource(self, resource_id: str) -> Optional[ManagedResource]:
        """获取资源
        
        Args:
            resource_id: 资源ID
            
        Returns:
            资源实例或None
        """
        async with self._lock:
            resource = self._resources.get(resource_id)
            if resource and resource_id in self._resource_info:
                info = self._resource_info[resource_id]
                info.last_accessed = datetime.now()
                info.access_count += 1
            return resource
    
    async def unregister_resource(self, resource_id: str) -> bool:
        """注销资源
        
        Args:
            resource_id: 资源ID
            
        Returns:
            是否成功注销
        """
        async with self._lock:
            return await self._cleanup_resource(resource_id)
    
    async def _cleanup_resource(self, resource_id: str) -> bool:
        """清理单个资源"""
        try:
            resource = self._resources.get(resource_id)
            if resource:
                if not resource.is_disposed:
                    await resource.cleanup()
                    resource._disposed = True
                
                del self._resources[resource_id]
                
            if resource_id in self._resource_info:
                del self._resource_info[resource_id]
                
            if resource_id in self._weak_refs:
                del self._weak_refs[resource_id]
                
            self.logger.debug(f"清理资源: {resource_id}")
            return True
            
        except Exception as e:
            self.logger.error(f"清理资源 {resource_id} 时出错: {e}")
            return False
    
    async def _cleanup_oldest_resources(self, count: int) -> None:
        """清理最旧的资源"""
        if not self._resource_info:
            return
            
        # 按创建时间排序，清理最旧的资源
        sorted_resources = sorted(
            self._resource_info.items(),
            key=lambda x: x[1].created_at
        )
        
        for resource_id, _ in sorted_resources[:count]:
            await self._cleanup_resource(resource_id)
    
    async def _monitor_resources(self) -> None:
        """监控资源状态"""
        while not self._shutdown_event.is_set():
            try:
                await asyncio.sleep(self.cleanup_interval.total_seconds())
                await self._cleanup_idle_resources()
                await self._check_resource_health()
                
            except asyncio.CancelledError:
                break
            except Exception as e:
                self.logger.error(f"资源监控出错: {e}")
    
    async def _cleanup_idle_resources(self) -> None:
        """清理空闲资源"""
        now = datetime.now()
        idle_resources = []
        
        async with self._lock:
            for resource_id, info in self._resource_info.items():
                if now - info.last_accessed > self.max_idle_time:
                    idle_resources.append(resource_id)
        
        for resource_id in idle_resources:
            self.logger.info(f"清理空闲资源: {resource_id}")
            await self._cleanup_resource(resource_id)
    
    async def _check_resource_health(self) -> None:
        """检查资源健康状态"""
        unhealthy_resources = []
        
        async with self._lock:
            for resource_id, resource in self._resources.items():
                try:
                    if hasattr(resource, 'health_check'):
                        is_healthy = await resource.health_check()
                        if not is_healthy:
                            unhealthy_resources.append(resource_id)
                except Exception as e:
                    self.logger.warning(f"资源 {resource_id} 健康检查失败: {e}")
                    unhealthy_resources.append(resource_id)
        
        for resource_id in unhealthy_resources:
            self.logger.warning(f"清理不健康资源: {resource_id}")
            await self._cleanup_resource(resource_id)
    
    async def get_resource_stats(self) -> Dict[str, Any]:
        """获取资源统计信息"""
        async with self._lock:
            total_resources = len(self._resources)
            resource_types = {}
            
            for info in self._resource_info.values():
                resource_type = info.resource_type
                if resource_type not in resource_types:
                    resource_types[resource_type] = 0
                resource_types[resource_type] += 1
            
            return {
                'total_resources': total_resources,
                'resource_types': resource_types,
                'max_resources': self.max_resources,
                'monitoring_active': self._monitoring_task is not None and not self._monitoring_task.done()
            }
    
    async def cleanup_all(self) -> None:
        """清理所有资源"""
        self.logger.info("开始清理所有资源")
        
        # 停止监控任务
        if self._monitoring_task and not self._monitoring_task.done():
            self._monitoring_task.cancel()
            try:
                await self._monitoring_task
            except asyncio.CancelledError:
                pass
        
        # 清理所有资源
        resource_ids = list(self._resources.keys())
        cleanup_tasks = []
        
        for resource_id in resource_ids:
            task = asyncio.create_task(self._cleanup_resource(resource_id))
            cleanup_tasks.append(task)
        
        if cleanup_tasks:
            await asyncio.gather(*cleanup_tasks, return_exceptions=True)
        
        # 清理任务集合
        for task in list(self._cleanup_tasks):
            if not task.done():
                task.cancel()
        self._cleanup_tasks.clear()
        
        self.logger.info("所有资源清理完成")
    
    @asynccontextmanager
    async def managed_resource(self, resource: ManagedResource):
        """资源上下文管理器"""
        resource_id = await self.register_resource(resource)
        try:
            if not resource.is_initialized:
                await resource.initialize()
                resource._initialized = True
            yield resource
        finally:
            await self.unregister_resource(resource_id)


# 全局资源管理器实例
_resource_manager: Optional[ResourceManager] = None


def get_resource_manager() -> ResourceManager:
    """获取全局资源管理器实例"""
    global _resource_manager
    if _resource_manager is None:
        _resource_manager = ResourceManager()
    return _resource_manager


async def cleanup_global_resources():
    """清理全局资源"""
    global _resource_manager
    if _resource_manager:
        await _resource_manager.cleanup_all()
        _resource_manager = None


# 装饰器：自动资源管理
def managed_resource(auto_cleanup: bool = True):
    """资源管理装饰器"""
    def decorator(cls: Type[T]) -> Type[T]:
        original_init = cls.__init__
        
        def __init__(self, *args, **kwargs):
            original_init(self, *args, **kwargs)
            if hasattr(self, 'resource_id'):
                manager = get_resource_manager()
                asyncio.create_task(manager.register_resource(self, auto_cleanup))
        
        cls.__init__ = __init__
        return cls
    
    return decorator