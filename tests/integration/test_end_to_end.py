"""
端到端集成测试
测试完整的多智能体工作流程
"""

import pytest
import asyncio
import tempfile
import yaml
from pathlib import Path
from unittest.mock import patch, AsyncMock

from multiagent.agents.chinese_agent import ChineseAgent
from multiagent.config.agent_config import AgentConfig
from multiagent.config.model_config import ModelConfig, ModelProvider
from multiagent.models import ModelFactory
from multiagent.tools import ToolRegistry
from multiagent.web.app import create_app
from fastapi.testclient import TestClient


@pytest.fixture
def temp_workspace():
    """创建临时工作空间"""
    with tempfile.TemporaryDirectory() as temp_dir:
        workspace = Path(temp_dir)
        
        # 创建配置目录
        config_dir = workspace / "configs"
        config_dir.mkdir()
        
        # 创建数据目录
        data_dir = workspace / "data"
        data_dir.mkdir()
        
        yield {
            "workspace": workspace,
            "config_dir": config_dir,
            "data_dir": data_dir
        }


@pytest.fixture
def sample_configs(temp_workspace):
    """创建示例配置文件"""
    config_dir = temp_workspace["config_dir"]
    
    # 模型配置
    model_config = {
        "provider": "mock",
        "model_name": "mock-model",
        "api_key": "test-key",
        "base_url": "http://localhost:8000",
        "temperature": 0.7,
        "max_tokens": 1000
    }
    
    # 智能体配置
    agent_config = {
        "name": "test_chinese_agent",
        "type": "chinese",
        "description": "测试中文智能体",
        "model": model_config,
        "tools": ["text_processor", "sentiment_analyzer"],
        "max_iterations": 5,
        "timeout": 30
    }
    
    # Web 配置
    web_config = {
        "host": "127.0.0.1",
        "port": 8000,
        "debug": True,
        "cors": {
            "allow_origins": ["http://localhost:3000"],
            "allow_credentials": True
        }
    }
    
    # 主配置文件
    main_config = {
        "agent": agent_config,
        "web": web_config,
        "logging": {
            "level": "INFO",
            "format": "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
        }
    }
    
    config_file = config_dir / "config.yaml"
    with open(config_file, 'w', encoding='utf-8') as f:
        yaml.dump(main_config, f, allow_unicode=True)
    
    return {
        "config_file": config_file,
        "model_config": model_config,
        "agent_config": agent_config,
        "web_config": web_config
    }


class MockModelClient:
    """端到端测试用的模拟模型客户端"""
    
    def __init__(self, config):
        self.config = config
    
    def _validate_config(self):
        if not self.config.api_key:
            raise ValueError("API key is required")
    
    async def chat(self, messages, **kwargs):
        """模拟聊天响应"""
        from multiagent.models import ModelResponse
        
        # 根据消息内容生成不同响应
        user_message = messages[-1].get("content", "") if messages else ""
        
        if "情感" in user_message or "sentiment" in user_message.lower():
            response = "根据分析，这段文本表达了积极的情感。"
        elif "关键词" in user_message or "keyword" in user_message.lower():
            response = "提取的关键词包括：人工智能、机器学习、深度学习。"
        elif "总结" in user_message or "summary" in user_message.lower():
            response = "这是一个关于人工智能技术发展的总结。"
        else:
            response = f"我理解您的问题：{user_message}。这是一个智能的回复。"
        
        return ModelResponse(
            content=response,
            usage={"prompt_tokens": 50, "completion_tokens": 30, "total_tokens": 80},
            model=self.config.model_name,
            finish_reason="stop",
            metadata={"mock": True}
        )
    
    def chat_sync(self, messages, **kwargs):
        """同步聊天（用于测试）"""
        import asyncio
        return asyncio.run(self.chat(messages, **kwargs))
    
    async def chat_stream(self, messages, **kwargs):
        """流式聊天"""
        from multiagent.models import ModelResponse
        
        response_text = await self.chat(messages, **kwargs)
        words = response_text.content.split()
        
        for i, word in enumerate(words):
            yield ModelResponse(
                content=word + " ",
                usage={"prompt_tokens": 50, "completion_tokens": i+1, "total_tokens": 50+i+1},
                model=self.config.model_name,
                finish_reason=None if i < len(words)-1 else "stop"
            )


