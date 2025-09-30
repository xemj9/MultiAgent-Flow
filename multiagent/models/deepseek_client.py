"""
DeepSeek 模型客户端实现

支持 DeepSeek Chat、DeepSeek Coder 等模型的调用。
"""

import json
import logging
from typing import Dict, List, Optional, Any, AsyncGenerator
import aiohttp

from .base_client import BaseModelClient, ModelResponse
from ..config.model_config import ModelConfig, ModelProvider
from .exceptions import ValidationError
from ..utils.logger import get_logger

logger = get_logger(__name__)


class DeepSeekClient(BaseModelClient):
    """DeepSeek 模型客户端
    
    实现 DeepSeek API 的调用，支持 DeepSeek Chat 和 Coder 模型。
    """
    
    def __init__(self, config: ModelConfig):
        """初始化 DeepSeek 客户端
        
        Args:
            config: 模型配置对象
        """
        super().__init__(config)
        self.base_url = config.get_endpoint_url()
        self.headers = config.get_headers()
        self._session = None
        
    def _validate_provider_specific(self) -> None:
        """验证 DeepSeek 特定配置"""
        if self.config.provider != ModelProvider.DEEPSEEK:
            raise ValidationError(
                field="provider",
                value=self.config.provider,
                constraint=f"必须是 {ModelProvider.DEEPSEEK.value}"
            )
        
        if not self.config.api_key:
            raise ValidationError(
                field="api_key",
                value=None,
                constraint="DeepSeek 需要 api_key"
            )
        
        # 验证API密钥长度
        if len(self.config.api_key) < 20:
            raise ValidationError(
                field="api_key",
                value="***",
                constraint="API密钥长度过短，请检查是否正确"
            )
        
        # 验证模型名称
        valid_models = [
            "deepseek-chat", "deepseek-coder", "deepseek-v2-chat", "deepseek-v2-coder"
        ]
        
        if self.config.model_name not in valid_models:
            logger.warning(f"模型 {self.config.model_name} 可能不受支持，支持的模型: {valid_models}")
    
    async def _get_session(self) -> aiohttp.ClientSession:
        """获取或创建HTTP会话"""
        if self._session is None or self._session.closed:
            timeout = aiohttp.ClientTimeout(total=self.config.timeout)
            self._session = aiohttp.ClientSession(
                headers=self.headers,
                timeout=timeout
            )
        return self._session
    
    async def _cleanup_resources(self) -> None:
        """清理DeepSeek客户端特定资源"""
        if self._session and not self._session.closed:
            await self._session.close()
            self._session = None
    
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
        """
        if self._closed:
            raise RuntimeError("客户端已关闭")
        
        # 构建请求参数
        params = self.get_generation_params(**kwargs)
        
        payload = {
            "model": self.config.model_name,
            "messages": messages,
            **params
        }
        
        # 移除 None 值
        payload = {k: v for k, v in payload.items() if v is not None}
        
        session = await self._get_session()
        
        try:
            async with session.post(
                f"{self.base_url}/chat/completions",
                json=payload
            ) as response:
                response.raise_for_status()
                data = await response.json()
                return self._parse_response(data)
                
        except aiohttp.ClientError as e:
            logger.error(f"DeepSeek API 调用失败: {e}")
            raise
        except Exception as e:
            logger.error(f"处理 DeepSeek 响应时出错: {e}")
            raise
    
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
        """
        if self._closed:
            raise RuntimeError("客户端已关闭")
        
        # 构建请求参数
        params = self.get_generation_params(**kwargs)
        
        payload = {
            "model": self.config.model_name,
            "messages": messages,
            "stream": True,
            **params
        }
        
        # 移除 None 值
        payload = {k: v for k, v in payload.items() if v is not None}
        
        session = await self._get_session()
        
        try:
            async with session.post(
                f"{self.base_url}/chat/completions",
                json=payload
            ) as response:
                response.raise_for_status()
                
                async for line in response.content:
                    line = line.decode('utf-8').strip()
                    if line.startswith('data: '):
                        data_str = line[6:]  # 移除 'data: ' 前缀
                        if data_str == '[DONE]':
                            break
                        
                        try:
                            data = json.loads(data_str)
                            choices = data.get('choices', [])
                            if choices:
                                delta = choices[0].get('delta', {})
                                content = delta.get('content', '')
                                if content:
                                    yield content
                        except json.JSONDecodeError:
                            continue
                            
        except aiohttp.ClientError as e:
            logger.error(f"DeepSeek 流式 API 调用失败: {e}")
            raise
        except Exception as e:
            logger.error(f"处理 DeepSeek 流式响应时出错: {e}")
            raise
    
    def _parse_response(self, response: Dict[str, Any]) -> ModelResponse:
        """解析 DeepSeek API 响应
        
        Args:
            response: API 响应数据
            
        Returns:
            ModelResponse: 解析后的响应对象
        """
        choice = response.get('choices', [{}])[0]
        message = choice.get('message', {})
        content = message.get('content', '')
        
        usage = response.get('usage', {})
        
        return ModelResponse(
            content=content,
            model=response.get('model', self.config.model_name),
            provider=self.provider_name,
            prompt_tokens=usage.get('prompt_tokens', 0),
            completion_tokens=usage.get('completion_tokens', 0),
            total_tokens=usage.get('total_tokens', 0),
            request_id=response.get('id'),
            finish_reason=choice.get('finish_reason'),
            extra_info={
                'object': response.get('object'),
                'created': response.get('created'),
                'system_fingerprint': response.get('system_fingerprint')
            }
        )