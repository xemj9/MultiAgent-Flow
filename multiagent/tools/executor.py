"""工具执行器 - 统一的工具执行和调度机制"""

import asyncio
import time
from typing import Any, Dict, List, Optional, Union, Callable
from dataclasses import dataclass, field
from enum import Enum
import logging
from concurrent.futures import ThreadPoolExecutor
import traceback

from .base import BaseTool, ToolExecutionError, ToolValidationError
from .decorators import get_tool_registry, get_tool_manager
from ..utils.logging_config import get_logger


class ExecutionMode(Enum):
    """执行模式"""
    SYNC = "sync"           # 同步执行
    ASYNC = "async"         # 异步执行
    PARALLEL = "parallel"   # 并行执行
    SEQUENTIAL = "sequential"  # 顺序执行


class ExecutionPriority(Enum):
    """执行优先级"""
    LOW = 1
    NORMAL = 2
    HIGH = 3
    CRITICAL = 4


@dataclass
class ToolExecutionRequest:
    """工具执行请求"""
    tool_name: str
    method: str = "execute"
    parameters: Dict[str, Any] = field(default_factory=dict)
    priority: ExecutionPriority = ExecutionPriority.NORMAL
    timeout: Optional[float] = None
    retry_count: int = 0
    max_retries: int = 3
    retry_delay: float = 1.0
    callback: Optional[Callable] = None
    context: Dict[str, Any] = field(default_factory=dict)
    request_id: Optional[str] = None


@dataclass
class ToolExecutionResult:
    """工具执行结果"""
    request_id: str
    tool_name: str
    method: str
    success: bool
    result: Any = None
    error: Optional[str] = None
    execution_time: float = 0.0
    start_time: float = 0.0
    end_time: float = 0.0
    retry_count: int = 0
    metadata: Dict[str, Any] = field(default_factory=dict)