@pytest.mark.integration
class TestEndToEndWorkflow:
    """端到端工作流测试"""
    
    def setup_method(self):
        """测试前设置"""
        # 注册模拟模型客户端
        ModelFactory.register_client("mock", MockModelClient)
    
    def teardown_method(self):
        """测试后清理"""
        # 清理模型工厂注册
        ModelFactory.clear_registry()
        # 重新注册默认客户端
        from multiagent.models.factory import _auto_register_clients
        _auto_register_clients()
    
    @pytest.mark.asyncio
    async def test_agent_creation_and_processing(self, sample_configs):
        """测试智能体创建和处理"""
        # 创建模型配置
        model_config = ModelConfig(**sample_configs["model_config"])
        
        # 创建智能体配置
        agent_config_data = sample_configs["agent_config"].copy()
        agent_config_data["model"] = model_config
        agent_config = AgentConfig(**agent_config_data)
        
        # 创建智能体
        agent = ChineseAgent(agent_config)
        
        # 构建智能体（初始化工具等）
        await agent.build()
        
        # 测试基本处理
        result = await agent.process(
            message="请分析这段文本的情感倾向",
            context={"session_id": "test_session"}
        )
        
        assert "response" in result
        assert "情感" in result["response"] or "积极" in result["response"]
        assert "metadata" in result
    
    @pytest.mark.asyncio
    async def test_multi_turn_conversation(self, sample_configs):
        """测试多轮对话"""
        # 创建智能体
        model_config = ModelConfig(**sample_configs["model_config"])
        agent_config_data = sample_configs["agent_config"].copy()
        agent_config_data["model"] = model_config
        agent_config = AgentConfig(**agent_config_data)
        
        agent = ChineseAgent(agent_config)
        await agent.build()
        
        # 第一轮对话
        result1 = await agent.process(
            message="你好，请介绍一下自己",
            context={"session_id": "multi_turn_test"}
        )
        
        assert "response" in result1
        
        # 第二轮对话（带上下文）
        result2 = await agent.process(
            message="请分析一下人工智能的发展趋势",
            context={
                "session_id": "multi_turn_test",
                "previous_messages": [
                    {"role": "user", "content": "你好，请介绍一下自己"},
                    {"role": "assistant", "content": result1["response"]}
                ]
            }
        )
        
        assert "response" in result2
        assert "人工智能" in result2["response"] or "AI" in result2["response"]
    
    @pytest.mark.asyncio
    async def test_tool_integration(self, sample_configs):
        """测试工具集成"""
        # 创建智能体
        model_config = ModelConfig(**sample_configs["model_config"])
        agent_config_data = sample_configs["agent_config"].copy()
        agent_config_data["model"] = model_config
        agent_config = AgentConfig(**agent_config_data)
        
        agent = ChineseAgent(agent_config)
        await agent.build()
        
        # 测试文本处理工具
        result = await agent.process(
            message="请提取这段文本的关键词：人工智能是未来科技发展的重要方向",
            context={"use_tools": True}
        )
        
        assert "response" in result
        # 应该包含关键词相关的响应
        assert "关键词" in result["response"] or "人工智能" in result["response"]
    
    def test_web_api_integration(self, sample_configs):
        """测试 Web API 集成"""
        # 创建智能体
        model_config = ModelConfig(**sample_configs["model_config"])
        agent_config_data = sample_configs["agent_config"].copy()
        agent_config_data["model"] = model_config
        agent_config = AgentConfig(**agent_config_data)
        
        # 由于异步限制，这里创建一个简化的智能体
        class SimpleAgent:
            def __init__(self, config):
                self.config = config
                self.name = config.name
                self.agent_type = config.type
                self.description = config.description
                self.capabilities = ["chat", "analysis"]
            
            async def process(self, message, context=None, config=None):
                return {
                    "response": f"处理消息: {message}",
                    "metadata": {"agent": self.name}
                }
        
        agent = SimpleAgent(agent_config)
        agents = {"test_chinese_agent": agent}
        
        # 创建 Web 应用
        app = create_app(
            agents=agents,
            debug=True,
            environment="test"
        )
        
        client = TestClient(app)
        
        # 测试健康检查
        response = client.get("/api/v1/health")
        assert response.status_code == 200
        
        health_data = response.json()
        assert health_data["status"] == "healthy"
        assert len(health_data["agents"]) == 1
        
        # 测试智能体列表（需要认证）
        with patch('multiagent.web.auth.get_current_user') as mock_auth:
            mock_auth.return_value = {"user_id": "test_user"}
            
            response = client.get(
                "/api/v1/agents",
                headers={"Authorization": "Bearer test_token"}
            )
            assert response.status_code == 200
            
            agents_data = response.json()
            assert len(agents_data) == 1
            assert agents_data[0]["name"] == "test_chinese_agent"
        
        # 测试聊天接口
        with patch('multiagent.web.auth.get_current_user') as mock_auth:
            mock_auth.return_value = {"user_id": "test_user"}
            
            chat_request = {
                "message": "你好，请介绍一下自己",
                "context": {"session_id": "test_session"}
            }
            
            response = client.post(
                "/api/v1/chat/test_chinese_agent",
                json=chat_request,
                headers={"Authorization": "Bearer test_token"}
            )
            assert response.status_code == 200
            
            chat_data = response.json()
            assert chat_data["success"] is True
            assert "处理消息" in chat_data["response"]


