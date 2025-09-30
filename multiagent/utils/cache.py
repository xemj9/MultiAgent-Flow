"""
缓存系统模块

提供统一的缓存接口和实现，支持TTL、LRU策略、统计监控等功能。
"""

import asyncio
import hashlib
import json
import time
import threading
from abc import ABC, abstractmethod
from collections import OrderedDict
from contextlib import asynccontextmanager
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Set, Tuple, Union, Callable
from datetime import datetime, timedelta
import weakref
import pickle

from .logging_config import get_logger
from .resource_manager import ManagedResource, get_resource_manager


@dataclass
class CacheEntry:
    """缓存条目"""
    key: str
    value: Any
    created_at: float
    accessed_at: float
    ttl: Optional[float] = None
    access_count: int = 0
    size: int = 0
    
    def is_expired(self) -> bool:
        """检查是否过期"""
        if self.ttl is None:
            return False
        return time.time() > self.created_at + self.ttl
    
    def touch(self) -> None:
        """更新访问时间"""
        self.accessed_at = time.time()
        self.access_count += 1


@dataclass
class CacheStats:
    """缓存统计信息"""
    hits: int = 0
    misses: int = 0
    sets: int = 0
    deletes: int = 0
    evictions: int = 0
    expired: int = 0
    total_size: int = 0
    entry_count: int = 0
    
    @property
    def hit_rate(self) -> float:
        """命中率"""
        total = self.hits + self.misses
        return self.hits / total if total > 0 else 0.0
    
    @property
    def miss_rate(self) -> float:
        """未命中率"""
        return 1.0 - self.hit_rate


class CacheInterface(ABC):
    """缓存接口抽象基类"""
    
    @abstractmethod
    async def get(self, key: str) -> Optional[Any]:
        """获取缓存值"""
        pass
    
    @abstractmethod
    async def set(self, key: str, value: Any, ttl: Optional[float] = None) -> bool:
        """设置缓存值"""
        pass
    
    @abstractmethod
    async def delete(self, key: str) -> bool:
        """删除缓存值"""
        pass
    
    @abstractmethod
    async def exists(self, key: str) -> bool:
        """检查键是否存在"""
        pass
    
    @abstractmethod
    async def clear(self) -> None:
        """清空缓存"""
        pass
    
    @abstractmethod
    async def get_stats(self) -> CacheStats:
        """获取缓存统计"""
        pass
    
    @abstractmethod
    async def cleanup_expired(self) -> int:
        """清理过期条目"""
        pass


