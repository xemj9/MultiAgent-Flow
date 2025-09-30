"""
集成测试 - 智能体集成
测试智能体与工具、配置系统的集成
"""
import pytest
import asyncio
import tempfile
import json
from pathlib import Path
from unittest.mock import Mock, AsyncMock, patch

from multiagent.agents.chinese_agent import ChineseAgent
from multiagent.agents.business_agent import BusinessAgent
from multiagent.agents.customer_service_agent import CustomerServiceAgent
from multiagent.config.settings import Settings
from multiagent.config.agent_config import AgentConfig
from multiagent.tools.text_processor import TextProcessor
from multiagent.tools.sentiment_analyzer import SentimentAnalyzer
from multiagent.tools.knowledge_base import KnowledgeBase


class TestAgentToolIntegration:
    """测试智能体与工具的集成"""
    
    @pytest.fixture
    async def setup_environment(self, tmp_path):
        """设置测试环境"""
        # 创建临时配置目录
        config_dir = tmp_path / "configs"
        config_dir.mkdir()
        
        # 创建智能体配置
        agent_config = {
            "name": "test_agent",
            "model": "gpt-3.5-turbo",
            "temperature": 0.7,
            "max_tokens": 1000,
            "tools": ["text_processor", "sentiment_analyzer"]
        }
        
        agent_config_file = config_dir / "test_agent.yaml"
        with open(agent_config_file, 'w', encoding='utf-8') as f:
            import yaml
            yaml.dump(agent_config, f, allow_unicode=True)
        
        # 创建知识库数据
        kb_data = {
            "faq": [
                {"question": "如何使用智能体", "answer": "通过调用process方法"},
                {"question": "支持哪些语言", "answer": "主要支持中文"}
            ]
        }
        
        kb_file = tmp_path / "knowledge.json"
        with open(kb_file, 'w', encoding='utf-8') as f:
            json.dump(kb_data, f, ensure_ascii=False)
        
        return {
            "config_dir": str(config_dir),
            "kb_file": str(kb_file),
            "agent_config": agent_config
        }
    
    @pytest.mark.asyncio
    async def test_chinese_agent_with_text_processor(self, setup_environment):
        """测试中文智能体与文本处理器集成"""
        env = setup_environment
        
        # 创建智能体配置
        config = AgentConfig(
            name="test_chinese_agent",
            model="gpt-3.5-turbo",
            temperature=0.7
        )
        
        # 创建智能体和工具
        agent = ChineseAgent(name="test_agent", config=config)
        text_processor = TextProcessor()
        
        # 模拟工具注册
        agent.tools = {"text_processor": text_processor}
        
        # 测试文本处理集成
        test_text = "人工智能技术正在快速发展，深度学习是其重要分支。"
        
        with patch.object(text_processor, 'segment') as mock_segment:
            mock_segment.return_value = ["人工智能", "技术", "正在", "快速", "发展"]
            
            with patch.object(agent, '_call_llm', new_callable=AsyncMock) as mock_llm:
                mock_llm.return_value = "AI技术分析完成"
                
                result = await agent.process(test_text)
                
                assert result == "AI技术分析完成"
                mock_segment.assert_called_once_with(test_text)
    
    @pytest.mark.asyncio
    async def test_customer_service_agent_integration(self, setup_environment):
        """测试客服智能体完整集成"""
        env = setup_environment
        
        config = AgentConfig(
            name="cs_agent",
            model="gpt-3.5-turbo",
            temperature=0.3
        )
        
        # 创建智能体和工具
        agent = CustomerServiceAgent(name="cs_agent", config=config)
        sentiment_analyzer = SentimentAnalyzer()
        knowledge_base = KnowledgeBase(env["kb_file"])
        
        agent.tools = {
            "sentiment_analyzer": sentiment_analyzer,
            "knowledge_base": knowledge_base
        }
        
        # 测试客户查询处理流程
        customer_query = "我对产品很不满意，想要退货"
        
        with patch.object(sentiment_analyzer, 'analyze', new_callable=AsyncMock) as mock_sentiment:
            mock_sentiment.return_value = {"sentiment": "negative", "confidence": 0.8}
            
            with patch.object(knowledge_base, 'search', new_callable=AsyncMock) as mock_kb:
                mock_kb.return_value = "退货政策：30天内可退货"
                
                with patch.object(agent, '_call_llm', new_callable=AsyncMock) as mock_llm:
                    mock_llm.return_value = "理解您的不满，我们支持30天内退货"
                    
                    result = await agent.handle_query(customer_query)
                    
                    assert "退货" in result
                    mock_sentiment.assert_called_once_with(customer_query)
                    mock_kb.assert_called_once()


