"""
模型客户端单元测试
"""

import pytest
import asyncio
from unittest.mock import Mock, AsyncMock, patch
from typing import Dict, Any

from multiagent.models import (
    BaseModelClient, 
    ModelResponse, 
    ModelFactory,
    ModelException,
    ConfigurationError,
    AuthenticationError,
    RateLimitError,
    NetworkError,
    map_http_error
)
from multiagent.config.model_config import ModelConfig, ModelProvider


class MockModelClient(BaseModelClient):
    """测试用的模拟模型客户端"""
    
    def _validate_config(self) -> None:
        if not self.config.api_key:
            raise ValueError("API key is required")
    
    async def chat(self, messages, **kwargs) -> ModelResponse:
        return ModelResponse(
            content="Mock response",
            usage={"prompt_tokens": 10, "completion_tokens": 20, "total_tokens": 30},
            model=self.config.model_name,
            finish_reason="stop"
        )
    
    def chat_sync(self, messages, **kwargs) -> ModelResponse:
        return ModelResponse(
            content="Mock sync response",
            usage={"prompt_tokens": 10, "completion_tokens": 20, "total_tokens": 30},
            model=self.config.model_name,
            finish_reason="stop"
        )
    
    async def chat_stream(self, messages, **kwargs):
        chunks = ["Mock ", "stream ", "response"]
        for chunk in chunks:
            yield ModelResponse(
                content=chunk,
                usage={"prompt_tokens": 10, "completion_tokens": 5, "total_tokens": 15},
                model=self.config.model_name,
                finish_reason=None
            )


@pytest.fixture
def mock_config():
    """模拟配置"""
    return ModelConfig(
        provider=ModelProvider.OPENAI,
        model_name="gpt-3.5-turbo",
        api_key="test-key",
        base_url="https://api.openai.com/v1",
        temperature=0.7,
        max_tokens=1000
    )


@pytest.fixture
def mock_client(mock_config):
    """模拟客户端"""
    return MockModelClient(mock_config)


class TestModelResponse:
    """测试 ModelResponse 数据类"""
    
    def test_model_response_creation(self):
        """测试 ModelResponse 创建"""
        response = ModelResponse(
            content="Test content",
            usage={"total_tokens": 100},
            model="test-model"
        )
        
        assert response.content == "Test content"
        assert response.usage == {"total_tokens": 100}
        assert response.model == "test-model"
        assert response.finish_reason is None
        assert response.metadata == {}
    
    def test_model_response_with_all_fields(self):
        """测试包含所有字段的 ModelResponse"""
        metadata = {"request_id": "123", "timestamp": "2024-01-01"}
        response = ModelResponse(
            content="Full test",
            usage={"prompt_tokens": 50, "completion_tokens": 50, "total_tokens": 100},
            model="test-model",
            finish_reason="stop",
            metadata=metadata
        )
        
        assert response.content == "Full test"
        assert response.usage["total_tokens"] == 100
        assert response.finish_reason == "stop"
        assert response.metadata == metadata


class TestBaseModelClient:
    """测试 BaseModelClient 抽象基类"""
    
    def test_client_initialization(self, mock_config):
        """测试客户端初始化"""
        client = MockModelClient(mock_config)
        assert client.config == mock_config
        assert client.config.model_name == "gpt-3.5-turbo"
    
    def test_client_validation_success(self, mock_config):
        """测试配置验证成功"""
        client = MockModelClient(mock_config)
        # 不应该抛出异常
        client._validate_config()
    
    def test_client_validation_failure(self):
        """测试配置验证失败"""
        config = ModelConfig(
            provider=ModelProvider.OPENAI,
            model_name="gpt-3.5-turbo",
            api_key="",  # 空的 API key
            base_url="https://api.openai.com/v1"
        )
        
        client = MockModelClient(config)
        with pytest.raises(ValueError, match="API key is required"):
            client._validate_config()
    
    @pytest.mark.asyncio
    async def test_async_chat(self, mock_client):
        """测试异步聊天"""
        messages = [{"role": "user", "content": "Hello"}]
        response = await mock_client.chat(messages)
        
        assert isinstance(response, ModelResponse)
        assert response.content == "Mock response"
        assert response.usage["total_tokens"] == 30
    
    def test_sync_chat(self, mock_client):
        """测试同步聊天"""
        messages = [{"role": "user", "content": "Hello"}]
        response = mock_client.chat_sync(messages)
        
        assert isinstance(response, ModelResponse)
        assert response.content == "Mock sync response"
    
    @pytest.mark.asyncio
    async def test_stream_chat(self, mock_client):
        """测试流式聊天"""
        messages = [{"role": "user", "content": "Hello"}]
        chunks = []
        
        async for chunk in mock_client.chat_stream(messages):
            chunks.append(chunk)
        
        assert len(chunks) == 3
        assert all(isinstance(chunk, ModelResponse) for chunk in chunks)
        assert "".join(chunk.content for chunk in chunks) == "Mock stream response"