class MemoryCache(CacheInterface, ManagedResource):
    """内存缓存实现"""
    
    def __init__(
        self,
        max_size: int = 1000,
        default_ttl: Optional[float] = 3600,
        cleanup_interval: float = 300,
        eviction_policy: str = "lru"
    ):
        """初始化内存缓存
        
        Args:
            max_size: 最大缓存条目数
            default_ttl: 默认TTL（秒）
            cleanup_interval: 清理间隔（秒）
            eviction_policy: 淘汰策略（lru/lfu/fifo）
        """
        super().__init__(resource_id=f"memory_cache_{id(self)}")
        
        self.max_size = max_size
        self.default_ttl = default_ttl
        self.cleanup_interval = cleanup_interval
        self.eviction_policy = eviction_policy
        
        self._cache: OrderedDict[str, CacheEntry] = OrderedDict()
        self._stats = CacheStats()
        self._lock = asyncio.Lock()
        self._cleanup_task: Optional[asyncio.Task] = None
        self.logger = get_logger('cache.memory')
        
        # 注册到资源管理器
        asyncio.create_task(self._register_to_manager())
    
    async def _register_to_manager(self) -> None:
        """注册到资源管理器"""
        try:
            resource_manager = get_resource_manager()
            await resource_manager.register_resource(self, auto_cleanup=True)
            self.logger.debug("内存缓存已注册到资源管理器")
        except Exception as e:
            self.logger.error(f"注册到资源管理器失败: {e}")
    
    async def initialize(self) -> None:
        """初始化资源"""
        if not self._initialized:
            # 启动清理任务
            self._cleanup_task = asyncio.create_task(self._cleanup_loop())
            self._initialized = True
            self.logger.info("内存缓存初始化完成")
    
    async def cleanup(self) -> None:
        """清理资源"""
        if not self._disposed:
            # 停止清理任务
            if self._cleanup_task:
                self._cleanup_task.cancel()
                try:
                    await self._cleanup_task
                except asyncio.CancelledError:
                    pass
            
            # 清空缓存
            async with self._lock:
                self._cache.clear()
                self._stats = CacheStats()
            
            self._disposed = True
            self.logger.info("内存缓存资源清理完成")
    
    async def health_check(self) -> bool:
        """健康检查"""
        try:
            if self._disposed:
                return False
            
            # 检查清理任务是否正常
            if self._cleanup_task and self._cleanup_task.done():
                exception = self._cleanup_task.exception()
                if exception:
                    self.logger.error(f"清理任务异常: {exception}")
                    return False
            
            return True
        except Exception as e:
            self.logger.error(f"健康检查失败: {e}")
            return False
    
    async def get(self, key: str) -> Optional[Any]:
        """获取缓存值"""
        async with self._lock:
            entry = self._cache.get(key)
            
            if entry is None:
                self._stats.misses += 1
                return None
            
            if entry.is_expired():
                # 删除过期条目
                del self._cache[key]
                self._stats.expired += 1
                self._stats.misses += 1
                self._update_total_size()
                return None
            
            # 更新访问信息
            entry.touch()
            self._stats.hits += 1
            
            # LRU策略：移到末尾
            if self.eviction_policy == "lru":
                self._cache.move_to_end(key)
            
            return entry.value
    
    async def set(self, key: str, value: Any, ttl: Optional[float] = None) -> bool:
        """设置缓存值"""
        async with self._lock:
            try:
                # 计算值大小
                size = self._calculate_size(value)
                
                # 使用默认TTL
                if ttl is None:
                    ttl = self.default_ttl
                
                current_time = time.time()
                
                # 如果键已存在，更新
                if key in self._cache:
                    entry = self._cache[key]
                    entry.value = value
                    entry.created_at = current_time
                    entry.accessed_at = current_time
                    entry.ttl = ttl
                    entry.size = size
                    entry.access_count = 0
                else:
                    # 检查是否需要淘汰
                    if len(self._cache) >= self.max_size:
                        await self._evict_entries(1)
                    
                    # 创建新条目
                    entry = CacheEntry(
                        key=key,
                        value=value,
                        created_at=current_time,
                        accessed_at=current_time,
                        ttl=ttl,
                        size=size
                    )
                    self._cache[key] = entry
                
                self._stats.sets += 1
                self._update_total_size()
                
                return True
                
            except Exception as e:
                self.logger.error(f"设置缓存失败 {key}: {e}")
                return False
    
    async def delete(self, key: str) -> bool:
        """删除缓存值"""
        async with self._lock:
            if key in self._cache:
                del self._cache[key]
                self._stats.deletes += 1
                self._update_total_size()
                return True
            return False
    
    async def exists(self, key: str) -> bool:
        """检查键是否存在"""
        async with self._lock:
            entry = self._cache.get(key)
            if entry is None:
                return False
            
            if entry.is_expired():
                del self._cache[key]
                self._stats.expired += 1
                self._update_total_size()
                return False
            
            return True
    
    async def clear(self) -> None:
        """清空缓存"""
        async with self._lock:
            self._cache.clear()
            self._stats = CacheStats()
    
    async def get_stats(self) -> CacheStats:
        """获取缓存统计"""
        async with self._lock:
            self._stats.entry_count = len(self._cache)
            return self._stats
    
    async def cleanup_expired(self) -> int:
        """清理过期条目"""
        async with self._lock:
            expired_keys = []
            current_time = time.time()
            
            for key, entry in self._cache.items():
                if entry.is_expired():
                    expired_keys.append(key)
            
            for key in expired_keys:
                del self._cache[key]
                self._stats.expired += 1
            
            if expired_keys:
                self._update_total_size()
            
            return len(expired_keys)
    
    async def _evict_entries(self, count: int) -> None:
        """淘汰条目"""
        if not self._cache:
            return
        
        evicted = 0
        
        if self.eviction_policy == "lru":
            # LRU: 删除最少最近使用的
            while evicted < count and self._cache:
                key, _ = self._cache.popitem(last=False)
                evicted += 1
                self._stats.evictions += 1
        
        elif self.eviction_policy == "lfu":
            # LFU: 删除最少使用的
            sorted_items = sorted(
                self._cache.items(),
                key=lambda x: x[1].access_count
            )
            for key, _ in sorted_items[:count]:
                if key in self._cache:
                    del self._cache[key]
                    evicted += 1
                    self._stats.evictions += 1
        
        elif self.eviction_policy == "fifo":
            # FIFO: 删除最早的
            while evicted < count and self._cache:
                key, _ = self._cache.popitem(last=False)
                evicted += 1
                self._stats.evictions += 1
        
        self._update_total_size()
    
    def _calculate_size(self, value: Any) -> int:
        """计算值的大小"""
        try:
            return len(pickle.dumps(value))
        except Exception:
            # 如果无法序列化，使用估算
            if isinstance(value, str):
                return len(value.encode('utf-8'))
            elif isinstance(value, (int, float)):
                return 8
            elif isinstance(value, (list, tuple)):
                return sum(self._calculate_size(item) for item in value)
            elif isinstance(value, dict):
                return sum(
                    self._calculate_size(k) + self._calculate_size(v)
                    for k, v in value.items()
                )
            else:
                return 100  # 默认估算
    
    def _update_total_size(self) -> None:
        """更新总大小"""
        self._stats.total_size = sum(entry.size for entry in self._cache.values())
    
    async def _cleanup_loop(self) -> None:
        """清理循环"""
        while not self._disposed:
            try:
                await asyncio.sleep(self.cleanup_interval)
                expired_count = await self.cleanup_expired()
                if expired_count > 0:
                    self.logger.debug(f"清理了 {expired_count} 个过期条目")
            except asyncio.CancelledError:
                break
            except Exception as e:
                self.logger.error(f"清理循环异常: {e}")