@pytest.mark.integration
class TestErrorHandlingIntegration:
    """错误处理集成测试"""
    
    @pytest.mark.asyncio
    async def test_model_client_error_handling(self, sample_configs):
        """测试模型客户端错误处理"""
        # 创建会抛出异常的模型客户端
        class ErrorModelClient:
            def __init__(self, config):
                self.config = config
            
            def _validate_config(self):
                pass
            
            async def chat(self, messages, **kwargs):
                raise Exception("Model service unavailable")
        
        # 临时注册错误客户端
        ModelFactory.register_client("error_mock", ErrorModelClient)
        
        try:
            # 创建使用错误客户端的配置
            model_config_data = sample_configs["model_config"].copy()
            model_config_data["provider"] = "error_mock"
            model_config = ModelConfig(**model_config_data)
            
            agent_config_data = sample_configs["agent_config"].copy()
            agent_config_data["model"] = model_config
            agent_config = AgentConfig(**agent_config_data)
            
            agent = ChineseAgent(agent_config)
            await agent.build()
            
            # 处理应该优雅地处理错误
            result = await agent.process(
                message="测试错误处理",
                context={"session_id": "error_test"}
            )
            
            # 应该返回错误信息而不是崩溃
            assert "error" in result or "错误" in result.get("response", "")
            
        finally:
            ModelFactory.unregister_client("error_mock")
    
    @pytest.mark.asyncio
    async def test_timeout_handling(self, sample_configs):
        """测试超时处理"""
        # 创建慢响应的模型客户端
        class SlowModelClient:
            def __init__(self, config):
                self.config = config
            
            def _validate_config(self):
                pass
            
            async def chat(self, messages, **kwargs):
                await asyncio.sleep(5)  # 模拟慢响应
                from multiagent.models import ModelResponse
                return ModelResponse(
                    content="Slow response",
                    usage={"total_tokens": 10},
                    model=self.config.model_name
                )
        
        ModelFactory.register_client("slow_mock", SlowModelClient)
        
        try:
            model_config_data = sample_configs["model_config"].copy()
            model_config_data["provider"] = "slow_mock"
            model_config = ModelConfig(**model_config_data)
            
            agent_config_data = sample_configs["agent_config"].copy()
            agent_config_data["model"] = model_config
            agent_config_data["timeout"] = 2  # 2秒超时
            agent_config = AgentConfig(**agent_config_data)
            
            agent = ChineseAgent(agent_config)
            await agent.build()
            
            # 应该在超时时间内返回
            start_time = asyncio.get_event_loop().time()
            result = await agent.process(
                message="测试超时",
                context={"session_id": "timeout_test"}
            )
            end_time = asyncio.get_event_loop().time()
            
            # 应该在合理时间内完成（考虑超时处理）
            assert end_time - start_time < 10
            
        finally:
            ModelFactory.unregister_client("slow_mock")


