"""
Web API 单元测试
测试 FastAPI 应用的各个端点和中间件
"""

import pytest
import asyncio
import time
from datetime import datetime
from unittest.mock import Mock, AsyncMock, patch, MagicMock
from fastapi.testclient import TestClient
from fastapi import HTTPException

from multiagent.web.app import create_app
from multiagent.web.models import ChatRequest, ChatResponse, HealthResponse, AgentInfo, AgentType
from multiagent.config.unified_config import get_config_manager


class MockAgent:
    """测试用的模拟智能体"""
    
    def __init__(self, name: str, agent_type: str = "chat"):
        self.name = name
        self.agent_type = agent_type
        self.description = f"Mock agent {name}"
        self.capabilities = ["chat", "analysis"]
        self.request_count = 0
    
    async def process(self, message: str, context: dict = None, config: dict = None):
        """模拟处理消息"""
        self.request_count += 1
        
        # 模拟处理时间
        await asyncio.sleep(0.01)
        
        return {
            "response": f"Mock response to: {message}",
            "metadata": {
                "agent": self.name,
                "processed_at": datetime.now().isoformat(),
                "processing_time": 0.01,
                "request_count": self.request_count
            }
        }


class ErrorAgent:
    """会抛出异常的测试智能体"""
    
    def __init__(self, name: str = "error_agent"):
        self.name = name
        self.agent_type = "error"
        self.description = "Error agent for testing"
        self.capabilities = []
    
    async def process(self, message: str, context: dict = None, config: dict = None):
        """总是抛出异常"""
        raise Exception("Simulated processing error")


@pytest.fixture
def mock_agents():
    """创建模拟智能体"""
    return {
        "chinese_agent": MockAgent("chinese_agent", "chinese"),
        "general_agent": MockAgent("general_agent", "general"),
        "business_agent": MockAgent("business_agent", "business")
    }


@pytest.fixture
def mock_config():
    """模拟配置"""
    config_data = {
        "cors": {
            "allow_origins": ["http://localhost:3000"],
            "allow_credentials": True,
            "allow_methods": ["GET", "POST"],
            "allow_headers": ["Content-Type", "Authorization"],
            "max_age": 600
        },
        "auth": {
            "jwt_secret": "test-secret-key",
            "jwt_expiration_hours": 24,
            "api_keys": ["test-api-key", "another-api-key"]
        }
    }
    
    with patch('multiagent.config.unified_config.get_config_manager') as mock_get_config:
        mock_manager = Mock()
        mock_manager.get_config.side_effect = lambda key, default=None: config_data.get(key, default)
        mock_manager.get_all_with_prefix.side_effect = lambda prefix: config_data.get(prefix, {})
        mock_manager.get_config_summary.return_value = {"test": "config"}
        mock_get_config.return_value = mock_manager
        yield mock_manager


@pytest.fixture
def test_app(mock_agents, mock_config):
    """创建测试应用"""
    with patch('multiagent.utils.improved_cache.get_improved_cache_manager') as mock_cache:
        # 模拟缓存管理器
        cache_manager = Mock()
        cache_manager._initialized = True
        cache_manager.get = AsyncMock(return_value=None)
        cache_manager.set = AsyncMock()
        cache_manager.initialize = AsyncMock()
        cache_manager.cleanup = AsyncMock()
        cache_manager.get_stats = AsyncMock(return_value=Mock(
            hits=10, misses=5, hit_rate=0.67, entry_count=15,
            memory_usage=1024, peak_memory_usage=2048,
            evictions=2, memory_evictions=1
        ))
        mock_cache.return_value = cache_manager
        
        app = create_app(
            agents=mock_agents,
            app_name="Test MultiAgent API",
            debug=True,
            environment="test"
        )
        return app


@pytest.fixture
def client(test_app):
    """创建测试客户端"""
    return TestClient(test_app)


@pytest.fixture
def auth_headers():
    """认证头部"""
    return {"Authorization": "Bearer test-token"}


@pytest.fixture
def valid_chat_request():
    """有效的聊天请求"""
    return {
        "message": "Hello, how are you?",
        "context": {"session_id": "test_session"},
        "config": {"temperature": 0.7}
    }


