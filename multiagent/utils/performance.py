"""Performance monitoring utilities for MultiAgent-Flow."""

import time
import psutil
import asyncio
from typing import Dict, Any, Optional, List
from dataclasses import dataclass, field
from datetime import datetime
import logging


@dataclass
class PerformanceMetrics:
    """Performance metrics data structure."""
    timestamp: datetime = field(default_factory=datetime.now)
    cpu_percent: float = 0.0
    memory_percent: float = 0.0
    memory_used_mb: float = 0.0
    execution_time: float = 0.0
    operation_name: str = ""
    additional_data: Dict[str, Any] = field(default_factory=dict)


class PerformanceMonitor:
    """Performance monitoring and profiling utilities."""
    
    def __init__(self, name: str = "default"):
        """Initialize performance monitor.
        
        Args:
            name: Monitor instance name
        """
        self.name = name
        self.logger = logging.getLogger(f"performance.{name}")
        self.metrics_history: List[PerformanceMetrics] = []
        self._start_time: Optional[float] = None
        self._operation_name: Optional[str] = None
        
    def start_timing(self, operation_name: str = "operation") -> None:
        """Start timing an operation.
        
        Args:
            operation_name: Name of the operation being timed
        """
        self._start_time = time.time()
        self._operation_name = operation_name
        self.logger.debug(f"开始计时操作: {operation_name}")
        
    def stop_timing(self) -> float:
        """Stop timing and return elapsed time.
        
        Returns:
            Elapsed time in seconds
        """
        if self._start_time is None:
            self.logger.warning("计时未开始，无法停止")
            return 0.0
            
        elapsed = time.time() - self._start_time
        self.logger.debug(f"操作 {self._operation_name} 耗时: {elapsed:.4f}秒")
        
        # Record metrics
        metrics = self._collect_system_metrics()
        metrics.execution_time = elapsed
        metrics.operation_name = self._operation_name or "unknown"
        self.metrics_history.append(metrics)
        
        # Reset
        self._start_time = None
        self._operation_name = None
        
        return elapsed
        
    def _collect_system_metrics(self) -> PerformanceMetrics:
        """Collect current system performance metrics.
        
        Returns:
            Current performance metrics
        """
        try:
            process = psutil.Process()
            memory_info = process.memory_info()
            
            return PerformanceMetrics(
                cpu_percent=process.cpu_percent(),
                memory_percent=process.memory_percent(),
                memory_used_mb=memory_info.rss / 1024 / 1024,
            )
        except Exception as e:
            self.logger.warning(f"收集系统指标失败: {e}")
            return PerformanceMetrics()
            
    async def profile_async_operation(self, operation_name: str, coro):
        """Profile an async operation.
        
        Args:
            operation_name: Name of the operation
            coro: Coroutine to profile
            
        Returns:
            Operation result and metrics
        """
        self.start_timing(operation_name)
        try:
            result = await coro
            return result
        finally:
            self.stop_timing()
            
    def get_metrics_summary(self) -> Dict[str, Any]:
        """Get summary of collected metrics.
        
        Returns:
            Metrics summary
        """
        if not self.metrics_history:
            return {"message": "暂无性能数据"}
            
        total_operations = len(self.metrics_history)
        avg_execution_time = sum(m.execution_time for m in self.metrics_history) / total_operations
        avg_cpu = sum(m.cpu_percent for m in self.metrics_history) / total_operations
        avg_memory = sum(m.memory_percent for m in self.metrics_history) / total_operations
        
        return {
            "total_operations": total_operations,
            "average_execution_time": round(avg_execution_time, 4),
            "average_cpu_percent": round(avg_cpu, 2),
            "average_memory_percent": round(avg_memory, 2),
            "latest_metrics": self.metrics_history[-1] if self.metrics_history else None
        }
        
    def clear_history(self) -> None:
        """Clear metrics history."""
        self.metrics_history.clear()
        self.logger.info("性能监控历史已清空")