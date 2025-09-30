"""Base model client interface."""

from abc import ABC, abstractmethod
from typing import Dict, Any, List, Optional, AsyncGenerator, Union
import asyncio
import logging

from ..config.model_config import ModelConfig
from .exceptions import ValidationError, ConfigurationError
from .response import ModelResponse


class BaseModelClient(ABC):
    """模型客户端基类"""
    
    def __init__(self, config: ModelConfig):
        """初始化客户端
        
        Args:
            config: 模型配置对象
            
        Raises:
            ValidationError: 配置验证失败时抛出
        """
        if not isinstance(config, ModelConfig):
            raise ConfigurationError("配置必须是 ModelConfig 实例")
        
        # 验证配置（严格模式）
        warnings = config.validate(strict=True)
        if warnings:
            # 记录警告但不阻止创建
            logger = logging.getLogger(__name__)
            for warning in warnings:
                logger.warning(f"Configuration warning: {warning}")
        
        self.config = config
        self._closed = False
        self._session = None  # 用于存储HTTP会话或连接
        
        # 执行提供商特定的验证
        self._validate_provider_specific()

    @abstractmethod
    def _validate_provider_specific(self) -> None:
        """验证提供商特定的配置要求
        
        子类应该实现此方法来验证其特定的配置要求。
        如果配置无效，应该抛出 ValidationError。
        """
        pass
    
    @abstractmethod
    async def chat(
        self,
        messages: List[Dict[str, str]],
        **kwargs
    ) -> ModelResponse:
        """异步聊天接口
        
        Args:
            messages: 消息列表，格式为 [{"role": "user", "content": "..."}]
            **kwargs: 额外参数，会覆盖配置中的默认参数
            
        Returns:
            ModelResponse: 模型响应对象
            
        Raises:
            Exception: API调用失败时抛出
        """
        pass
    
    @abstractmethod
    async def stream_chat(
        self,
        messages: List[Dict[str, str]],
        **kwargs
    ) -> AsyncGenerator[str, None]:
        """异步流式聊天接口
        
        Args:
            messages: 消息列表
            **kwargs: 额外参数
            
        Yields:
            str: 流式响应的文本片段
            
        Raises:
            Exception: API调用失败时抛出
        """
        pass
    
    def chat_sync(
        self,
        messages: List[Dict[str, str]],
        **kwargs
    ) -> ModelResponse:
        """同步聊天接口
        
        Args:
            messages: 消息列表
            **kwargs: 额外参数
            
        Returns:
            ModelResponse: 模型响应对象
        """
        import asyncio
        
        # 获取或创建事件循环
        try:
            loop = asyncio.get_event_loop()
        except RuntimeError:
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
        
        return loop.run_until_complete(self.chat(messages, **kwargs))
    
    async def close(self) -> None:
        """关闭客户端并清理资源
        
        子类可以重写此方法来实现特定的清理逻辑。
        """
        if self._closed:
            return
        
        self._closed = True
        
        # 关闭HTTP会话（如果存在）
        if hasattr(self, '_session') and self._session:
            try:
                if hasattr(self._session, 'close'):
                    await self._session.close()
            except Exception as e:
                logger = logging.getLogger(__name__)
                logger.warning(f"关闭HTTP会话时出错: {e}")
        
        # 子类可以重写此方法来添加更多清理逻辑
        await self._cleanup_resources()
    
    async def _cleanup_resources(self) -> None:
        """清理资源的钩子方法
        
        子类可以重写此方法来实现特定的资源清理逻辑。
        """
        pass
    
    async def __aenter__(self):
        """异步上下文管理器入口"""
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """异步上下文管理器出口"""
        await self.close()
    
    @property
    def is_closed(self) -> bool:
        """检查客户端是否已关闭"""
        return self._closed
    
    @property
    def provider_name(self) -> str:
        """获取提供商名称"""
        return self.config.provider.value if hasattr(self.config.provider, 'value') else str(self.config.provider)
    
    @property
    def model_name(self) -> str:
        """获取模型名称"""
        return self.config.model_name
    
    def get_generation_params(self, **overrides) -> Dict[str, Any]:
        """获取生成参数
        
        Args:
            **overrides: 覆盖参数
            
        Returns:
            Dict[str, Any]: 合并后的生成参数
        """
        params = {}
        
        # 从配置中获取基础参数
        if hasattr(self.config, 'temperature') and self.config.temperature is not None:
            params['temperature'] = self.config.temperature
        if hasattr(self.config, 'max_tokens') and self.config.max_tokens is not None:
            params['max_tokens'] = self.config.max_tokens
        if hasattr(self.config, 'top_p') and self.config.top_p is not None:
            params['top_p'] = self.config.top_p
        if hasattr(self.config, 'frequency_penalty') and self.config.frequency_penalty is not None:
            params['frequency_penalty'] = self.config.frequency_penalty
        if hasattr(self.config, 'presence_penalty') and self.config.presence_penalty is not None:
            params['presence_penalty'] = self.config.presence_penalty
        
        # 应用覆盖参数
        params.update(overrides)
        
        return params
    
    def __repr__(self) -> str:
        """字符串表示"""
        status = "closed" if self._closed else "open"
        return f"{self.__class__.__name__}(provider={self.provider_name}, model={self.model_name}, status={status})"