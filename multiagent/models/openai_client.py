"""
OpenAI 模型客户端实现

支持 GPT-3.5、GPT-4 等 OpenAI 模型的调用。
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


class OpenAIClient(BaseModelClient):
    """OpenAI 模型客户端
    
    实现 OpenAI API 的调用，支持 GPT 系列模型。
    """
    
    def __init__(self, config: ModelConfig):
        """初始化 OpenAI 客户端
        
        Args:
            config: 模型配置对象
        """
        super().__init__(config)
        self.base_url = config.get_endpoint_url()
        self.headers = config.get_headers()
        self._session = None
        
    def _validate_provider_specific(self) -> None:
        """验证 OpenAI 特定配置"""
        if self.config.provider != ModelProvider.OPENAI:
            raise ValidationError(
                field="provider",
                value=self.config.provider,
                constraint=f"必须是 {ModelProvider.OPENAI.value}"
            )
        
        if not self.config.api_key:
            raise ValidationError(
                field="api_key",
                value=None,
                constraint="OpenAI 需要 api_key"
            )
        
        # 验证API密钥长度（OpenAI密钥通常以sk-开头，长度约51字符）
        if len(self.config.api_key) < 20:
            raise ValidationError(
                field="api_key",
                value="***",
                constraint="API密钥长度过短，请检查是否正确"
            )
        
        # 验证模型名称
        valid_models = [
            "gpt-3.5-turbo", "gpt-3.5-turbo-16k", "gpt-3.5-turbo-1106", "gpt-3.5-turbo-0125",
            "gpt-4", "gpt-4-32k", "gpt-4-turbo", "gpt-4-turbo-preview", "gpt-4-0125-preview",
            "gpt-4o", "gpt-4o-mini", "gpt-4o-2024-05-13", "gpt-4o-2024-08-06"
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
        """清理OpenAI客户端特定资源"""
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
            messages: 消息列表
            **kwargs: 额外参数
            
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
            logger.error(f"OpenAI API 调用失败: {e}")
            raise
        except Exception as e:
            logger.error(f"处理 OpenAI 响应时出错: {e}")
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
            logger.error(f"OpenAI 流式 API 调用失败: {e}")
            raise
        except Exception as e:
            logger.error(f"处理 OpenAI 流式响应时出错: {e}")
            raise
    
    def _parse_response(self, response: Dict[str, Any]) -> ModelResponse:
        """解析 OpenAI API 响应
        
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