class TestWebAppCreation:
    """测试 Web 应用创建"""
    
    def test_app_creation_with_agents(self, mock_agents, mock_config):
        """测试带智能体的应用创建"""
        with patch('multiagent.utils.improved_cache.get_improved_cache_manager'):
            app = create_app(agents=mock_agents, debug=True)
            
            assert app.title == "Test MultiAgent API"
            assert app.version == "1.0.0"
            assert app.debug is True
    
    def test_app_creation_without_agents(self, mock_config):
        """测试不带智能体的应用创建"""
        with patch('multiagent.utils.improved_cache.get_improved_cache_manager'):
            app = create_app(agents=None, debug=True)
            
            assert app.title == "MultiAgent Flow API"
            # 应该能正常创建，但功能受限
    
    def test_app_creation_production_mode(self, mock_agents, mock_config):
        """测试生产模式应用创建"""
        with patch('multiagent.utils.improved_cache.get_improved_cache_manager'):
            app = create_app(
                agents=mock_agents,
                debug=False,
                environment="production"
            )
            
            assert app.debug is False
            assert app.docs_url is None  # 生产环境禁用文档
            assert app.redoc_url is None
    
    def test_app_creation_custom_name(self, mock_agents, mock_config):
        """测试自定义应用名称"""
        with patch('multiagent.utils.improved_cache.get_improved_cache_manager'):
            custom_name = "Custom API Name"
            app = create_app(
                agents=mock_agents,
                app_name=custom_name,
                debug=True
            )
            
            assert app.title == custom_name


class TestRootEndpoint:
    """测试根端点"""
    
    def test_root_endpoint(self, client):
        """测试根路径"""
        response = client.get("/")
        
        assert response.status_code == 200
        data = response.json()
        assert "message" in data
        assert "version" in data
        assert "status" in data
        assert data["status"] == "running"
        assert data["version"] == "1.0.0"
    
    def test_root_endpoint_content(self, client):
        """测试根端点内容"""
        response = client.get("/")
        data = response.json()
        
        assert "欢迎使用" in data["message"]
        assert "Test MultiAgent API" in data["message"]


class TestHealthEndpoint:
    """测试健康检查端点"""
    
    def test_health_check_success(self, client):
        """测试健康检查成功"""
        response = client.get("/api/v1/health")
        
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "healthy"
        assert "agents" in data
        assert "timestamp" in data
        assert "version" in data
        assert data["version"] == "1.0.0"
    
    def test_health_check_agent_status(self, client):
        """测试智能体状态检查"""
        response = client.get("/api/v1/health")
        
        assert response.status_code == 200
        data = response.json()
        
        agents = data["agents"]
        assert len(agents) == 3  # chinese_agent, general_agent, business_agent
        
        agent_names = [agent["name"] for agent in agents]
        assert "chinese_agent" in agent_names
        assert "general_agent" in agent_names
        assert "business_agent" in agent_names
        
        for agent in agents:
            assert agent["status"] == "active"
            assert "type" in agent
    
    def test_health_check_timestamp_format(self, client):
        """测试健康检查时间戳格式"""
        response = client.get("/api/v1/health")
        data = response.json()
        
        # 验证时间戳格式
        timestamp = data["timestamp"]
        assert isinstance(timestamp, str)
        # 简单验证ISO格式
        assert "T" in timestamp


class TestAgentListEndpoint:
    """测试智能体列表端点"""
    
    @patch('multiagent.web.auth.get_current_user')
    def test_list_agents_success(self, mock_auth, client):
        """测试获取智能体列表成功"""
        # 模拟认证用户
        mock_auth.return_value = {"user_id": "test_user", "role": "user"}
        
        response = client.get(
            "/api/v1/agents",
            headers={"Authorization": "Bearer test_token"}
        )
        
        assert response.status_code == 200
        data = response.json()
        
        assert len(data) == 3
        agent_names = [agent["name"] for agent in data]
        assert "chinese_agent" in agent_names
        assert "general_agent" in agent_names
        assert "business_agent" in agent_names
        
        for agent in data:
            assert "name" in agent
            assert "type" in agent
            assert "description" in agent
            assert "status" in agent
            assert "capabilities" in agent
            assert agent["status"] == "active"
    
    @patch('multiagent.web.auth.get_current_user')
    def test_list_agents_api_key_auth(self, mock_auth, client):
        """测试使用API Key认证获取智能体列表"""
        mock_auth.return_value = {"user_id": "api_user", "role": "api", "auth_type": "api_key"}
        
        response = client.get(
            "/api/v1/agents",
            headers={"Authorization": "Bearer test-api-key"}
        )
        
        assert response.status_code == 200
        data = response.json()
        assert len(data) == 3
    
    def test_list_agents_unauthorized(self, client):
        """测试未授权访问智能体列表"""
        response = client.get("/api/v1/agents")
        
        assert response.status_code == 403
    
    @patch('multiagent.web.auth.get_current_user')
    def test_list_agents_invalid_token(self, mock_auth, client):
        """测试无效token访问智能体列表"""
        mock_auth.side_effect = HTTPException(status_code=401, detail="Invalid token")
        
        response = client.get(
            "/api/v1/agents",
            headers={"Authorization": "Bearer invalid_token"}
        )
        
        assert response.status_code == 401


