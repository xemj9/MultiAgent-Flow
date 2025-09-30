"""
模型客户端集成测试
"""

import pytest
import os
from unittest.mock import patch, AsyncMock

from multiagent.models import ModelFactory, ModelResponse
from multiagent.config.model_config import ModelConfig, ModelProvider


@pytest.mark.integration
@pytest.mark.skipif(not os.getenv("OPENAI_API_KEY"), reason="需要 OpenAI API Key")
class TestOpenAIIntegration:
    """OpenAI 集成测试"""
    
    @pytest.fixture
    def openai_config(self):
        """OpenAI 配置"""
        return ModelConfig(
            provider=ModelProvider.OPENAI,
            model_name="gpt-3.5-turbo",
            api_key=os.getenv("OPENAI_API_KEY"),
            base_url="https://api.openai.com/v1",
            temperature=0.7,
            max_tokens=100
        )
    
    @pytest.mark.asyncio
    async def test_openai_chat(self, openai_config):
        """测试 OpenAI 聊天功能"""
        try:
            from multiagent.models.openai_client import OpenAIClient
        except ImportError:
            pytest.skip("OpenAI 客户端不可用")
        
        client = ModelFactory.create_client(openai_config)
        messages = [{"role": "user", "content": "Hello, how are you?"}]
        
        response = await client.chat(messages)
        
        assert isinstance(response, ModelResponse)
        assert response.content
        assert response.model == "gpt-3.5-turbo"
        assert response.usage
        assert "total_tokens" in response.usage


@pytest.mark.integration
@pytest.mark.skipif(
    not (os.getenv("QIANFAN_ACCESS_KEY") and os.getenv("QIANFAN_SECRET_KEY")), 
    reason="需要千帆 API Keys"
)
class TestQianfanIntegration:
    """千帆集成测试"""
    
    @pytest.fixture
    def qianfan_config(self):
        """千帆配置"""
        return ModelConfig(
            provider=ModelProvider.BAIDU,
            model_name="ERNIE-Bot-turbo",
            api_key=os.getenv("QIANFAN_ACCESS_KEY"),
            api_secret=os.getenv("QIANFAN_SECRET_KEY"),
            temperature=0.7,
            max_tokens=100
        )
    
    @pytest.mark.asyncio
    async def test_qianfan_chat(self, qianfan_config):
        """测试千帆聊天功能"""
        try:
            from multiagent.models.qianfan_client import QianfanClient
        except ImportError:
            pytest.skip("千帆客户端不可用")
        
        client = ModelFactory.create_client(qianfan_config)
        messages = [{"role": "user", "content": "你好，请介绍一下自己"}]
        
        response = await client.chat(messages)
        
        assert isinstance(response, ModelResponse)
        assert response.content
        assert response.model == "ERNIE-Bot-turbo"
        assert response.usage


@pytest.mark.integration
class TestModelFactoryIntegration:
    """模型工厂集成测试"""
    
    def test_factory_auto_registration(self):
        """测试工厂自动注册"""
        supported_providers = ModelFactory.get_supported_providers()
        
        # 检查是否有自动注册的提供商
        assert len(supported_providers) > 0
        
        # 检查注册表信息
        registry_info = ModelFactory.get_registry_info()
        assert isinstance(registry_info, dict)
        
        for provider in supported_providers:
            assert provider in registry_info
            assert registry_info[provider].endswith("Client")
    
    def test_provider_support_check(self):
        """测试提供商支持检查"""
        # 测试支持的提供商
        supported_providers = ModelFactory.get_supported_providers()
        for provider in supported_providers:
            assert ModelFactory.is_provider_supported(provider)
            assert ModelFactory.get_client_class(provider) is not None
        
        # 测试不支持的提供商
        assert not ModelFactory.is_provider_supported("nonexistent")
        assert ModelFactory.get_client_class("nonexistent") is None
    
    @pytest.mark.asyncio
    async def test_managed_client_lifecycle(self):
        """测试托管客户端生命周期"""
        # 创建一个模拟配置
        config = ModelConfig(
            provider="mock",
            model_name="test-model",
            api_key="test-key",
            base_url="http://test.com"
        )
        
        # 注册模拟客户端
        class MockClient:
            def __init__(self, config):
                self.config = config
                self.closed = False
            
            async def close(self):
                self.closed = True
        
        # 临时注册
        original_registry = ModelFactory._client_registry.copy()
        try:
            ModelFactory._client_registry["mock"] = MockClient
            
            # 测试托管客户端
            async with ModelFactory.managed_client(config) as client:
                assert isinstance(client, MockClient)
                assert not client.closed
            
            # 客户端应该已经关闭
            assert client.closed
            
        finally:
            # 恢复原始注册表
            ModelFactory._client_registry = original_registry


@pytest.mark.performance
class TestModelPerformance:
    """模型性能测试"""
    
    @pytest.mark.asyncio
    async def test_concurrent_requests(self):
        """测试并发请求性能"""
        import asyncio
        import time
        
        # 创建模拟客户端
        class FastMockClient:
            def __init__(self, config):
                self.config = config
            
            async def chat(self, messages, **kwargs):
                await asyncio.sleep(0.01)  # 模拟网络延迟
                return ModelResponse(
                    content="Fast response",
                    usage={"total_tokens": 10},
                    model=self.config.model_name
                )
        
        config = ModelConfig(
            provider="fast_mock",
            model_name="fast-model",
            api_key="test-key",
            base_url="http://test.com"
        )
        
        # 临时注册
        original_registry = ModelFactory._client_registry.copy()
        try:
            ModelFactory._client_registry["fast_mock"] = FastMockClient
            
            # 创建多个并发请求
            async def make_request():
                async with ModelFactory.managed_client(config) as client:
                    messages = [{"role": "user", "content": "Hello"}]
                    return await client.chat(messages)
            
            start_time = time.time()
            
            # 并发执行 10 个请求
            tasks = [make_request() for _ in range(10)]
            responses = await asyncio.gather(*tasks)
            
            end_time = time.time()
            
            # 验证结果
            assert len(responses) == 10
            assert all(isinstance(r, ModelResponse) for r in responses)
            
            # 并发执行应该比串行执行快
            elapsed_time = end_time - start_time
            assert elapsed_time < 0.5  # 应该远小于 10 * 0.01 = 0.1 秒
            
        finally:
            ModelFactory._client_registry = original_registry