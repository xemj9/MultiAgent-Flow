"""Base Agent class for MultiAgent-Flow framework."""

import asyncio
from abc import ABC, abstractmethod
from typing import Any, Dict, List, Optional, Union
import logging
from datetime import datetime

from ..config.agent_config import AgentConfig
from ..utils.logging_config import get_logger
from ..utils.trace import TraceRecorder
from ..utils.resource_manager import ManagedResource, get_resource_manager


class BaseAgent(ABC, ManagedResource):
    """Abstract base class for all agents in MultiAgent-Flow."""
    
    def __init__(
        self,
        name: str,
        config: AgentConfig,
        logger: Optional[logging.Logger] = None
    ):
        """Initialize the base agent.
        
        Args:
            name: Agent name
            config: Agent configuration
            logger: Optional logger instance
        """
        # 初始化ManagedResource
        super().__init__(resource_id=f"agent_{name}_{id(self)}")
        
        self.name = name
        self.config = config
        
        # 使用统一的日志系统
        if logger:
            self.logger = logger
        else:
            log_level = getattr(config, 'log_level', None)
            self.logger = get_logger(f"agent.{name}", log_level)
        
        self.created_at = datetime.now()
        self.session_id = None
        self._built = False
        self._resource_manager = get_resource_manager()
        
        # 注册到资源管理器
        asyncio.create_task(self._register_to_manager())
    
    async def _register_to_manager(self) -> None:
        """注册到资源管理器"""
        try:
            await self._resource_manager.register_resource(self, auto_cleanup=True)
            self.logger.debug(f"Agent {self.name} 已注册到资源管理器")
        except Exception as e:
            self.logger.error(f"注册到资源管理器失败: {e}")
    
    async def initialize(self) -> None:
        """初始化资源 - 实现ManagedResource接口"""
        if not self._initialized:
            await self.build()
            self._initialized = True
            self.logger.info(f"Agent {self.name} 初始化完成")
    
    async def cleanup(self) -> None:
        """清理资源 - 实现ManagedResource接口"""
        if not self._disposed:
            try:
                await self._cleanup_agent_resources()
                self._disposed = True
                self.logger.info(f"Agent {self.name} 资源清理完成")
            except Exception as e:
                self.logger.error(f"清理Agent {self.name} 资源时出错: {e}")
    
    async def _cleanup_agent_resources(self) -> None:
        """清理Agent特定资源 - 子类可重写"""
        pass
    
    async def health_check(self) -> bool:
        """健康检查 - 实现ManagedResource接口"""
        try:
            # 基本健康检查
            if self._disposed:
                return False
            
            # 检查配置是否有效
            if not self.config:
                return False
            
            # 子类可以重写此方法添加更多检查
            return await self._agent_health_check()
            
        except Exception as e:
            self.logger.error(f"Agent {self.name} 健康检查失败: {e}")
            return False
    
    async def _agent_health_check(self) -> bool:
        """Agent特定健康检查 - 子类可重写"""
        return True
    
    @abstractmethod
    async def run(
        self,
        input_data: Union[str, Dict[str, Any]],
        trace_id: Optional[str] = None,
        **kwargs
    ) -> TraceRecorder:
        """Execute the agent with given input.
        
        Args:
            input_data: Input data for the agent
            trace_id: Optional trace ID for tracking
            **kwargs: Additional parameters
            
        Returns:
            TraceRecorder: Execution trace and results
        """
        pass
    
    @abstractmethod
    async def build(self) -> None:
        """Build and initialize the agent."""
        pass
    
    async def get_health_status(self) -> Dict[str, Any]:
        """获取详细健康状态信息"""
        is_healthy = await self.health_check()
        
        return {
            "name": self.name,
            "status": "healthy" if is_healthy else "unhealthy",
            "created_at": self.created_at.isoformat(),
            "built": self._built,
            "initialized": self._initialized,
            "disposed": self._disposed,
            "resource_id": self.resource_id,
            "config": self.config.to_dict() if hasattr(self.config, 'to_dict') else str(self.config)
        }
    
    def get_capabilities(self) -> List[str]:
        """Get list of agent capabilities.
        
        Returns:
            List of capability strings
        """
        return getattr(self.config, 'enabled_tools', [])
    
    async def validate_input(self, input_data: Any) -> bool:
        """Validate input data format.
        
        Args:
            input_data: Input data to validate
            
        Returns:
            True if valid, False otherwise
        """
        # Basic validation - can be overridden by subclasses
        return input_data is not None
    
    async def process(self, input_data: Union[str, Dict[str, Any]], **kwargs) -> str:
        """Process input and return response string.
        
        This is a convenience method that wraps the run() method and extracts
        the response string from the TraceRecorder result.
        
        Args:
            input_data: Input data to process
            **kwargs: Additional parameters
            
        Returns:
            Response string
            
        Raises:
            Exception: If processing fails
        """
        try:
            # Validate input
            if not await self.validate_input(input_data):
                raise ValueError("Invalid input data")
            
            # Execute the agent
            trace_result = await self.run(input_data, **kwargs)
            
            # Extract response from trace result
            if trace_result.success and trace_result.output_data:
                # Handle different output formats
                output = trace_result.output_data
                if isinstance(output, dict):
                    # Look for common response keys
                    if "response" in output:
                        return str(output["response"])
                    elif "result" in output:
                        return str(output["result"])
                    elif "output" in output:
                        return str(output["output"])
                    else:
                        # Return the whole dict as string if no standard key found
                        return str(output)
                else:
                    return str(output)
            elif trace_result.errors:
                # Return error information
                return f"处理出错: {'; '.join(trace_result.errors)}"
            else:
                return "处理完成，但没有返回结果"
                
        except Exception as e:
            self.logger.error(f"Agent处理失败: {str(e)}")
            raise
    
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