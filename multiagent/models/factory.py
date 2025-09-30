"""
模型工厂类

负责根据配置创建相应的模型客户端实例。
"""

from typing import Dict, Type, Optional, List
import logging
from contextlib import asynccontextmanager

from .base_client import BaseModelClient
from .exceptions import ModelException, ConfigurationError
from ..config.model_config import ModelConfig
from ..utils.logger import get_logger

logger = get_logger(__name__)


class ModelFactory:
    """模型客户端工厂类
    
    根据模型配置创建相应的客户端实例。
    支持动态注册新的模型客户端类型。
    """
    
    # 注册的客户端类映射
    _client_registry: Dict[str, Type[BaseModelClient]] = {}
    
    @classmethod
    def register_client(cls, provider: str, client_class: Type[BaseModelClient]) -> None:
        """注册模型客户端类
        
        Args:
            provider: 提供商名称（如 'openai', 'baidu', 'deepseek'）
            client_class: 客户端类
            
        Raises:
            ConfigurationError: 客户端类无效时抛出
        """
        if not issubclass(client_class, BaseModelClient):
            raise ConfigurationError(
                f"客户端类 {client_class.__name__} 必须继承自 BaseModelClient"
            )
        
        provider_key = provider.lower()
        cls._client_registry[provider_key] = client_class
        logger.info(f"注册模型客户端: {provider} -> {client_class.__name__}")
    
    @classmethod
    def unregister_client(cls, provider: str) -> bool:
        """注销模型客户端类
        
        Args:
            provider: 提供商名称
            
        Returns:
            bool: 是否成功注销
        """
        provider_key = provider.lower()
        if provider_key in cls._client_registry:
            del cls._client_registry[provider_key]
            logger.info(f"注销模型客户端: {provider}")
            return True
        return False
    
    @classmethod
    def create_client(cls, config: ModelConfig) -> BaseModelClient:
        """创建模型客户端实例
        
        Args:
            config: 模型配置对象
            
        Returns:
            BaseModelClient: 模型客户端实例
            
        Raises:
            ConfigurationError: 配置无效或不支持的提供商时抛出
            ValidationError: 配置验证失败时抛出
            ModelException: 创建客户端失败时抛出
        """
        if not isinstance(config, ModelConfig):
            raise ConfigurationError("配置必须是 ModelConfig 实例")
        
        # 获取提供商名称
        provider = config.provider.value.lower() if hasattr(config.provider, 'value') else str(config.provider).lower()
        
        if provider not in cls._client_registry:
            available_providers = list(cls._client_registry.keys())
            raise ConfigurationError(
                f"不支持的模型提供商: {provider}. "
                f"支持的提供商: {available_providers}"
            )
        
        client_class = cls._client_registry[provider]
        logger.info(f"创建模型客户端: {provider} ({client_class.__name__})")
        
        try:
            client = client_class(config)
            logger.debug(f"成功创建模型客户端: {provider}")
            return client
        except Exception as e:
            error_msg = f"创建模型客户端失败: {provider}, 错误: {e}"
            logger.error(error_msg)
            if isinstance(e, ModelException):
                raise
            raise ModelException(error_msg) from e
    
    @classmethod
    @asynccontextmanager
    async def managed_client(cls, config: ModelConfig):
        """创建托管的模型客户端
        
        自动处理客户端的生命周期管理，确保资源正确清理。
        
        Args:
            config: 模型配置对象
            
        Yields:
            BaseModelClient: 模型客户端实例
            
        Example:
            async with ModelFactory.managed_client(config) as client:
                response = await client.chat(messages)
        """
        client = None
        try:
            client = cls.create_client(config)
            logger.debug(f"创建托管客户端: {client.provider_name}")
            yield client
        except Exception as e:
            logger.error(f"托管客户端创建失败: {e}")
            raise
        finally:
            if client:
                try:
                    await client.close()
                    logger.debug(f"托管客户端已关闭: {client.provider_name}")
                except Exception as e:
                    logger.warning(f"关闭托管客户端时出错: {e}")
    
    @classmethod
    def get_supported_providers(cls) -> List[str]:
        """获取支持的提供商列表
        
        Returns:
            List[str]: 支持的提供商名称列表
        """
        return list(cls._client_registry.keys())
    
    @classmethod
    def get_registry_info(cls) -> Dict[str, str]:
        """获取注册表信息
        
        Returns:
            Dict[str, str]: 提供商到客户端类名的映射
        """
        return {
            provider: client_class.__name__
            for provider, client_class in cls._client_registry.items()
        }
    
    @classmethod
    def get_client_class(cls, provider: str) -> Optional[Type[BaseModelClient]]:
        """获取指定提供商的客户端类
        
        Args:
            provider: 提供商名称
            
        Returns:
            Optional[Type[BaseModelClient]]: 客户端类，如果不存在则返回None
        """
        return cls._client_registry.get(provider.lower())
    
    @classmethod
    def is_provider_supported(cls, provider: str) -> bool:
        """检查是否支持指定的提供商
        
        Args:
            provider: 提供商名称
            
        Returns:
            bool: 是否支持
        """
        return provider.lower() in cls._client_registry
    
    @classmethod
    def clear_registry(cls) -> None:
        """清空注册表（主要用于测试）"""
        cls._client_registry.clear()
        logger.info("已清空模型客户端注册表")


# 自动注册内置客户端
def _auto_register_clients():
    """自动注册内置的模型客户端"""
    try:
        from .openai_client import OpenAIClient
        ModelFactory.register_client("openai", OpenAIClient)
    except ImportError as e:
        logger.warning(f"无法导入 OpenAI 客户端: {e}")
    
    try:
        from .qianfan_client import QianfanClient
        ModelFactory.register_client("baidu", QianfanClient)
        ModelFactory.register_client("qianfan", QianfanClient)
    except ImportError as e:
        logger.warning(f"无法导入千帆客户端: {e}")
    
    try:
        from .deepseek_client import DeepSeekClient
        ModelFactory.register_client("deepseek", DeepSeekClient)
    except ImportError as e:
        logger.warning(f"无法导入 DeepSeek 客户端: {e}")


# 执行自动注册
_auto_register_clients()