class TestChatEndpoint:
    """测试聊天端点"""
    
    @patch('multiagent.web.auth.get_current_user')
    def test_chat_success(self, mock_auth, client, valid_chat_request):
        """测试聊天成功"""
        mock_auth.return_value = {"user_id": "test_user", "role": "user"}
        
        response = client.post(
            "/api/v1/chat/chinese_agent",
            json=valid_chat_request,
            headers={"Authorization": "Bearer test_token"}
        )
        
        assert response.status_code == 200
        data = response.json()
        
        assert data["agent_name"] == "chinese_agent"
        assert "response" in data
        assert data["success"] is True
        assert "metadata" in data
        assert "Mock response to: Hello, how are you?" in data["response"]
    
    @patch('multiagent.web.auth.get_current_user')
    def test_chat_with_different_agents(self, mock_auth, client, valid_chat_request):
        """测试与不同智能体聊天"""
        mock_auth.return_value = {"user_id": "test_user", "role": "user"}
        
        agents = ["chinese_agent", "general_agent", "business_agent"]
        
        for agent_name in agents:
            response = client.post(
                f"/api/v1/chat/{agent_name}",
                json=valid_chat_request,
                headers={"Authorization": "Bearer test_token"}
            )
            
            assert response.status_code == 200
            data = response.json()
            assert data["agent_name"] == agent_name
            assert data["success"] is True
    
    @patch('multiagent.web.auth.get_current_user')
    def test_chat_nonexistent_agent(self, mock_auth, client, valid_chat_request):
        """测试与不存在的智能体聊天"""
        mock_auth.return_value = {"user_id": "test_user", "role": "user"}
        
        response = client.post(
            "/api/v1/chat/nonexistent_agent",
            json=valid_chat_request,
            headers={"Authorization": "Bearer test_token"}
        )
        
        assert response.status_code == 400
    
    @patch('multiagent.web.auth.get_current_user')
    def test_chat_empty_message(self, mock_auth, client):
        """测试空消息"""
        mock_auth.return_value = {"user_id": "test_user", "role": "user"}
        
        chat_request = {
            "message": ""
        }
        
        response = client.post(
            "/api/v1/chat/chinese_agent",
            json=chat_request,
            headers={"Authorization": "Bearer test_token"}
        )
        
        assert response.status_code == 400
    
    @patch('multiagent.web.auth.get_current_user')
    def test_chat_whitespace_only_message(self, mock_auth, client):
        """测试只有空白字符的消息"""
        mock_auth.return_value = {"user_id": "test_user", "role": "user"}
        
        chat_request = {
            "message": "   \n\t  "
        }
        
        response = client.post(
            "/api/v1/chat/chinese_agent",
            json=chat_request,
            headers={"Authorization": "Bearer test_token"}
        )
        
        assert response.status_code == 400
    
    @patch('multiagent.web.auth.get_current_user')
    def test_chat_message_too_long(self, mock_auth, client):
        """测试消息过长"""
        mock_auth.return_value = {"user_id": "test_user", "role": "user"}
        
        chat_request = {
            "message": "x" * 10001  # 超过限制
        }
        
        response = client.post(
            "/api/v1/chat/chinese_agent",
            json=chat_request,
            headers={"Authorization": "Bearer test_token"}
        )
        
        assert response.status_code == 400
    
    @patch('multiagent.web.auth.get_current_user')
    def test_chat_with_context(self, mock_auth, client):
        """测试带上下文的聊天"""
        mock_auth.return_value = {"user_id": "test_user", "role": "user"}
        
        chat_request = {
            "message": "Continue our conversation",
            "context": {
                "session_id": "session_123",
                "previous_topic": "weather",
                "user_preferences": {"language": "zh"}
            }
        }
        
        response = client.post(
            "/api/v1/chat/chinese_agent",
            json=chat_request,
            headers={"Authorization": "Bearer test_token"}
        )
        
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
    
    @patch('multiagent.web.auth.get_current_user')
    def test_chat_with_config(self, mock_auth, client):
        """测试带配置的聊天"""
        mock_auth.return_value = {"user_id": "test_user", "role": "user"}
        
        chat_request = {
            "message": "Tell me a story",
            "config": {
                "temperature": 0.8,
                "max_tokens": 500,
                "top_p": 0.9
            }
        }
        
        response = client.post(
            "/api/v1/chat/chinese_agent",
            json=chat_request,
            headers={"Authorization": "Bearer test_token"}
        )
        
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
    
    def test_chat_unauthorized(self, client, valid_chat_request):
        """测试未授权聊天"""
        response = client.post(
            "/api/v1/chat/chinese_agent",
            json=valid_chat_request
        )
        
        assert response.status_code == 403
    
    @patch('multiagent.web.auth.get_current_user')
    def test_chat_agent_processing_error(self, mock_auth, client, valid_chat_request):
        """测试智能体处理错误"""
        mock_auth.return_value = {"user_id": "test_user", "role": "user"}
        
        # 临时添加错误智能体
        error_agent = ErrorAgent()
        
        with patch.dict(client.app.state.__dict__.get('agents', {}), 
                       {"error_agent": error_agent}):
            
            response = client.post(
                "/api/v1/chat/error_agent",
                json=valid_chat_request,
                headers={"Authorization": "Bearer test_token"}
            )
            
            # 应该返回错误响应
            assert response.status_code >= 400