class TestConfigurationIntegration:
    """测试配置系统集成"""
    
    @pytest.fixture
    def config_setup(self, tmp_path):
        """设置配置测试环境"""
        config_dir = tmp_path / "configs"
        config_dir.mkdir()
        
        # 创建智能体配置
        agents_dir = config_dir / "agents"
        agents_dir.mkdir()
        
        agent_config = {
            "name": "integration_test_agent",
            "model": "gpt-3.5-turbo",
            "temperature": 0.5,
            "max_tokens": 2000,
            "system_prompt": "你是一个专业的AI助手",
            "tools": ["text_processor", "sentiment_analyzer"]
        }
        
        with open(agents_dir / "test.yaml", 'w', encoding='utf-8') as f:
            import yaml
            yaml.dump(agent_config, f, allow_unicode=True)
        
        # 创建工具配置
        tools_dir = config_dir / "tools"
        tools_dir.mkdir()
        
        tool_config = {
            "text_processor": {
                "enable_paddle": False,
                "custom_dict_path": None,
                "stop_words_path": None
            },
            "sentiment_analyzer": {
                "model_path": None,
                "threshold": 0.5
            }
        }
        
        with open(tools_dir / "config.yaml", 'w', encoding='utf-8') as f:
            import yaml
            yaml.dump(tool_config, f, allow_unicode=True)
        
        return str(config_dir)
    
    def test_settings_loading(self, config_setup):
        """测试配置加载"""
        settings = Settings(config_dir=config_setup)
        
        # 测试加载智能体配置
        agent_config = settings.load_agent_config("test")
        
        assert agent_config.name == "integration_test_agent"
        assert agent_config.model == "gpt-3.5-turbo"
        assert agent_config.temperature == 0.5
        assert agent_config.max_tokens == 2000
    
    def test_tool_config_loading(self, config_setup):
        """测试工具配置加载"""
        settings = Settings(config_dir=config_setup)
        
        # 测试加载工具配置
        tool_config = settings.load_tool_config("config")
        
        assert "text_processor" in tool_config
        assert "sentiment_analyzer" in tool_config
        assert tool_config["text_processor"]["enable_paddle"] is False


class TestEndToEndWorkflow:
    """端到端工作流测试"""
    
    @pytest.mark.asyncio
    async def test_complete_workflow(self, tmp_path):
        """测试完整的工作流程"""
        # 设置环境
        config_dir = tmp_path / "configs"
        config_dir.mkdir()
        
        # 创建完整的配置
        agent_config = AgentConfig(
            name="workflow_agent",
            model="gpt-3.5-turbo",
            temperature=0.7
        )
        
        # 创建智能体
        agent = ChineseAgent(name="workflow_agent", config=agent_config)
        
        # 创建工具链
        text_processor = TextProcessor()
        sentiment_analyzer = SentimentAnalyzer()
        
        # 注册工具
        agent.tools = {
            "text_processor": text_processor,
            "sentiment_analyzer": sentiment_analyzer
        }
        
        # 模拟完整的处理流程
        input_text = "我觉得这个产品的质量还不错，但是价格有点贵。"
        
        with patch.object(text_processor, 'segment') as mock_segment:
            mock_segment.return_value = ["产品", "质量", "不错", "价格", "贵"]
            
            with patch.object(sentiment_analyzer, 'analyze', new_callable=AsyncMock) as mock_sentiment:
                mock_sentiment.return_value = {"sentiment": "neutral", "confidence": 0.6}
                
                with patch.object(agent, '_call_llm', new_callable=AsyncMock) as mock_llm:
                    mock_llm.return_value = "理解您的反馈，产品质量不错但价格偏高"
                    
                    # 执行完整流程
                    result = await agent.process(input_text)
                    
                    # 验证结果
                    assert result == "理解您的反馈，产品质量不错但价格偏高"
                    
                    # 验证工具调用
                    mock_segment.assert_called_once_with(input_text)
                    mock_sentiment.assert_called_once_with(input_text)
                    mock_llm.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_error_handling_integration(self):
        """测试错误处理集成"""
        config = AgentConfig(
            name="error_test_agent",
            model="gpt-3.5-turbo",
            temperature=0.7
        )
        
        agent = ChineseAgent(name="error_test_agent", config=config)
        text_processor = TextProcessor()
        
        agent.tools = {"text_processor": text_processor}
        
        # 测试工具错误处理
        with patch.object(text_processor, 'segment') as mock_segment:
            mock_segment.side_effect = Exception("分词错误")
            
            with patch.object(agent, '_call_llm', new_callable=AsyncMock) as mock_llm:
                mock_llm.return_value = "处理出现错误，请重试"
                
                result = await agent.process("测试文本")
                
                # 验证错误被正确处理
                assert "错误" in result or "重试" in result
    
    @pytest.mark.asyncio
    async def test_concurrent_processing(self):
        """测试并发处理"""
        config = AgentConfig(
            name="concurrent_agent",
            model="gpt-3.5-turbo",
            temperature=0.7
        )
        
        agent = ChineseAgent(name="concurrent_agent", config=config)
        
        # 模拟并发请求
        tasks = []
        for i in range(5):
            with patch.object(agent, '_call_llm', new_callable=AsyncMock) as mock_llm:
                mock_llm.return_value = f"响应 {i}"
                task = agent.process(f"请求 {i}")
                tasks.append(task)
        
        # 等待所有任务完成
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        # 验证结果
        assert len(results) == 5
        for i, result in enumerate(results):
            if not isinstance(result, Exception):
                assert isinstance(result, str)