@pytest.mark.performance
class TestPerformanceIntegration:
    """性能集成测试"""
    
    @pytest.mark.asyncio
    async def test_concurrent_agent_processing(self, sample_configs):
        """测试并发智能体处理"""
        # 注册快速模拟客户端
        ModelFactory.register_client("fast_mock", MockModelClient)
        
        try:
            # 创建多个智能体
            agents = []
            for i in range(3):
                model_config = ModelConfig(**sample_configs["model_config"])
                model_config.provider = "fast_mock"
                
                agent_config_data = sample_configs["agent_config"].copy()
                agent_config_data["name"] = f"agent_{i}"
                agent_config_data["model"] = model_config
                agent_config = AgentConfig(**agent_config_data)
                
                agent = ChineseAgent(agent_config)
                await agent.build()
                agents.append(agent)
            
            # 并发处理请求
            async def process_message(agent, message_id):
                return await agent.process(
                    message=f"并发测试消息 {message_id}",
                    context={"session_id": f"concurrent_{message_id}"}
                )
            
            # 创建并发任务
            tasks = []
            for i, agent in enumerate(agents):
                for j in range(5):  # 每个智能体处理5个消息
                    task = process_message(agent, f"{i}_{j}")
                    tasks.append(task)
            
            # 执行并发任务
            import time
            start_time = time.time()
            results = await asyncio.gather(*tasks, return_exceptions=True)
            end_time = time.time()
            
            # 验证结果
            successful_results = [r for r in results if not isinstance(r, Exception)]
            assert len(successful_results) >= len(tasks) * 0.8  # 至少80%成功
            
            # 性能检查（并发应该比串行快）
            elapsed_time = end_time - start_time
            assert elapsed_time < 10  # 应该在10秒内完成
            
        finally:
            ModelFactory.unregister_client("fast_mock")
    
    @pytest.mark.asyncio
    async def test_memory_usage_stability(self, sample_configs):
        """测试内存使用稳定性"""
        import psutil
        import gc
        
        ModelFactory.register_client("memory_mock", MockModelClient)
        
        try:
            model_config = ModelConfig(**sample_configs["model_config"])
            model_config.provider = "memory_mock"
            
            agent_config_data = sample_configs["agent_config"].copy()
            agent_config_data["model"] = model_config
            agent_config = AgentConfig(**agent_config_data)
            
            agent = ChineseAgent(agent_config)
            await agent.build()
            
            # 记录初始内存使用
            process = psutil.Process()
            initial_memory = process.memory_info().rss
            
            # 处理大量消息
            for i in range(100):
                await agent.process(
                    message=f"内存测试消息 {i}",
                    context={"session_id": f"memory_test_{i}"}
                )
                
                # 每10次强制垃圾回收
                if i % 10 == 0:
                    gc.collect()
            
            # 检查最终内存使用
            final_memory = process.memory_info().rss
            memory_increase = final_memory - initial_memory
            
            # 内存增长应该在合理范围内（小于100MB）
            assert memory_increase < 100 * 1024 * 1024
            
        finally:
            ModelFactory.unregister_client("memory_mock")


@pytest.mark.integration
class TestConfigurationIntegration:
    """配置集成测试"""
    
    def test_config_file_integration(self, sample_configs, temp_workspace):
        """测试配置文件集成"""
        from multiagent.config.unified_config import get_config_manager
        
        config_manager = get_config_manager()
        config = config_manager.load_config(str(sample_configs["config_file"]))
        
        # 验证配置加载
        assert "agent" in config
        assert "web" in config
        assert config["agent"]["name"] == "test_chinese_agent"
        assert config["web"]["port"] == 8000
        
        # 测试配置获取
        agent_config = config_manager.get_config("agent")
        assert agent_config["type"] == "chinese"
        
        web_config = config_manager.get_config("web")
        assert web_config["debug"] is True
    
    def test_environment_override_integration(self, sample_configs):
        """测试环境变量覆盖集成"""
        from multiagent.config.unified_config import get_config_manager
        import os
        
        with patch.dict(os.environ, {
            'MULTIAGENT_WEB_PORT': '9000',
            'MULTIAGENT_WEB_DEBUG': 'false',
            'MULTIAGENT_AGENT_MAX_ITERATIONS': '10'
        }):
            config_manager = get_config_manager()
            config = config_manager.load_config(str(sample_configs["config_file"]))
            
            # 环境变量应该覆盖配置文件
            assert config["web"]["port"] == 9000
            assert config["web"]["debug"] is False
            assert config["agent"]["max_iterations"] == 10