"""
Pytest配置文件
提供测试用的fixtures和配置
"""

import pytest
import asyncio
import tempfile
import shutil
from pathlib import Path
from typing import Dict, Any, Generator
from unittest.mock import Mock, AsyncMock

import sys
sys.path.insert(0, str(Path(__file__).parent.parent))

from multiagent import ChineseAgent, AgentConfig
from multiagent.tools import ToolRegistry
from multiagent.config import ModelConfig

@pytest.fixture(scope="session")
def event_loop():
    """创建事件循环"""
    loop = asyncio.new_event_loop()
    yield loop
    loop.close()

@pytest.fixture
def temp_dir() -> Generator[Path, None, None]:
    """创建临时目录"""
    temp_path = Path(tempfile.mkdtemp())
    yield temp_path
    shutil.rmtree(temp_path)

@pytest.fixture
def sample_config() -> Dict[str, Any]:
    """示例配置"""
    return {
        "model": "mock",
        "temperature": 0.7,
        "max_tokens": 1000,
        "timeout": 30,
        "chinese_dict_path": "configs/dicts/chinese_dict.txt",
        "stop_words_path": "data/lexicons/stop_words.txt"
    }

@pytest.fixture
def agent_config(sample_config: Dict[str, Any]) -> AgentConfig:
    """智能体配置"""
    return AgentConfig(
        name="test_agent",
        model_name=sample_config["model"],
        temperature=sample_config["temperature"],
        max_tokens=sample_config["max_tokens"]
    )

@pytest.fixture
def model_config() -> ModelConfig:
    """模型配置"""
    return ModelConfig(
        provider="mock",
        model_name="mock-model",
        api_key="test-key",
        base_url="http://localhost:8000",
        temperature=0.7,
        max_tokens=1000
    )

@pytest.fixture
async def chinese_agent(agent_config: AgentConfig) -> ChineseAgent:
    """中文智能体实例"""
    agent = ChineseAgent(agent_config)
    # 模拟初始化
    agent._initialized = True
    return agent

@pytest.fixture
def tool_registry() -> ToolRegistry:
    """工具注册表"""
    registry = ToolRegistry()
    
    # 添加模拟工具
    mock_tool = Mock()
    mock_tool.name = "mock_tool"
    mock_tool.description = "A mock tool for testing"
    mock_tool.execute = AsyncMock(return_value="mock result")
    
    registry.register("mock_tool", mock_tool)
    return registry

@pytest.fixture
def sample_text_data() -> Dict[str, str]:
    """示例文本数据"""
    return {
        "simple": "你好，世界！",
        "complex": "这是一个复杂的中文句子，包含了各种标点符号和数字123。",
        "english": "Hello, this is English text mixed with 中文。",
        "empty": "",
        "whitespace": "   \n\t   ",
        "long": "这是一个很长的文本" * 100,
        "special_chars": "特殊字符：@#$%^&*()_+-=[]{}|;':\",./<>?",
        "numbers": "数字测试：123456789，百分之五十，第一名",
        "sentiment_positive": "今天天气真好，我很开心！",
        "sentiment_negative": "这个产品质量太差了，非常失望。"
    }

@pytest.fixture
def sample_knowledge_data() -> Dict[str, Any]:
    """示例知识库数据"""
    return {
        "faq": [
            {
                "question": "如何使用这个系统？",
                "answer": "您可以通过命令行或Web界面使用本系统。",
                "category": "使用指南"
            },
            {
                "question": "支持哪些语言？",
                "answer": "目前主要支持中文，也支持部分英文功能。",
                "category": "功能特性"
            }
        ],
        "policies": [
            {
                "title": "用户隐私政策",
                "content": "我们重视用户隐私，不会泄露用户信息。",
                "version": "1.0"
            }
        ]
    }

@pytest.fixture
def mock_http_client():
    """模拟HTTP客户端"""
    client = Mock()
    client.get = AsyncMock()
    client.post = AsyncMock()
    client.put = AsyncMock()
    client.delete = AsyncMock()
    return client

@pytest.fixture
def mock_llm_response():
    """模拟LLM响应"""
    return {
        "choices": [
            {
                "message": {
                    "content": "这是一个模拟的AI响应。",
                    "role": "assistant"
                },
                "finish_reason": "stop"
            }
        ],
        "usage": {
            "prompt_tokens": 10,
            "completion_tokens": 20,
            "total_tokens": 30
        }
    }

# 测试标记
pytest_plugins = []

def pytest_configure(config):
    """Pytest配置"""
    config.addinivalue_line(
        "markers", "slow: marks tests as slow (deselect with '-m \"not slow\"')"
    )
    config.addinivalue_line(
        "markers", "integration: marks tests as integration tests"
    )
    config.addinivalue_line(
        "markers", "unit: marks tests as unit tests"
    )
    config.addinivalue_line(
        "markers", "performance: marks tests as performance tests"
    )

@pytest.fixture(autouse=True)
def setup_test_environment(monkeypatch):
    """自动设置测试环境"""
    # 设置测试环境变量
    monkeypatch.setenv("ENVIRONMENT", "test")
    monkeypatch.setenv("LOG_LEVEL", "DEBUG")
    monkeypatch.setenv("OPENAI_API_KEY", "test-key")
    monkeypatch.setenv("QIANFAN_ACCESS_KEY", "test-access-key")
    monkeypatch.setenv("QIANFAN_SECRET_KEY", "test-secret-key")