class TestDebugEndpoints:
    """测试调试端点（仅调试模式可用）"""
    
    def test_config_endpoint_debug_mode(self, client):
        """测试配置端点（调试模式）"""
        response = client.get("/config")
        
        assert response.status_code == 200
        data = response.json()
        assert "config_summary" in data
        assert "environment" in data
        assert data["environment"] == "test"
    
    def test_cache_stats_endpoint(self, client):
        """测试缓存统计端点"""
        response = client.get("/cache/stats")
        
        assert response.status_code == 200
        data = response.json()
        assert "cache_stats" in data
        
        # 检查缓存统计字段
        cache_stats = data["cache_stats"]
        if isinstance(cache_stats, dict):
            assert "hits" in cache_stats
            assert "misses" in cache_stats
            assert "hit_rate" in cache_stats
            assert "entry_count" in cache_stats
    
    def test_security_stats_endpoint(self, client):
        """测试安全统计端点"""
        response = client.get("/security/stats")
        
        assert response.status_code == 200
        data = response.json()
        assert "blocked_ips" in data
        assert "rate_limiter_stats" in data
    
    def test_debug_endpoints_production_mode(self, mock_agents, mock_config):
        """测试生产模式下调试端点不可用"""
        with patch('multiagent.utils.improved_cache.get_improved_cache_manager'):
            app = create_app(
                agents=mock_agents,
                debug=False,
                environment="production"
            )
            client = TestClient(app)
            
            # 调试端点应该不存在
            response = client.get("/config")
            assert response.status_code == 404


class TestMiddleware:
    """测试中间件"""
    
    def test_cors_headers(self, client):
        """测试 CORS 头部"""
        response = client.options("/api/v1/health")
        
        # 检查 CORS 相关头部
        assert response.status_code == 200
    
    def test_cors_preflight_request(self, client):
        """测试 CORS 预检请求"""
        response = client.options(
            "/api/v1/chat/chinese_agent",
            headers={
                "Origin": "http://localhost:3000",
                "Access-Control-Request-Method": "POST",
                "Access-Control-Request-Headers": "Content-Type,Authorization"
            }
        )
        
        assert response.status_code == 200
    
    @patch('multiagent.web.auth.get_current_user')
    def test_security_middleware_normal_request(self, mock_auth, client):
        """测试安全中间件正常请求"""
        mock_auth.return_value = {"user_id": "test_user", "role": "user"}
        
        response = client.get(
            "/api/v1/agents",
            headers={"Authorization": "Bearer test_token"}
        )
        
        # 正常请求应该通过
        assert response.status_code == 200
    
    def test_security_middleware_client_info_extraction(self, client):
        """测试安全中间件提取客户端信息"""
        response = client.get(
            "/",
            headers={"User-Agent": "Test-Client/1.0"}
        )
        
        assert response.status_code == 200
        # 中间件应该正常处理请求