class TestModelFactory:
    """测试 ModelFactory 工厂类"""
    
    def setup_method(self):
        """每个测试方法前的设置"""
        # 清空注册表以避免测试间干扰
        ModelFactory.clear_registry()
    
    def teardown_method(self):
        """每个测试方法后的清理"""
        # 恢复默认注册
        from multiagent.models.factory import _auto_register_clients
        _auto_register_clients()
    
    def test_register_client(self):
        """测试注册客户端"""
        ModelFactory.register_client("mock", MockModelClient)
        
        assert ModelFactory.is_provider_supported("mock")
        assert "mock" in ModelFactory.get_supported_providers()
        assert ModelFactory.get_client_class("mock") == MockModelClient
    
    def test_register_invalid_client(self):
        """测试注册无效客户端"""
        class InvalidClient:
            pass
        
        with pytest.raises(ConfigurationError, match="必须继承自 BaseModelClient"):
            ModelFactory.register_client("invalid", InvalidClient)
    
    def test_unregister_client(self):
        """测试注销客户端"""
        ModelFactory.register_client("mock", MockModelClient)
        assert ModelFactory.is_provider_supported("mock")
        
        result = ModelFactory.unregister_client("mock")
        assert result is True
        assert not ModelFactory.is_provider_supported("mock")
        
        # 再次注销应该返回 False
        result = ModelFactory.unregister_client("mock")
        assert result is False
    
    def test_create_client_success(self, mock_config):
        """测试成功创建客户端"""
        ModelFactory.register_client("openai", MockModelClient)
        
        client = ModelFactory.create_client(mock_config)
        assert isinstance(client, MockModelClient)
        assert client.config == mock_config
    
    def test_create_client_unsupported_provider(self, mock_config):
        """测试创建不支持的提供商客户端"""
        # 使用不存在的提供商
        mock_config.provider = "unsupported"
        
        with pytest.raises(ConfigurationError, match="不支持的模型提供商"):
            ModelFactory.create_client(mock_config)
    
    def test_create_client_invalid_config(self):
        """测试使用无效配置创建客户端"""
        with pytest.raises(ConfigurationError, match="配置必须是 ModelConfig 实例"):
            ModelFactory.create_client("invalid_config")
    
    def test_create_client_validation_failure(self):
        """测试配置验证失败"""
        ModelFactory.register_client("mock", MockModelClient)
        
        config = ModelConfig(
            provider="mock",
            model_name="test",
            api_key="",  # 无效的 API key
            base_url="http://test.com"
        )
        
        with pytest.raises(ConfigurationError, match="配置验证失败"):
            ModelFactory.create_client(config)
    
    @pytest.mark.asyncio
    async def test_managed_client(self, mock_config):
        """测试托管客户端"""
        ModelFactory.register_client("openai", MockModelClient)
        
        async with ModelFactory.managed_client(mock_config) as client:
            assert isinstance(client, MockModelClient)
            messages = [{"role": "user", "content": "Hello"}]
            response = await client.chat(messages)
            assert response.content == "Mock response"
    
    def test_get_registry_info(self):
        """测试获取注册表信息"""
        ModelFactory.register_client("mock1", MockModelClient)
        ModelFactory.register_client("mock2", MockModelClient)
        
        info = ModelFactory.get_registry_info()
        assert info == {
            "mock1": "MockModelClient",
            "mock2": "MockModelClient"
        }