class ToolExecutor:
    """工具执行器 - 负责工具的统一执行和调度"""
    
    def __init__(
        self,
        max_concurrent_executions: int = 10,
        default_timeout: float = 30.0,
        enable_metrics: bool = True,
        thread_pool_size: int = 4
    ):
        """初始化工具执行器
        
        Args:
            max_concurrent_executions: 最大并发执行数
            default_timeout: 默认超时时间
            enable_metrics: 是否启用指标收集
            thread_pool_size: 线程池大小
        """
        self.logger = get_logger(self.__class__.__name__)
        self.max_concurrent_executions = max_concurrent_executions
        self.default_timeout = default_timeout
        self.enable_metrics = enable_metrics
        
        # 执行状态
        self._running_tasks: Dict[str, asyncio.Task] = {}
        self._execution_queue: asyncio.Queue = asyncio.Queue()
        self._semaphore = asyncio.Semaphore(max_concurrent_executions)
        self._thread_pool = ThreadPoolExecutor(max_workers=thread_pool_size)
        
        # 工具注册表
        self._tool_registry = get_tool_registry()
        self._tool_manager = get_tool_manager()
        
        # 指标收集
        self._execution_metrics: Dict[str, Any] = {
            "total_executions": 0,
            "successful_executions": 0,
            "failed_executions": 0,
            "average_execution_time": 0.0,
            "tool_usage_stats": {},
            "error_stats": {}
        }
        
        # 执行历史
        self._execution_history: List[ToolExecutionResult] = []
        self._max_history_size = 1000
        
        self._initialized = False
        self._shutdown = False
    
    async def initialize(self) -> None:
        """初始化执行器"""
        if self._initialized:
            return
        
        self.logger.info("初始化工具执行器")
        
        # 启动执行队列处理器
        asyncio.create_task(self._process_execution_queue())
        
        self._initialized = True
        self.logger.info(f"工具执行器初始化完成，最大并发数: {self.max_concurrent_executions}")
    
    async def shutdown(self) -> None:
        """关闭执行器"""
        if self._shutdown:
            return
        
        self.logger.info("关闭工具执行器")
        self._shutdown = True
        
        # 等待所有运行中的任务完成
        if self._running_tasks:
            self.logger.info(f"等待 {len(self._running_tasks)} 个任务完成")
            await asyncio.gather(*self._running_tasks.values(), return_exceptions=True)
        
        # 关闭线程池
        self._thread_pool.shutdown(wait=True)
        
        self.logger.info("工具执行器已关闭")
    
    async def execute_tool(
        self,
        tool_name: str,
        method: str = "execute",
        parameters: Optional[Dict[str, Any]] = None,
        **kwargs
    ) -> ToolExecutionResult:
        """执行单个工具
        
        Args:
            tool_name: 工具名称
            method: 执行方法
            parameters: 执行参数
            **kwargs: 其他参数
            
        Returns:
            执行结果
        """
        if not self._initialized:
            await self.initialize()
        
        # 创建执行请求
        request = ToolExecutionRequest(
            tool_name=tool_name,
            method=method,
            parameters=parameters or {},
            **kwargs
        )
        
        # 生成请求ID
        if not request.request_id:
            request.request_id = f"{tool_name}_{method}_{int(time.time() * 1000)}"
        
        return await self._execute_single_request(request)
    
    async def execute_tools_parallel(
        self,
        requests: List[ToolExecutionRequest]
    ) -> List[ToolExecutionResult]:
        """并行执行多个工具
        
        Args:
            requests: 执行请求列表
            
        Returns:
            执行结果列表
        """
        if not self._initialized:
            await self.initialize()
        
        self.logger.info(f"并行执行 {len(requests)} 个工具")
        
        # 创建执行任务
        tasks = []
        for request in requests:
            if not request.request_id:
                request.request_id = f"{request.tool_name}_{request.method}_{int(time.time() * 1000)}"
            
            task = asyncio.create_task(self._execute_single_request(request))
            tasks.append(task)
        
        # 等待所有任务完成
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        # 处理异常结果
        processed_results = []
        for i, result in enumerate(results):
            if isinstance(result, Exception):
                error_result = ToolExecutionResult(
                    request_id=requests[i].request_id,
                    tool_name=requests[i].tool_name,
                    method=requests[i].method,
                    success=False,
                    error=str(result),
                    execution_time=0.0
                )
                processed_results.append(error_result)
            else:
                processed_results.append(result)
        
        return processed_results
    
    async def execute_tools_sequential(
        self,
        requests: List[ToolExecutionRequest]
    ) -> List[ToolExecutionResult]:
        """顺序执行多个工具
        
        Args:
            requests: 执行请求列表
            
        Returns:
            执行结果列表
        """
        if not self._initialized:
            await self.initialize()
        
        self.logger.info(f"顺序执行 {len(requests)} 个工具")
        
        results = []
        for request in requests:
            if not request.request_id:
                request.request_id = f"{request.tool_name}_{request.method}_{int(time.time() * 1000)}"
            
            result = await self._execute_single_request(request)
            results.append(result)
            
            # 如果执行失败且没有设置继续执行，则停止
            if not result.success and not request.context.get('continue_on_error', False):
                self.logger.warning(f"工具 {request.tool_name} 执行失败，停止后续执行")
                break
        
        return results
    
    async def _execute_single_request(self, request: ToolExecutionRequest) -> ToolExecutionResult:
        """执行单个请求"""
        start_time = time.time()
        
        try:
            # 获取工具实例
            tool = await self._get_tool_instance(request.tool_name)
            if not tool:
                raise ToolExecutionError(
                    request.tool_name,
                    f"Tool '{request.tool_name}' not found"
                )
            
            # 验证参数
            if hasattr(tool, 'validate_parameters'):
                is_valid = await tool.validate_parameters(**request.parameters)
                if not is_valid:
                    raise ToolValidationError(
                        request.tool_name,
                        "Parameter validation failed"
                    )
            
            # 执行工具
            async with self._semaphore:  # 控制并发数
                result = await self._execute_with_timeout_and_retry(
                    tool, request
                )
            
            end_time = time.time()
            execution_time = end_time - start_time
            
            # 创建成功结果
            execution_result = ToolExecutionResult(
                request_id=request.request_id,
                tool_name=request.tool_name,
                method=request.method,
                success=True,
                result=result,
                execution_time=execution_time,
                start_time=start_time,
                end_time=end_time,
                retry_count=request.retry_count
            )
            
            # 更新指标
            if self.enable_metrics:
                await self._update_metrics(execution_result)
            
            # 添加到历史记录
            self._add_to_history(execution_result)
            
            # 执行回调
            if request.callback:
                try:
                    await request.callback(execution_result)
                except Exception as e:
                    self.logger.warning(f"回调执行失败: {e}")
            
            return execution_result
            
        except Exception as e:
            end_time = time.time()
            execution_time = end_time - start_time
            
            # 创建失败结果
            execution_result = ToolExecutionResult(
                request_id=request.request_id,
                tool_name=request.tool_name,
                method=request.method,
                success=False,
                error=str(e),
                execution_time=execution_time,
                start_time=start_time,
                end_time=end_time,
                retry_count=request.retry_count,
                metadata={"traceback": traceback.format_exc()}
            )
            
            # 更新指标
            if self.enable_metrics:
                await self._update_metrics(execution_result)
            
            # 添加到历史记录
            self._add_to_history(execution_result)
            
            self.logger.error(f"工具执行失败: {request.tool_name}.{request.method} - {str(e)}")
            
            return execution_result
    
    async def _execute_with_timeout_and_retry(
        self,
        tool: BaseTool,
        request: ToolExecutionRequest
    ) -> Any:
        """带超时和重试的执行"""
        timeout = request.timeout or self.default_timeout
        last_error = None
        
        for attempt in range(request.max_retries + 1):
            try:
                # 执行工具方法
                if hasattr(tool, request.method):
                    method = getattr(tool, request.method)
                    
                    # 使用超时执行
                    result = await asyncio.wait_for(
                        method(**request.parameters),
                        timeout=timeout
                    )
                    
                    return result
                else:
                    raise AttributeError(f"Tool '{request.tool_name}' has no method '{request.method}'")
                    
            except Exception as e:
                last_error = e
                request.retry_count = attempt
                
                if attempt < request.max_retries:
                    self.logger.warning(
                        f"工具执行失败 (尝试 {attempt + 1}/{request.max_retries + 1}): {str(e)}"
                    )
                    await asyncio.sleep(request.retry_delay * (attempt + 1))
                else:
                    break
        
        # 所有重试都失败了
        raise last_error
    
    async def _get_tool_instance(self, tool_name: str) -> Optional[BaseTool]:
        """获取工具实例"""
        try:
            # 首先尝试从注册表获取
            tool = self._tool_registry.get_tool(tool_name)
            if tool:
                return tool
            
            # 尝试从工具管理器获取
            tool_info = self._tool_manager.get_tool_info(tool_name)
            if tool_info and 'instance' in tool_info:
                return tool_info['instance']
            
            # 尝试创建新实例
            tool_class = self._tool_registry.get_tool_class(tool_name)
            if tool_class:
                # 加载工具配置
                from ..config import load_tool_config
                config = await load_tool_config(tool_name)
                
                # 创建实例
                tool = tool_class(config=config)
                await tool.initialize()
                
                # 注册到注册表
                self._tool_registry.register_tool(tool)
                
                return tool
            
            return None
            
        except Exception as e:
            self.logger.error(f"获取工具实例失败: {tool_name} - {str(e)}")
            return None
    
    async def _process_execution_queue(self) -> None:
        """处理执行队列"""
        while not self._shutdown:
            try:
                # 从队列获取请求
                request = await asyncio.wait_for(
                    self._execution_queue.get(),
                    timeout=1.0
                )
                
                # 创建执行任务
                task = asyncio.create_task(self._execute_single_request(request))
                self._running_tasks[request.request_id] = task
                
                # 任务完成后清理
                def cleanup_task(task_id: str):
                    def _cleanup(task):
                        if task_id in self._running_tasks:
                            del self._running_tasks[task_id]
                    return _cleanup
                
                task.add_done_callback(cleanup_task(request.request_id))
                
            except asyncio.TimeoutError:
                continue
            except Exception as e:
                self.logger.error(f"处理执行队列时出错: {e}")
    
    async def _update_metrics(self, result: ToolExecutionResult) -> None:
        """更新执行指标"""
        self._execution_metrics["total_executions"] += 1
        
        if result.success:
            self._execution_metrics["successful_executions"] += 1
        else:
            self._execution_metrics["failed_executions"] += 1
            
            # 更新错误统计
            error_type = type(result.error).__name__ if result.error else "Unknown"
            if error_type not in self._execution_metrics["error_stats"]:
                self._execution_metrics["error_stats"][error_type] = 0
            self._execution_metrics["error_stats"][error_type] += 1
        
        # 更新工具使用统计
        tool_name = result.tool_name
        if tool_name not in self._execution_metrics["tool_usage_stats"]:
            self._execution_metrics["tool_usage_stats"][tool_name] = {
                "count": 0,
                "success_count": 0,
                "total_time": 0.0,
                "average_time": 0.0
            }
        
        stats = self._execution_metrics["tool_usage_stats"][tool_name]
        stats["count"] += 1
        stats["total_time"] += result.execution_time
        stats["average_time"] = stats["total_time"] / stats["count"]
        
        if result.success:
            stats["success_count"] += 1
        
        # 更新平均执行时间
        total_time = sum(
            stats["total_time"] 
            for stats in self._execution_metrics["tool_usage_stats"].values()
        )
        self._execution_metrics["average_execution_time"] = (
            total_time / self._execution_metrics["total_executions"]
        )
    
    def _add_to_history(self, result: ToolExecutionResult) -> None:
        """添加到执行历史"""
        self._execution_history.append(result)
        
        # 保持历史记录大小限制
        if len(self._execution_history) > self._max_history_size:
            self._execution_history = self._execution_history[-self._max_history_size:]
    
    def get_metrics(self) -> Dict[str, Any]:
        """获取执行指标"""
        return self._execution_metrics.copy()
    
    def get_execution_history(
        self,
        tool_name: Optional[str] = None,
        limit: int = 100
    ) -> List[ToolExecutionResult]:
        """获取执行历史
        
        Args:
            tool_name: 过滤特定工具
            limit: 返回数量限制
            
        Returns:
            执行历史列表
        """
        history = self._execution_history
        
        if tool_name:
            history = [r for r in history if r.tool_name == tool_name]
        
        return history[-limit:]
    
    def get_running_tasks(self) -> Dict[str, str]:
        """获取运行中的任务"""
        return {
            task_id: f"{task_id.split('_')[0]}.{task_id.split('_')[1]}"
            for task_id in self._running_tasks.keys()
        }


# 全局工具执行器实例
_global_executor: Optional[ToolExecutor] = None


def get_tool_executor() -> ToolExecutor:
    """获取全局工具执行器实例"""
    global _global_executor
    if _global_executor is None:
        _global_executor = ToolExecutor()
    return _global_executor


async def execute_tool(
    tool_name: str,
    method: str = "execute",
    parameters: Optional[Dict[str, Any]] = None,
    **kwargs
) -> ToolExecutionResult:
    """便捷函数：执行工具"""
    executor = get_tool_executor()
    return await executor.execute_tool(tool_name, method, parameters, **kwargs)