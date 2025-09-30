"""
改进的缓存系统模块

解决内存泄漏和资源管理问题，提供智能的内存管理和监控功能。
"""

import asyncio
import gc
import hashlib
import json
import psutil
import time
import threading
import weakref
from abc import ABC, abstractmethod
from collections import OrderedDict
from contextlib import asynccontextmanager
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Set, Tuple, Union, Callable
from datetime import datetime, timedelta
import pickle
import sys

from .logging_config import get_logger
from .resource_manager import ManagedResource, get_resource_manager


@dataclass
class MemoryInfo:
    """内存信息"""
    total_memory: int
    available_memory: int
    used_memory: int
    memory_percent: float
    cache_memory: int
    
    @property
    def is_memory_pressure(self) -> bool:
        """是否存在内存压力"""
        return self.memory_percent > 80.0
    
    @property
    def is_critical_memory(self) -> bool:
        """是否内存严重不足"""
        return self.memory_percent > 90.0


@dataclass
class ImprovedCacheEntry:
    """改进的缓存条目"""
    key: str
    value: Any
    created_at: float
    accessed_at: float
    ttl: Optional[float] = None
    access_count: int = 0
    size: int = 0
    priority: int = 1  # 优先级：1-低，2-中，3-高
    
    def is_expired(self) -> bool:
        """检查是否过期"""
        if self.ttl is None:
            return False
        return time.time() > self.created_at + self.ttl
    
    def touch(self) -> None:
        """更新访问时间"""
        self.accessed_at = time.time()
        self.access_count += 1
    
    def get_age(self) -> float:
        """获取条目年龄（秒）"""
        return time.time() - self.created_at
    
    def get_idle_time(self) -> float:
        """获取空闲时间（秒）"""
        return time.time() - self.accessed_at


@dataclass
class ImprovedCacheStats:
    """改进的缓存统计信息"""
    hits: int = 0
    misses: int = 0
    sets: int = 0
    deletes: int = 0
    evictions: int = 0
    expired: int = 0
    memory_evictions: int = 0  # 因内存压力而淘汰的条目数
    total_size: int = 0
    entry_count: int = 0
    memory_usage: int = 0
    peak_memory_usage: int = 0
    
    @property
    def hit_rate(self) -> float:
        """命中率"""
        total = self.hits + self.misses
        return self.hits / total if total > 0 else 0.0
    
    @property
    def miss_rate(self) -> float:
        """未命中率"""
        return 1.0 - self.hit_rate
    
    @property
    def eviction_rate(self) -> float:
        """淘汰率"""
        total_ops = self.sets + self.deletes
        return self.evictions / total_ops if total_ops > 0 else 0.0


class MemoryMonitor:
    """内存监控器"""
    
    def __init__(self, check_interval: float = 5.0):
        self.check_interval = check_interval
        self.logger = get_logger('cache.memory_monitor')
        self._monitoring = False
        self._monitor_task: Optional[asyncio.Task] = None
        self._callbacks: List[Callable[[MemoryInfo], None]] = []
        
    def add_callback(self, callback: Callable[[MemoryInfo], None]) -> None:
        """添加内存状态变化回调"""
        self._callbacks.append(callback)
    
    def remove_callback(self, callback: Callable[[MemoryInfo], None]) -> None:
        """移除内存状态变化回调"""
        if callback in self._callbacks:
            self._callbacks.remove(callback)
    
    def get_memory_info(self) -> MemoryInfo:
        """获取当前内存信息"""
        try:
            memory = psutil.virtual_memory()
            process = psutil.Process()
            process_memory = process.memory_info()
            
            return MemoryInfo(
                total_memory=memory.total,
                available_memory=memory.available,
                used_memory=memory.used,
                memory_percent=memory.percent,
                cache_memory=process_memory.rss
            )
        except Exception as e:
            self.logger.error(f"获取内存信息失败: {e}")
            # 返回默认值
            return MemoryInfo(
                total_memory=0,
                available_memory=0,
                used_memory=0,
                memory_percent=0.0,
                cache_memory=0
            )
    
    async def start_monitoring(self) -> None:
        """开始内存监控"""
        if self._monitoring:
            return
        
        self._monitoring = True
        self._monitor_task = asyncio.create_task(self._monitor_loop())
        self.logger.info("内存监控已启动")
    
    async def stop_monitoring(self) -> None:
        """停止内存监控"""
        self._monitoring = False
        if self._monitor_task:
            self._monitor_task.cancel()
            try:
                await self._monitor_task
            except asyncio.CancelledError:
                pass
        self.logger.info("内存监控已停止")
    
    async def _monitor_loop(self) -> None:
        """监控循环"""
        while self._monitoring:
            try:
                memory_info = self.get_memory_info()
                
                # 通知所有回调
                for callback in self._callbacks:
                    try:
                        callback(memory_info)
                    except Exception as e:
                        self.logger.error(f"内存监控回调执行失败: {e}")
                
                await asyncio.sleep(self.check_interval)
                
            except asyncio.CancelledError:
                break
            except Exception as e:
                self.logger.error(f"内存监控循环异常: {e}")
                await asyncio.sleep(self.check_interval)