class CacheKeyGenerator:
    """缓存键生成器"""
    
    @staticmethod
    def generate_key(
        prefix: str,
        *args,
        separator: str = ":",
        hash_long_keys: bool = True,
        max_key_length: int = 250
    ) -> str:
        """生成缓存键
        
        Args:
            prefix: 键前缀
            *args: 键组件
            separator: 分隔符
            hash_long_keys: 是否对长键进行哈希
            max_key_length: 最大键长度
            
        Returns:
            生成的缓存键
        """
        # 将所有参数转换为字符串
        key_parts = [str(prefix)]
        
        for arg in args:
            if isinstance(arg, dict):
                # 字典按键排序后序列化
                sorted_dict = dict(sorted(arg.items()))
                key_parts.append(json.dumps(sorted_dict, sort_keys=True))
            elif isinstance(arg, (list, tuple)):
                # 列表/元组序列化
                key_parts.append(json.dumps(arg))
            else:
                key_parts.append(str(arg))
        
        key = separator.join(key_parts)
        
        # 如果键太长，进行哈希
        if hash_long_keys and len(key) > max_key_length:
            hash_obj = hashlib.md5(key.encode('utf-8'))
            key = f"{prefix}{separator}hash_{hash_obj.hexdigest()}"
        
        return key
    
    @staticmethod
    def tool_key(tool_name: str, method: str, args: tuple, kwargs: dict) -> str:
        """生成工具缓存键"""
        return CacheKeyGenerator.generate_key(
            "tool",
            tool_name,
            method,
            args,
            kwargs
        )
    
    @staticmethod
    def model_key(model_name: str, prompt: str, params: dict) -> str:
        """生成模型缓存键"""
        return CacheKeyGenerator.generate_key(
            "model",
            model_name,
            prompt,
            params
        )
    
    @staticmethod
    def agent_key(agent_name: str, input_data: Any, config_hash: str) -> str:
        """生成智能体缓存键"""
        return CacheKeyGenerator.generate_key(
            "agent",
            agent_name,
            input_data,
            config_hash
        )


