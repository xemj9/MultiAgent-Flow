"""应用程序级别的资源管理和生命周期控制。"""

import asyncio
import signal
import sys
from contextlib import asynccontextmanager
from typing import Any, Dict, List, Optional, Set
import logging
from datetime import datetime

from ..utils.logging_config import get_logger
from ..utils.resource_manager import get_resource_manager, cleanup_global_resources
from ..tools.base import get_tool_registry
from ..agents.base_agent import BaseAgent


class ApplicationManager:
    """应用程序管理器，负责整个应用的生命周期管理"""
    
    def __init__(self, name: str = "MultiAgent-Flow"):
        self.name = name
        self.logger = get_logger('application')
        self.started_at: Optional[datetime] = None
        self.shutdown_event = asyncio.Event()
        self._agents: Set[BaseAgent] = set()
        self._background_tasks: Set[asyncio.Task] = set()
        self._shutdown_handlers: List[callable] = []
        self._startup_handlers: List[callable] = []
        
    def add_agent(self, agent: BaseAgent) -> None:
        """添加Agent到应用管理器"""
        self._agents.add(agent)
        self.logger.info(f"添加Agent: {agent.name}")
    
    def remove_agent(self, agent: BaseAgent) -> None:
        """从应用管理器移除Agent"""
        self._agents.discard(agent)
        self.logger.info(f"移除Agent: {agent.name}")
    
    def add_startup_handler(self, handler: callable) -> None:
        """添加启动处理器"""
        self._startup_handlers.append(handler)
    
    def add_shutdown_handler(self, handler: callable) -> None:
        """添加关闭处理器"""
        self._shutdown_handlers.append(handler)
    
    def create_background_task(self, coro) -> asyncio.Task:
        """创建后台任务"""
        task = asyncio.create_task(coro)
        self._background_tasks.add(task)
        task.add_done_callback(self._background_tasks.discard)
        return task
    
    async def startup(self) -> None:
        """启动应用程序"""
        self.logger.info(f"启动应用程序: {self.name}")
        self.started_at = datetime.now()
        
        # 设置信号处理器
        self._setup_signal_handlers()
        
        # 执行启动处理器
        for handler in self._startup_handlers:
            try:
                if asyncio.iscoroutinefunction(handler):
                    await handler()
                else:
                    handler()
            except Exception as e:
                self.logger.error(f"启动处理器执行失败: {e}")
        
        # 初始化所有Agent
        for agent in self._agents:
            try:
                if not agent.is_initialized:
                    await agent.initialize()
            except Exception as e:
                self.logger.error(f"初始化Agent {agent.name} 失败: {e}")
        
        # 初始化工具注册表
        tool_registry = get_tool_registry()
        await tool_registry.initialize_all()
        
        self.logger.info("应用程序启动完成")
    
    async def shutdown(self) -> None:
        """关闭应用程序"""
        self.logger.info("开始关闭应用程序")
        
        # 设置关闭事件
        self.shutdown_event.set()
        
        # 执行关闭处理器
        for handler in reversed(self._shutdown_handlers):
            try:
                if asyncio.iscoroutinefunction(handler):
                    await handler()
                else:
                    handler()
            except Exception as e:
                self.logger.error(f"关闭处理器执行失败: {e}")
        
        # 取消所有后台任务
        if self._background_tasks:
            self.logger.info(f"取消 {len(self._background_tasks)} 个后台任务")
            for task in self._background_tasks:
                task.cancel()
            
            # 等待任务完成
            await asyncio.gather(*self._background_tasks, return_exceptions=True)
        
        # 清理所有Agent
        if self._agents:
            self.logger.info(f"清理 {len(self._agents)} 个Agent")
            cleanup_tasks = []
            for agent in self._agents:
                if not agent.is_disposed:
                    cleanup_tasks.append(agent.cleanup())
            
            if cleanup_tasks:
                await asyncio.gather(*cleanup_tasks, return_exceptions=True)
        
        # 清理工具注册表
        tool_registry = get_tool_registry()
        await tool_registry.cleanup_all()
        
        # 清理全局资源
        await cleanup_global_resources()
        
        self.logger.info("应用程序关闭完成")
    
    def _setup_signal_handlers(self) -> None:
        """设置信号处理器"""
        if sys.platform != 'win32':
            for sig in (signal.SIGTERM, signal.SIGINT):
                signal.signal(sig, self._signal_handler)
    
    def _signal_handler(self, signum, frame):
        """信号处理器"""
        self.logger.info(f"收到信号 {signum}，开始关闭应用程序")
        asyncio.create_task(self.shutdown())
    
    async def get_status(self) -> Dict[str, Any]:
        """获取应用程序状态"""
        resource_manager = get_resource_manager()
        resource_stats = await resource_manager.get_resource_stats()
        
        tool_registry = get_tool_registry()
        tool_health = await tool_registry.health_check_all()
        
        agent_status = {}
        for agent in self._agents:
            try:
                agent_status[agent.name] = await agent.get_health_status()
            except Exception as e:
                agent_status[agent.name] = {"status": "error", "error": str(e)}
        
        return {
            "name": self.name,
            "started_at": self.started_at.isoformat() if self.started_at else None,
            "uptime": (datetime.now() - self.started_at).total_seconds() if self.started_at else 0,
            "agents": agent_status,
            "tools": tool_health,
            "resources": resource_stats,
            "background_tasks": len(self._background_tasks)
        }
    
    @asynccontextmanager
    async def lifespan(self):
        """应用程序生命周期上下文管理器"""
        try:
            await self.startup()
            yield self
        finally:
            await self.shutdown()


# 全局应用管理器实例
_app_manager: Optional[ApplicationManager] = None


def get_application_manager(name: str = "MultiAgent-Flow") -> ApplicationManager:
    """获取全局应用管理器实例"""
    global _app_manager
    if _app_manager is None:
        _app_manager = ApplicationManager(name)
    return _app_manager


@asynccontextmanager
async def managed_application(name: str = "MultiAgent-Flow"):
    """应用程序管理上下文管理器"""
    app_manager = get_application_manager(name)
    async with app_manager.lifespan():
        yield app_manager