class TestErrorHandling:
    """测试错误处理"""
    
    def test_invalid_json_request(self, client):
        """测试无效 JSON 请求"""
        response = client.post(
            "/api/v1/chat/chinese_agent",
            data="invalid json",
            headers={"Content-Type": "application/json"}
        )
        
        assert response.status_code == 422  # Unprocessable Entity
    
    def test_missing_required_fields(self, client):
        """测试缺少必需字段"""
        response = client.post(
            "/api/v1/chat/chinese_agent",
            json={},  # 缺少 message 字段
            headers={"Authorization": "Bearer test_token"}
        )
        
        assert response.status_code == 422
    
    def test_invalid_agent_name_format(self, client, valid_chat_request):
        """测试无效的智能体名称格式"""
        response = client.post(
            "/api/v1/chat/",  # 空的智能体名称
            json=valid_chat_request,
            headers={"Authorization": "Bearer test_token"}
        )
        
        assert response.status_code == 404  # Not Found
    
    def test_method_not_allowed(self, client):
        """测试不允许的HTTP方法"""
        response = client.put("/api/v1/health")
        
        assert response.status_code == 405  # Method Not Allowed


class TestAuthentication:
    """测试认证功能"""
    
    @patch('multiagent.web.auth.verify_jwt_token')
    def test_jwt_token_authentication(self, mock_verify, client, valid_chat_request):
        """测试JWT token认证"""
        mock_verify.return_value = {"user_id": "jwt_user", "role": "user"}
        
        with patch('multiagent.web.auth.get_current_user') as mock_get_user:
            mock_get_user.return_value = {"user_id": "jwt_user", "role": "user"}
            
            response = client.post(
                "/api/v1/chat/chinese_agent",
                json=valid_chat_request,
                headers={"Authorization": "Bearer jwt_token"}
            )
            
            assert response.status_code == 200
    
    @patch('multiagent.web.auth.verify_api_key')
    def test_api_key_authentication(self, mock_verify, client, valid_chat_request):
        """测试API Key认证"""
        mock_verify.return_value = True
        
        with patch('multiagent.web.auth.get_current_user') as mock_get_user:
            mock_get_user.return_value = {"user_id": "api_user", "role": "api", "auth_type": "api_key"}
            
            response = client.post(
                "/api/v1/chat/chinese_agent",
                json=valid_chat_request,
                headers={"Authorization": "Bearer test-api-key"}
            )
            
            assert response.status_code == 200
    
    def test_missing_authorization_header(self, client, valid_chat_request):
        """测试缺少认证头部"""
        response = client.post(
            "/api/v1/chat/chinese_agent",
            json=valid_chat_request
        )
        
        assert response.status_code == 403
    
    def test_invalid_authorization_format(self, client, valid_chat_request):
        """测试无效的认证格式"""
        response = client.post(
            "/api/v1/chat/chinese_agent",
            json=valid_chat_request,
            headers={"Authorization": "InvalidFormat token"}
        )
        
        assert response.status_code == 403


@pytest.mark.asyncio
class TestAsyncEndpoints:
    """测试异步端点"""
    
    async def test_async_chat_processing(self, mock_agents):
        """测试异步聊天处理"""
        agent = mock_agents["chinese_agent"]
        
        result = await agent.process("Test message")
        
        assert result["response"] == "Mock response to: Test message"
        assert "metadata" in result
        assert result["metadata"]["agent"] == "chinese_agent"
    
    async def test_concurrent_chat_requests(self, mock_agents):
        """测试并发聊天请求"""
        agent = mock_agents["chinese_agent"]
        
        # 创建多个并发请求
        tasks = [
            agent.process(f"Message {i}")
            for i in range(5)
        ]
        
        results = await asyncio.gather(*tasks)
        
        assert len(results) == 5
        for i, result in enumerate(results):
            assert f"Message {i}" in result["response"]
    
    async def test_agent_request_counting(self, mock_agents):
        """测试智能体请求计数"""
        agent = mock_agents["chinese_agent"]
        initial_count = agent.request_count
        
        await agent.process("Test message 1")
        await agent.process("Test message 2")
        
        assert agent.request_count == initial_count + 2