class CacheManager(ManagedResource):
    """缓存管理器"""
    
    def __init__(self):
        super().__init__(resource_id=f"cache_manager_{id(self)}")
        
        self._caches: Dict[str, CacheInterface] = {}
        self._default_cache: Optional[CacheInterface] = None
        self.logger = get_logger('cache.manager')
        
        # 注册到资源管理器
        asyncio.create_task(self._register_to_manager())
    
    async def _register_to_manager(self) -> None:
        """注册到资源管理器"""
        try:
            resource_manager = get_resource_manager()
            await resource_manager.register_resource(self, auto_cleanup=True)
            self.logger.debug("缓存管理器已注册到资源管理器")
        except Exception as e:
            self.logger.error(f"注册到资源管理器失败: {e}")
    
    async def initialize(self) -> None:
        """初始化资源"""
        if not self._initialized:
            # 创建默认缓存
            self._default_cache = MemoryCache()
            await self._default_cache.initialize()
            self._caches["default"] = self._default_cache
            
            self._initialized = True
            self.logger.info("缓存管理器初始化完成")
    
    async def cleanup(self) -> None:
        """清理资源"""
        if not self._disposed:
            # 清理所有缓存
            for cache in self._caches.values():
                if hasattr(cache, 'cleanup'):
                    await cache.cleanup()
            
            self._caches.clear()
            self._default_cache = None
            self._disposed = True
            self.logger.info("缓存管理器资源清理完成")
    
    async def health_check(self) -> bool:
        """健康检查"""
        try:
            if self._disposed:
                return False
            
            # 检查所有缓存的健康状态
            for name, cache in self._caches.items():
                if hasattr(cache, 'health_check'):
                    if not await cache.health_check():
                        self.logger.warning(f"缓存 {name} 健康检查失败")
                        return False
            
            return True
        except Exception as e:
            self.logger.error(f"健康检查失败: {e}")
            return False
    
    def register_cache(self, name: str, cache: CacheInterface) -> None:
        """注册缓存实例"""
        self._caches[name] = cache
        self.logger.info(f"注册缓存: {name}")
    
    def get_cache(self, name: str = "default") -> Optional[CacheInterface]:
        """获取缓存实例"""
        return self._caches.get(name, self._default_cache)
    
    async def get_all_stats(self) -> Dict[str, CacheStats]:
        """获取所有缓存的统计信息"""
        stats = {}
        for name, cache in self._caches.items():
            try:
                stats[name] = await cache.get_stats()
            except Exception as e:
                self.logger.error(f"获取缓存 {name} 统计失败: {e}")
        return stats
    
    async def cleanup_all_expired(self) -> Dict[str, int]:
        """清理所有缓存的过期条目"""
        results = {}
        for name, cache in self._caches.items():
            try:
                results[name] = await cache.cleanup_expired()
            except Exception as e:
                self.logger.error(f"清理缓存 {name} 过期条目失败: {e}")
                results[name] = 0
        return results
    
    async def clear_all(self) -> None:
        """清空所有缓存"""
        for name, cache in self._caches.items():
            try:
                await cache.clear()
                self.logger.info(f"清空缓存: {name}")
            except Exception as e:
                self.logger.error(f"清空缓存 {name} 失败: {e}")


# 全局缓存管理器实例
_cache_manager: Optional[CacheManager] = None


def get_cache_manager() -> CacheManager:
    """获取全局缓存管理器实例"""
    global _cache_manager
    if _cache_manager is None:
        _cache_manager = CacheManager()
    return _cache_manager


@asynccontextmanager
async def managed_cache(
    cache_type: str = "memory",
    **kwargs
):
    """缓存管理上下文管理器"""
    if cache_type == "memory":
        cache = MemoryCache(**kwargs)
    else:
        raise ValueError(f"不支持的缓存类型: {cache_type}")
    
    try:
        await cache.initialize()
        yield cache
    finally:
        await cache.cleanup()


# 缓存装饰器
def cached(
    cache_name: str = "default",
    ttl: Optional[float] = None,
    key_generator: Optional[Callable] = None
):
    """缓存装饰器
    
    Args:
        cache_name: 缓存名称
        ttl: 缓存TTL
        key_generator: 自定义键生成器
    """
    def decorator(func):
        async def async_wrapper(*args, **kwargs):
            cache_manager = get_cache_manager()
            if not cache_manager._initialized:
                await cache_manager.initialize()
            
            cache = cache_manager.get_cache(cache_name)
            if cache is None:
                # 如果缓存不可用，直接执行函数
                return await func(*args, **kwargs)
            
            # 生成缓存键
            if key_generator:
                cache_key = key_generator(*args, **kwargs)
            else:
                cache_key = CacheKeyGenerator.generate_key(
                    func.__name__,
                    args,
                    kwargs
                )
            
            # 尝试从缓存获取
            cached_result = await cache.get(cache_key)
            if cached_result is not None:
                return cached_result
            
            # 执行函数并缓存结果
            result = await func(*args, **kwargs)
            await cache.set(cache_key, result, ttl)
            
            return result
        
        def sync_wrapper(*args, **kwargs):
            # 对于同步函数，需要在事件循环中运行
            try:
                loop = asyncio.get_event_loop()
                return loop.run_until_complete(async_wrapper(*args, **kwargs))
            except RuntimeError:
                # 如果没有事件循环，直接执行函数
                return func(*args, **kwargs)
        
        if asyncio.iscoroutinefunction(func):
            return async_wrapper
        else:
            return sync_wrapper
    
    return decorator