class ImprovedMemoryCache(ManagedResource):
    """改进的内存缓存实现"""
    
    def __init__(
        self,
        max_size: int = 1000,
        max_memory: Optional[int] = None,  # 最大内存使用（字节）
        default_ttl: Optional[float] = 3600,
        cleanup_interval: float = 300,
        eviction_policy: str = "adaptive",  # adaptive, lru, lfu, fifo
        memory_pressure_threshold: float = 80.0,
        critical_memory_threshold: float = 90.0
    ):
        """初始化改进的内存缓存
        
        Args:
            max_size: 最大缓存条目数
            max_memory: 最大内存使用（字节）
            default_ttl: 默认TTL（秒）
            cleanup_interval: 清理间隔（秒）
            eviction_policy: 淘汰策略
            memory_pressure_threshold: 内存压力阈值（百分比）
            critical_memory_threshold: 严重内存不足阈值（百分比）
        """
        super().__init__(resource_id=f"improved_memory_cache_{id(self)}")
        
        self.max_size = max_size
        self.max_memory = max_memory or (100 * 1024 * 1024)  # 默认100MB
        self.default_ttl = default_ttl
        self.cleanup_interval = cleanup_interval
        self.eviction_policy = eviction_policy
        self.memory_pressure_threshold = memory_pressure_threshold
        self.critical_memory_threshold = critical_memory_threshold
        
        self._cache: OrderedDict[str, ImprovedCacheEntry] = OrderedDict()
        self._stats = ImprovedCacheStats()
        self._lock = asyncio.Lock()
        self._cleanup_task: Optional[asyncio.Task] = None
        self._memory_monitor = MemoryMonitor()
        self._last_gc_time = time.time()
        self._gc_interval = 60.0  # GC间隔（秒）
        
        self.logger = get_logger('cache.improved_memory')
        
        # 注册内存监控回调
        self._memory_monitor.add_callback(self._on_memory_change)
        
        # 注册到资源管理器
        asyncio.create_task(self._register_to_manager())
    
    async def _register_to_manager(self) -> None:
        """注册到资源管理器"""
        try:
            resource_manager = get_resource_manager()
            await resource_manager.register_resource(self, auto_cleanup=True)
            self.logger.debug("改进的内存缓存已注册到资源管理器")
        except Exception as e:
            self.logger.error(f"注册到资源管理器失败: {e}")
    
    async def initialize(self) -> None:
        """初始化资源"""
        if not self._initialized:
            # 启动清理任务
            self._cleanup_task = asyncio.create_task(self._cleanup_loop())
            
            # 启动内存监控
            await self._memory_monitor.start_monitoring()
            
            self._initialized = True
            self.logger.info("改进的内存缓存初始化完成")
    
    async def cleanup(self) -> None:
        """清理资源"""
        if not self._disposed:
            # 停止内存监控
            await self._memory_monitor.stop_monitoring()
            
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
                self._stats = ImprovedCacheStats()
            
            # 强制垃圾回收
            gc.collect()
            
            self._disposed = True
            self.logger.info("改进的内存缓存资源清理完成")
    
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
            
            # 检查内存使用是否正常
            memory_info = self._memory_monitor.get_memory_info()
            if memory_info.is_critical_memory:
                self.logger.warning("系统内存严重不足")
                return False
            
            return True
        except Exception as e:
            self.logger.error(f"健康检查失败: {e}")
            return False
    
    def _on_memory_change(self, memory_info: MemoryInfo) -> None:
        """内存状态变化回调"""
        try:
            if memory_info.is_critical_memory:
                # 严重内存不足，立即清理
                asyncio.create_task(self._emergency_cleanup())
            elif memory_info.is_memory_pressure:
                # 内存压力，积极清理
                asyncio.create_task(self._aggressive_cleanup())
        except Exception as e:
            self.logger.error(f"内存状态变化处理失败: {e}")
    
    async def _emergency_cleanup(self) -> None:
        """紧急清理"""
        async with self._lock:
            original_count = len(self._cache)
            
            # 清理50%的缓存
            cleanup_count = max(1, original_count // 2)
            await self._evict_entries(cleanup_count, reason="emergency")
            
            # 强制垃圾回收
            gc.collect()
            
            self.logger.warning(f"紧急清理完成，清理了 {cleanup_count} 个条目")
    
    async def _aggressive_cleanup(self) -> None:
        """积极清理"""
        async with self._lock:
            # 清理过期条目
            expired_count = await self._cleanup_expired_entries()
            
            # 如果内存使用仍然过高，清理低优先级条目
            if self._get_memory_usage() > self.max_memory * 0.8:
                low_priority_count = await self._cleanup_low_priority_entries()
                self.logger.info(f"积极清理完成，清理过期条目 {expired_count} 个，低优先级条目 {low_priority_count} 个")
    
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
                self._update_memory_stats()
                return None
            
            # 更新访问信息
            entry.touch()
            self._stats.hits += 1
            
            # 自适应策略：移到末尾
            if self.eviction_policy in ["adaptive", "lru"]:
                self._cache.move_to_end(key)
            
            return entry.value
    
    async def set(
        self, 
        key: str, 
        value: Any, 
        ttl: Optional[float] = None,
        priority: int = 1
    ) -> bool:
        """设置缓存值"""
        async with self._lock:
            try:
                # 计算值大小
                size = self._calculate_size(value)
                
                # 检查单个条目是否超过内存限制
                if size > self.max_memory * 0.1:  # 单个条目不能超过总内存的10%
                    self.logger.warning(f"条目 {key} 大小 {size} 字节超过限制，拒绝缓存")
                    return False
                
                # 使用默认TTL
                if ttl is None:
                    ttl = self.default_ttl
                
                current_time = time.time()
                
                # 如果键已存在，更新
                if key in self._cache:
                    entry = self._cache[key]
                    old_size = entry.size
                    entry.value = value
                    entry.created_at = current_time
                    entry.accessed_at = current_time
                    entry.ttl = ttl
                    entry.size = size
                    entry.priority = priority
                    entry.access_count = 0
                else:
                    # 检查是否需要淘汰
                    while (len(self._cache) >= self.max_size or 
                           self._get_memory_usage() + size > self.max_memory):
                        if not await self._evict_entries(1):
                            # 无法淘汰更多条目
                            self.logger.warning("无法为新条目腾出空间")
                            return False
                    
                    # 创建新条目
                    entry = ImprovedCacheEntry(
                        key=key,
                        value=value,
                        created_at=current_time,
                        accessed_at=current_time,
                        ttl=ttl,
                        size=size,
                        priority=priority
                    )
                    self._cache[key] = entry
                
                self._stats.sets += 1
                self._update_memory_stats()
                
                # 定期垃圾回收
                if current_time - self._last_gc_time > self._gc_interval:
                    gc.collect()
                    self._last_gc_time = current_time
                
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
                self._update_memory_stats()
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
                self._update_memory_stats()
                return False
            
            return True
    
    async def clear(self) -> None:
        """清空缓存"""
        async with self._lock:
            self._cache.clear()
            self._stats = ImprovedCacheStats()
            gc.collect()
    
    async def get_stats(self) -> ImprovedCacheStats:
        """获取缓存统计"""
        async with self._lock:
            self._stats.entry_count = len(self._cache)
            self._stats.memory_usage = self._get_memory_usage()
            return self._stats
    
    async def cleanup_expired(self) -> int:
        """清理过期条目"""
        async with self._lock:
            return await self._cleanup_expired_entries()
    
    async def _cleanup_expired_entries(self) -> int:
        """清理过期条目（内部方法）"""
        expired_keys = []
        
        for key, entry in self._cache.items():
            if entry.is_expired():
                expired_keys.append(key)
        
        for key in expired_keys:
            del self._cache[key]
            self._stats.expired += 1
        
        if expired_keys:
            self._update_memory_stats()
        
        return len(expired_keys)
    
    async def _cleanup_low_priority_entries(self) -> int:
        """清理低优先级条目"""
        # 按优先级和访问时间排序
        sorted_items = sorted(
            self._cache.items(),
            key=lambda x: (x[1].priority, x[1].accessed_at)
        )
        
        cleanup_count = 0
        target_count = len(self._cache) // 4  # 清理25%的低优先级条目
        
        for key, entry in sorted_items[:target_count]:
            if entry.priority <= 1:  # 只清理低优先级条目
                if key in self._cache:
                    del self._cache[key]
                    cleanup_count += 1
                    self._stats.evictions += 1
        
        if cleanup_count > 0:
            self._update_memory_stats()
        
        return cleanup_count
    
    async def _evict_entries(self, count: int, reason: str = "normal") -> bool:
        """淘汰条目"""
        if not self._cache:
            return False
        
        evicted = 0
        
        if self.eviction_policy == "adaptive":
            # 自适应策略：结合LRU和优先级
            sorted_items = sorted(
                self._cache.items(),
                key=lambda x: (x[1].priority, x[1].accessed_at, x[1].get_idle_time())
            )
        elif self.eviction_policy == "lru":
            # LRU策略
            sorted_items = list(self._cache.items())
        elif self.eviction_policy == "lfu":
            # LFU策略
            sorted_items = sorted(
                self._cache.items(),
                key=lambda x: x[1].access_count
            )
        elif self.eviction_policy == "fifo":
            # FIFO策略
            sorted_items = sorted(
                self._cache.items(),
                key=lambda x: x[1].created_at
            )
        else:
            sorted_items = list(self._cache.items())
        
        # 执行淘汰
        for key, _ in sorted_items[:count]:
            if key in self._cache:
                del self._cache[key]
                evicted += 1
                if reason == "emergency":
                    self._stats.memory_evictions += 1
                else:
                    self._stats.evictions += 1
        
        self._update_memory_stats()
        return evicted > 0
    
    def _calculate_size(self, value: Any) -> int:
        """计算值的大小"""
        try:
            return sys.getsizeof(pickle.dumps(value))
        except Exception:
            # 如果无法序列化，使用估算
            return sys.getsizeof(value)
    
    def _get_memory_usage(self) -> int:
        """获取当前内存使用"""
        return sum(entry.size for entry in self._cache.values())
    
    def _update_memory_stats(self) -> None:
        """更新内存统计"""
        current_usage = self._get_memory_usage()
        self._stats.total_size = current_usage
        self._stats.memory_usage = current_usage
        
        if current_usage > self._stats.peak_memory_usage:
            self._stats.peak_memory_usage = current_usage
    
    async def _cleanup_loop(self) -> None:
        """清理循环"""
        while not self._disposed:
            try:
                await asyncio.sleep(self.cleanup_interval)
                
                # 清理过期条目
                expired_count = await self.cleanup_expired()
                if expired_count > 0:
                    self.logger.debug(f"清理了 {expired_count} 个过期条目")
                
                # 检查内存使用
                memory_usage = self._get_memory_usage()
                if memory_usage > self.max_memory * 0.9:
                    # 内存使用过高，主动清理
                    await self._aggressive_cleanup()
                
            except asyncio.CancelledError:
                break
            except Exception as e:
                self.logger.error(f"清理循环异常: {e}")


# 全局改进缓存管理器
_improved_cache_manager: Optional[ImprovedMemoryCache] = None


def get_improved_cache_manager() -> ImprovedMemoryCache:
    """获取全局改进缓存管理器实例"""
    global _improved_cache_manager
    if _improved_cache_manager is None:
        _improved_cache_manager = ImprovedMemoryCache()
    return _improved_cache_manager


async def cleanup_improved_cache():
    """清理全局改进缓存"""
    global _improved_cache_manager
    if _improved_cache_manager:
        await _improved_cache_manager.cleanup()
        _improved_cache_manager = None