class TestWebModels:
    """测试 Web 模型"""
    
    def test_chat_request_model_basic(self):
        """测试基本聊天请求模型"""
        request_data = {
            "message": "Hello"
        }
        
        request = ChatRequest(**request_data)
        
        assert request.message == "Hello"
        assert request.agent_type == AgentType.CHINESE  # 默认值
        assert request.session_id is None
        assert request.context is None
    
    def test_chat_request_model_full(self):
        """测试完整聊天请求模型"""
        request_data = {
            "message": "Hello",
            "agent_type": AgentType.BUSINESS,
            "session_id": "session_123",
            "context": {"user_id": "user_456"}
        }
        
        request = ChatRequest(**request_data)
        
        assert request.message == "Hello"
        assert request.agent_type == AgentType.BUSINESS
        assert request.session_id == "session_123"
        assert request.context == {"user_id": "user_456"}
    
    def test_chat_request_validation_empty_message(self):
        """测试聊天请求消息验证"""
        with pytest.raises(ValueError):
            ChatRequest(message="")
    
    def test_chat_request_validation_long_message(self):
        """测试聊天请求消息长度验证"""
        with pytest.raises(ValueError):
            ChatRequest(message="x" * 10001)
    
    def test_chat_response_model(self):
        """测试聊天响应模型"""
        response_data = {
            "response": "Hello back!",
            "agent_type": "chinese",
            "processing_time": 1.23,
            "success": True
        }
        
        response = ChatResponse(**response_data)
        
        assert response.response == "Hello back!"
        assert response.agent_type == "chinese"
        assert response.processing_time == 1.23
        assert response.success is True
        assert response.session_id is None
        assert response.error is None
    
    def test_chat_response_model_with_error(self):
        """测试带错误的聊天响应模型"""
        response_data = {
            "response": "",
            "agent_type": "chinese",
            "processing_time": 0.1,
            "success": False,
            "error": "Processing failed"
        }
        
        response = ChatResponse(**response_data)
        
        assert response.success is False
        assert response.error == "Processing failed"
    
    def test_agent_info_model(self):
        """测试智能体信息模型"""
        agent_data = {
            "name": "test_agent",
            "type": "chat",
            "description": "Test agent",
            "status": "active",
            "capabilities": ["chat", "analysis"]
        }
        
        agent_info = AgentInfo(**agent_data)
        
        assert agent_info.name == "test_agent"
        assert agent_info.type == "chat"
        assert agent_info.description == "Test agent"
        assert agent_info.status == "active"
        assert agent_info.capabilities == ["chat", "analysis"]
    
    def test_health_response_model(self):
        """测试健康响应模型"""
        health_data = {
            "status": "healthy",
            "agents": [
                {
                    "name": "agent1",
                    "type": "chinese",
                    "status": "active",
                    "total_requests": 10
                }
            ],
            "uptime": 3600.5,
            "version": "1.0.0"
        }
        
        health_response = HealthResponse(**health_data)
        
        assert health_response.status == "healthy"
        assert len(health_response.agents) == 1
        assert health_response.uptime == 3600.5
        assert health_response.version == "1.0.0"
    
    def test_agent_type_enum(self):
        """测试智能体类型枚举"""
        assert AgentType.CHINESE == "chinese"
        assert AgentType.BUSINESS == "business"
        assert AgentType.EDUCATION == "education"
        assert AgentType.CUSTOMER_SERVICE == "customer_service"
        
        # 测试枚举值列表
        all_types = list(AgentType)
        assert len(all_types) == 4
        assert AgentType.CHINESE in all_types


