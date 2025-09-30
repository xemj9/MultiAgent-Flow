"""
百度千帆模型客户端实现

支持文心一言等百度千帆平台模型的调用。
"""

import json
import logging
from typing import Dict, List, Optional, Any, AsyncGenerator
import aiohttp
import time
import hashlib
import urllib.parse

from .base_client import BaseModelClient, ModelResponse
from ..config.model_config import ModelConfig, ModelProvider
from .exceptions import ValidationError
from ..utils.logger import get_logger

logger = get_logger(__name__)


class QianfanClient(BaseModelClient):
    """百度千帆模型客户端
    
    实现百度千帆平台 API 的调用，支持文心一言等模型。
    """
    
    def __init__(self, config: ModelConfig):
        """初始化千帆客户端
        
        Args:
            config: 模型配置对象
        """
        super().__init__(config)
        self.base_url = config.get_endpoint_url()
        self.api_key = config.api_key
        self.secret_key = config.provider_config.get('secret_key') if config.provider_config else None
        self._access_token = None
        self._token_expires_at = 0
        self._session = None
        
    def _validate_provider_specific(self) -> None:
        """验证千帆特定配置"""
        if self.config.provider not in [ModelProvider.BAIDU_QIANFAN, ModelProvider.WENXIN]:
            raise ValidationError(
                field="provider",
                value=self.config.provider,
                constraint=f"必须是 {ModelProvider.BAIDU_QIANFAN.value} 或 {ModelProvider.WENXIN.value}"
            )
        
        if not self.api_key:
            raise ValidationError(
                field="api_key",
                value=None,
                constraint="百度千帆需要 api_key"
            )
        
        if not self.secret_key:
            raise ValidationError(
                field="secret_key",
                value=None,
                constraint="百度千帆需要 secret_key"
            )
        
        # 验证模型名称
        valid_models = [
            "ERNIE-Bot", "ERNIE-Bot-turbo", "ERNIE-Bot-4",
            "BLOOMZ-7B", "Llama-2-7b-chat", "Llama-2-13b-chat",
            "ChatGLM2-6B-32K", "AquilaChat-7B"
        ]
        
        if self.config.model_name not in valid_models:
            logger.warning(f"模型 {self.config.model_name} 可能不受支持，支持的模型: {valid_models}")
    
    async def _get_session(self) -> aiohttp.ClientSession:
        """获取或创建HTTP会话"""
        if self._session is None or self._session.closed:
            timeout = aiohttp.ClientTimeout(total=self.config.timeout)
            self._session = aiohttp.ClientSession(timeout=timeout)
        return self._session
    
    async def _cleanup_resources(self) -> None:
        """清理千帆客户端特定资源"""
        if self._session and not self._session.closed:
            await self._session.close()
            self._session = None
    
    async def _get_access_token(self) -> str:
        """获取访问令牌
        
        Returns:
            str: 访问令牌
        """
        current_time = time.time()
        
        # 如果令牌未过期，直接返回
        if self._access_token and current_time < self._token_expires_at:
            return self._access_token
        
        # 获取新的访问令牌
        url = "https://aip.baidubce.com/oauth/2.0/token"
        params = {
            "grant_type": "client_credentials",
            "client_id": self.api_key,
            "client_secret": self.secret_key
        }
        
        session = await self._get_session()
        
        try:
            async with session.post(url, params=params) as response:
                if response.status != 200:
                    error_text = await response.text()
                    raise Exception(f"获取访问令牌失败 {response.status}: {error_text}")
                
                result = await response.json()
                
                if 'error' in result:
                    raise Exception(f"获取访问令牌失败: {result.get('error_description', result.get('error'))}")
                
                self._access_token = result['access_token']
                expires_in = result.get('expires_in', 3600)  # 默认1小时
                self._token_expires_at = current_time + expires_in - 300  # 提前5分钟刷新
                
                logger.debug("成功获取千帆访问令牌")
                return self._access_token
                
        except Exception as e:
            logger.error(f"获取千帆访问令牌失败: {e}")
            raise
    
    def _get_model_endpoint(self) -> str:
        """获取模型端点路径
        
        Returns:
            str: 模型端点路径
        """
        model_endpoints = {
            "ERNIE-Bot": "completions",
            "ERNIE-Bot-turbo": "eb-instant",
            "ERNIE-Bot-4": "completions_pro",
            "BLOOMZ-7B": "bloomz_7b1",
            "Llama-2-7b-chat": "llama_2_7b",
            "Llama-2-13b-chat": "llama_2_13b",
            "ChatGLM2-6B-32K": "chatglm2_6b_32k",
            "AquilaChat-7B": "aquilachat_7b"
        }
        
        return model_endpoints.get(self.config.model_name, "completions")
    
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
        
        access_token = await self._get_access_token()
        endpoint = self._get_model_endpoint()
        
        # 构建请求参数
        params = self.get_generation_params(**kwargs)
        
        # 转换消息格式 - 千帆需要特殊格式
        qianfan_messages = self._convert_messages(messages)
        
        payload = {
            "messages": qianfan_messages,
            **params
        }
        
        # 移除不支持的参数
        payload.pop('frequency_penalty', None)
        payload.pop('presence_penalty', None)
        
        # 移除 None 值
        payload = {k: v for k, v in payload.items() if v is not None}
        
        url = f"{self.base_url}/chat/{endpoint}"
        params = {"access_token": access_token}
        
        session = await self._get_session()
        
        try:
            async with session.post(
                url,
                params=params,
                json=payload,
                headers={"Content-Type": "application/json"}
            ) as response:
                
                if response.status != 200:
                    error_text = await response.text()
                    logger.error(f"千帆 API 错误 {response.status}: {error_text}")
                    raise Exception(f"千帆 API 错误 {response.status}: {error_text}")
                
                result = await response.json()
                logger.debug(f"千帆 API 响应: {json.dumps(result, ensure_ascii=False, indent=2)}")
                
                if 'error_code' in result:
                    error_msg = result.get('error_msg', '未知错误')
                    raise Exception(f"千帆 API 业务错误: {error_msg}")
                
                return self._parse_response(result)
                
        except aiohttp.ClientError as e:
            logger.error(f"千帆 API 网络错误: {e}")
            raise
        except Exception as e:
            logger.error(f"千帆 API 调用失败: {e}")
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
        
        access_token = await self._get_access_token()
        endpoint = self._get_model_endpoint()
        
        # 构建请求参数
        params = self.get_generation_params(**kwargs)
        
        # 转换消息格式
        qianfan_messages = self._convert_messages(messages)
        
        payload = {
            "messages": qianfan_messages,
            "stream": True,
            **params
        }
        
        # 移除不支持的参数
        payload.pop('frequency_penalty', None)
        payload.pop('presence_penalty', None)
        
        # 移除 None 值
        payload = {k: v for k, v in payload.items() if v is not None}
        
        url = f"{self.base_url}/chat/{endpoint}"
        params = {"access_token": access_token}
        
        session = await self._get_session()
        
        try:
            async with session.post(
                url,
                params=params,
                json=payload,
                headers={"Content-Type": "application/json"}
            ) as response:
                
                if response.status != 200:
                    error_text = await response.text()
                    logger.error(f"千帆流式 API 错误 {response.status}: {error_text}")
                    raise Exception(f"千帆流式 API 错误 {response.status}: {error_text}")
                
                async for line in response.content:
                    line = line.decode('utf-8').strip()
                    
                    if line.startswith('data: '):
                        data = line[6:]  # 移除 'data: ' 前缀
                        
                        if data == '[DONE]':
                            break
                        
                        try:
                            chunk = json.loads(data)
                            
                            if 'error_code' in chunk:
                                error_msg = chunk.get('error_msg', '未知错误')
                                raise Exception(f"千帆流式 API 业务错误: {error_msg}")
                            
                            content = chunk.get('result', '')
                            if content:
                                yield content
                                
                        except json.JSONDecodeError:
                            continue
                            
        except aiohttp.ClientError as e:
            logger.error(f"千帆流式 API 网络错误: {e}")
            raise
        except Exception as e:
            logger.error(f"千帆流式 API 调用失败: {e}")
            raise
    
    def _convert_messages(self, messages: List[Dict[str, str]]) -> List[Dict[str, str]]:
        """转换消息格式为千帆格式
        
        Args:
            messages: 标准消息格式
            
        Returns:
            List[Dict[str, str]]: 千帆消息格式
        """
        converted = []
        
        for msg in messages:
            role = msg.get('role', 'user')
            content = msg.get('content', '')
            
            # 千帆支持的角色: user, assistant
            if role == 'system':
                # 将系统消息转换为用户消息
                converted.append({
                    'role': 'user',
                    'content': f"[系统提示] {content}"
                })
            elif role in ['user', 'assistant']:
                converted.append({
                    'role': role,
                    'content': content
                })
        
        return converted
    
    def _parse_response(self, response: Dict[str, Any]) -> ModelResponse:
        """解析千帆 API 响应
        
        Args:
            response: API 响应数据
            
        Returns:
            ModelResponse: 解析后的响应对象
        """
        content = response.get('result', '')
        usage = response.get('usage', {})
        
        return ModelResponse(
            content=content,
            model=self.config.model_name,
            provider=self.provider_name,
            prompt_tokens=usage.get('prompt_tokens', 0),
            completion_tokens=usage.get('completion_tokens', 0),
            total_tokens=usage.get('total_tokens', 0),
            request_id=response.get('id'),
            finish_reason=response.get('finish_reason'),
            extra_info={
                'object': response.get('object'),
                'created': response.get('created'),
                'need_clear_history': response.get('need_clear_history', False),
                'ban_round': response.get('ban_round', 0)
            }
        )