class TestModelExceptions:
    """测试模型异常类"""
    
    def test_model_exception_basic(self):
        """测试基础模型异常"""
        exc = ModelException("Test error")
        assert str(exc) == "Test error"
        assert exc.message == "Test error"
        assert exc.error_code is None
        assert exc.details == {}
    
    def test_model_exception_with_code(self):
        """测试带错误码的模型异常"""
        exc = ModelException("Test error", error_code="TEST_ERROR")
        assert str(exc) == "[TEST_ERROR] Test error"
        assert exc.error_code == "TEST_ERROR"
    
    def test_model_exception_with_details(self):
        """测试带详情的模型异常"""
        details = {"key": "value", "number": 123}
        exc = ModelException("Test error", details=details)
        assert exc.details == details
    
    def test_rate_limit_error(self):
        """测试速率限制异常"""
        exc = RateLimitError("Rate limited", retry_after=60)
        assert exc.retry_after == 60
        assert "Rate limited" in str(exc)
    
    def test_network_error(self):
        """测试网络错误异常"""
        exc = NetworkError("Network error", status_code=500)
        assert exc.status_code == 500
    
    def test_map_http_error_400(self):
        """测试映射 400 错误"""
        exc = map_http_error(400, "Bad request")
        assert isinstance(exc, InvalidRequestError)
        assert exc.error_code == "BAD_REQUEST"
    
    def test_map_http_error_401(self):
        """测试映射 401 错误"""
        exc = map_http_error(401, "Unauthorized")
        assert isinstance(exc, AuthenticationError)
        assert exc.error_code == "UNAUTHORIZED"
    
    def test_map_http_error_429(self):
        """测试映射 429 错误"""
        details = {"retry_after": 30}
        exc = map_http_error(429, "Rate limited", details)
        assert isinstance(exc, RateLimitError)
        assert exc.error_code == "RATE_LIMIT"
        assert exc.retry_after == 30
    
    def test_map_http_error_500(self):
        """测试映射 500 错误"""
        exc = map_http_error(500, "Server error")
        assert isinstance(exc, ServerError)
        assert exc.error_code == "INTERNAL_ERROR"
        assert exc.status_code == 500
    
    def test_map_http_error_unknown(self):
        """测试映射未知错误"""
        exc = map_http_error(418, "I'm a teapot")
        assert isinstance(exc, NetworkError)
        assert exc.error_code == "HTTP_ERROR"
        assert exc.status_code == 418


@pytest.mark.integration
class TestModelIntegration:
    """模型集成测试"""
    
    def test_full_workflow(self, mock_config):
        """测试完整工作流程"""
        # 注册客户端
        ModelFactory.register_client("test", MockModelClient)
        
        # 创建客户端
        mock_config.provider = "test"
        client = ModelFactory.create_client(mock_config)
        
        # 测试同步调用
        messages = [{"role": "user", "content": "Hello"}]
        response = client.chat_sync(messages)
        
        assert isinstance(response, ModelResponse)
        assert response.content == "Mock sync response"
        assert response.model == mock_config.model_name
    
    @pytest.mark.asyncio
    async def test_async_workflow(self, mock_config):
        """测试异步工作流程"""
        ModelFactory.register_client("test", MockModelClient)
        
        mock_config.provider = "test"
        
        async with ModelFactory.managed_client(mock_config) as client:
            messages = [{"role": "user", "content": "Hello"}]
            
            # 测试异步调用
            response = await client.chat(messages)
            assert response.content == "Mock response"
            
            # 测试流式调用
            chunks = []
            async for chunk in client.chat_stream(messages):
                chunks.append(chunk.content)
            
            assert chunks == ["Mock ", "stream ", "response"]