class TestCaching:
    """测试缓存功能"""
    
    @patch('multiagent.web.auth.get_current_user')
    def test_chat_response_caching(self, mock_auth, client, valid_chat_request):
        """测试聊天响应缓存"""
        mock_auth.return_value = {"user_id": "test_user", "role": "user"}
        
        # 第一次请求
        response1 = client.post(
            "/api/v1/chat/chinese_agent",
            json=valid_chat_request,
            headers={"Authorization": "Bearer test_token"}
        )
        
        # 第二次相同请求（应该使用缓存）
        response2 = client.post(
            "/api/v1/chat/chinese_agent",
            json=valid_chat_request,
            headers={"Authorization": "Bearer test_token"}
        )
        
        assert response1.status_code == 200
        assert response2.status_code == 200
    
    @patch('multiagent.web.auth.get_current_user')
    def test_agent_list_caching(self, mock_auth, client):
        """测试智能体列表缓存"""
        mock_auth.return_value = {"user_id": "test_user", "role": "user"}
        
        # 第一次请求
        response1 = client.get(
            "/api/v1/agents",
            headers={"Authorization": "Bearer test_token"}
        )
        
        # 第二次请求（应该使用缓存）
        response2 = client.get(
            "/api/v1/agents",
            headers={"Authorization": "Bearer test_token"}
        )
        
        assert response1.status_code == 200
        assert response2.status_code == 200
        assert response1.json() == response2.json()


class TestPerformance:
    """测试性能相关功能"""
    
    @patch('multiagent.web.auth.get_current_user')
    def test_response_time_measurement(self, mock_auth, client, valid_chat_request):
        """测试响应时间测量"""
        mock_auth.return_value = {"user_id": "test_user", "role": "user"}
        
        start_time = time.time()
        response = client.post(
            "/api/v1/chat/chinese_agent",
            json=valid_chat_request,
            headers={"Authorization": "Bearer test_token"}
        )
        end_time = time.time()
        
        assert response.status_code == 200
        
        # 验证响应时间在合理范围内
        response_time = end_time - start_time
        assert response_time < 5.0  # 应该在5秒内完成
    
    @patch('multiagent.web.auth.get_current_user')
    def test_concurrent_requests_handling(self, mock_auth, client, valid_chat_request):
        """测试并发请求处理"""
        mock_auth.return_value = {"user_id": "test_user", "role": "user"}
        
        import threading
        import queue
        
        results = queue.Queue()
        
        def make_request():
            response = client.post(
                "/api/v1/chat/chinese_agent",
                json=valid_chat_request,
                headers={"Authorization": "Bearer test_token"}
            )
            results.put(response.status_code)
        
        # 创建多个并发线程
        threads = []
        for _ in range(5):
            thread = threading.Thread(target=make_request)
            threads.append(thread)
            thread.start()
        
        # 等待所有线程完成
        for thread in threads:
            thread.join()
        
        # 检查所有请求都成功
        while not results.empty():
            status_code = results.get()
            assert status_code == 200


class TestSecurityFeatures:
    """测试安全功能"""
    
    def test_request_size_limit(self, client):
        """测试请求大小限制"""
        # 创建一个非常大的请求
        large_request = {
            "message": "x" * 50000,  # 50KB消息
            "context": {"large_data": "y" * 50000}
        }
        
        response = client.post(
            "/api/v1/chat/chinese_agent",
            json=large_request,
            headers={"Authorization": "Bearer test_token"}
        )
        
        # 应该被拒绝（消息过长）
        assert response.status_code == 400
    
    @patch('multiagent.web.auth.get_current_user')
    def test_sql_injection_protection(self, mock_auth, client):
        """测试SQL注入保护"""
        mock_auth.return_value = {"user_id": "test_user", "role": "user"}
        
        malicious_request = {
            "message": "'; DROP TABLE users; --",
            "context": {"user_id": "1' OR '1'='1"}
        }
        
        response = client.post(
            "/api/v1/chat/chinese_agent",
            json=malicious_request,
            headers={"Authorization": "Bearer test_token"}
        )
        
        # 应该正常处理，不会执行恶意代码
        assert response.status_code == 200
    
    @patch('multiagent.web.auth.get_current_user')
    def test_xss_protection(self, mock_auth, client):
        """测试XSS保护"""
        mock_auth.return_value = {"user_id": "test_user", "role": "user"}
        
        xss_request = {
            "message": "<script>alert('XSS')</script>",
            "context": {"data": "<img src=x onerror=alert('XSS')>"}
        }
        
        response = client.post(
            "/api/v1/chat/chinese_agent",
            json=xss_request,
            headers={"Authorization": "Bearer test_token"}
        )
        
        # 应该正常处理
        assert response.status_code == 200
        data = response.json()
        # 响应中不应该包含未转义的脚本
        assert "<script>" not in data["response"]


if __name__ == "__main__":
    pytest.main([__file__, "-v"])