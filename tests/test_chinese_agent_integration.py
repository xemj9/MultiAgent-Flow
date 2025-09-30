"""
ChineseAgent 集成测试

测试模型客户端集成是否正常工作。
"""

import asyncio
import pytest
from unittest.mock import AsyncMock, MagicMock

from multiagent.agents.chinese_agent import ChineseAgent
from multiagent.config.agent_config import AgentConfig
from multiagent.models.response import ModelResponse


class TestChineseAgentIntegration:
    """ChineseAgent 集成测试类"""
    
    @pytest.fixture
    def mock_config(self):
        """创建测试配置"""
        return AgentConfig(
            name="test_chinese_agent",
            description="测试中文智能体",
            model_provider="openai",
            model_name="gpt-3.5-turbo",
            temperature=0.7,
            max_tokens=1000,
            system_prompt="你是一个测试用的中文AI助手。"
        )
    
    @pytest.fixture
    def mock_model_response(self):
        """创建模拟的模型响应"""
        return ModelResponse(
            content="这是一个测试回复。",
            model="gpt-3.5-turbo",
            provider="openai",
            prompt_tokens=10,
            completion_tokens=5,
            total_tokens=15,
            request_id="test-request-123",
            finish_reason="stop"
        )
    
    @pytest.mark.asyncio
    async def test_agent_initialization(self, mock_config):
        """测试智能体初始化"""
        agent = ChineseAgent("test_agent", mock_config)
        
        # 模拟模型客户端
        mock_client = AsyncMock()
        agent.model_client = mock_client
        
        assert agent.name == "test_agent"
        assert agent.config == mock_config
        assert agent.model_client is not None
    
    @pytest.mark.asyncio
    async def test_process_chinese_request(self, mock_config, mock_model_response):
        """测试中文请求处理"""
        agent = ChineseAgent("test_agent", mock_config)
        
        # 模拟模型客户端
        mock_client = AsyncMock()
        mock_client.chat.return_value = mock_model_response
        agent.model_client = mock_client
        
        # 测试处理请求
        result = await agent._process_chinese_request("你好，世界！")
        
        # 验证结果
        assert "response" in result
        assert result["response"] == "这是一个测试回复。"
        assert result["language"] == "zh-CN"
        assert "tokens_used" in result
        assert result["tokens_used"]["total_tokens"] == 15
        
        # 验证模型调用
        mock_client.chat.assert_called_once()
        call_args = mock_client.chat.call_args
        messages = call_args[1]["messages"]
        assert len(messages) == 2
        assert messages[0]["role"] == "system"
        assert messages[1]["role"] == "user"
        assert messages[1]["content"] == "你好，世界！"
    
    @pytest.mark.asyncio
    async def test_process_with_context(self, mock_config, mock_model_response):
        """测试带上下文的处理"""
        agent = ChineseAgent("test_agent", mock_config)
        
        # 模拟模型客户端
        mock_client = AsyncMock()
        mock_client.chat.return_value = mock_model_response
        agent.model_client = mock_client
        
        # 准备上下文
        context = {
            "domain": "technology",
            "history": [
                {"role": "user", "content": "什么是AI？"},
                {"role": "assistant", "content": "AI是人工智能。"}
            ]
        }
        
        # 测试处理请求
        input_data = {
            "message": "AI有什么应用？",
            "context": context
        }
        
        result = await agent._process_chinese_request(input_data)
        
        # 验证结果
        assert "response" in result
        assert result["language"] == "zh-CN"
        
        # 验证模型调用包含历史记录
        mock_client.chat.assert_called_once()
        call_args = mock_client.chat.call_args
        messages = call_args[1]["messages"]
        assert len(messages) == 4  # system + history(2) + current user
    
    @pytest.mark.asyncio
    async def test_error_handling(self, mock_config):
        """测试错误处理"""
        agent = ChineseAgent("test_agent", mock_config)
        
        # 模拟模型客户端抛出异常
        mock_client = AsyncMock()
        mock_client.chat.side_effect = Exception("API调用失败")
        agent.model_client = mock_client
        
        # 测试处理请求
        result = await agent._process_chinese_request("测试消息")
        
        # 验证错误处理
        assert "response" in result
        assert "抱歉" in result["response"]
        assert "error" in result
        assert result["error"] == "API调用失败"
    
    @pytest.mark.asyncio
    async def test_web_api_process_method(self, mock_config, mock_model_response):
        """测试Web API兼容的process方法"""
        agent = ChineseAgent("test_agent", mock_config)
        
        # 模拟模型客户端
        mock_client = AsyncMock()
        mock_client.chat.return_value = mock_model_response
        agent.model_client = mock_client
        
        # 模拟文本处理器
        agent.text_processor = MagicMock()
        agent.text_processor.normalize_punctuation.return_value = "你好！"
        agent.text_processor.format_chinese_text.return_value = "这是一个测试回复。"
        
        # 测试process方法
        result = await agent.process(
            message="你好！",
            context={"domain": "general"}
        )
        
        # 验证返回格式
        assert "response" in result
        assert "metadata" in result
        assert result["response"] == "这是一个测试回复。"
        assert result["metadata"]["language"] == "zh-CN"
        assert result["metadata"]["agent_type"] == "chinese_optimized"
        assert "tokens_used" in result["metadata"]


# 运行测试的简单脚本
async def run_simple_test():
    """运行简单的集成测试"""
    print("开始ChineseAgent集成测试...")
    
    # 创建配置
    config = AgentConfig(
        name="test_agent",
        model_provider="openai",
        model_name="gpt-3.5-turbo",
        system_prompt="你是一个测试用的中文AI助手。"
    )
    
    # 创建智能体
    agent = ChineseAgent("test_agent", config)
    
    # 模拟模型客户端（用于测试）
    mock_client = AsyncMock()
    mock_response = ModelResponse(
        content="你好！我是测试AI助手。",
        model="gpt-3.5-turbo",
        provider="openai",
        prompt_tokens=10,
        completion_tokens=8,
        total_tokens=18
    )
    mock_client.chat.return_value = mock_response
    agent.model_client = mock_client
    
    # 模拟文本处理器
    agent.text_processor = MagicMock()
    agent.text_processor.normalize_punctuation.side_effect = lambda x: x
    agent.text_processor.format_chinese_text.side_effect = lambda x: x
    
    try:
        # 测试基本功能
        result = await agent.process("你好，请介绍一下自己。")
        print(f"✓ 基本功能测试通过")
        print(f"  响应: {result['response']}")
        print(f"  元数据: {result['metadata']}")
        
        # 测试错误处理
        mock_client.chat.side_effect = Exception("测试错误")
        result = await agent.process("这会触发错误")
        print(f"✓ 错误处理测试通过")
        print(f"  错误响应: {result['response']}")
        
        print("所有测试通过！")
        
    except Exception as e:
        print(f"✗ 测试失败: {e}")
    
    finally:
        await agent.cleanup()


if __name__ == "__main__":
    asyncio.run(run_simple_test())