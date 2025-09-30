"""
单元测试 - 智能体模块
测试各种智能体的基本功能
"""
import pytest
import asyncio
from unittest.mock import Mock, AsyncMock, patch
from multiagent.agents.chinese_agent import ChineseAgent
from multiagent.agents.business_agent import BusinessAgent
from multiagent.agents.customer_service_agent import CustomerServiceAgent
from multiagent.config.agent_config import AgentConfig


class TestChineseAgent:
    """测试中文智能体"""
    
    @pytest.fixture
    def agent_config(self):
        return AgentConfig(
            name="test_chinese_agent",
            model="gpt-3.5-turbo",
            temperature=0.7,
            max_tokens=1000
        )
    
    @pytest.fixture
    def chinese_agent(self, agent_config):
        return ChineseAgent(config=agent_config)
    
    def test_agent_initialization(self, chinese_agent):
        """测试智能体初始化"""
        assert chinese_agent.name == "test_chinese_agent"
        assert chinese_agent.config.model == "gpt-3.5-turbo"
        assert chinese_agent.config.temperature == 0.7
    
    @pytest.mark.asyncio
    async def test_process_text(self, chinese_agent):
        """测试文本处理功能"""
        with patch.object(chinese_agent, '_call_llm', new_callable=AsyncMock) as mock_llm:
            mock_llm.return_value = "这是一个测试响应"
            
            result = await chinese_agent.process("你好，世界！")
            
            assert result == "这是一个测试响应"
            mock_llm.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_chinese_text_processing(self, chinese_agent):
        """测试中文文本特殊处理"""
        test_cases = [
            "你好，世界！",
            "这是一个测试句子。",
            "包含标点符号：，。！？；：",
            "混合English和中文"
        ]
        
        for text in test_cases:
            with patch.object(chinese_agent, '_call_llm', new_callable=AsyncMock) as mock_llm:
                mock_llm.return_value = f"处理结果：{text}"
                result = await chinese_agent.process(text)
                assert "处理结果：" in result


class TestBusinessAgent:
    """测试商业智能体"""
    
    @pytest.fixture
    def business_agent(self, agent_config):
        return BusinessAgent(config=agent_config)
    
    def test_business_agent_initialization(self, business_agent):
        """测试商业智能体初始化"""
        assert business_agent.name == "test_chinese_agent"
        assert hasattr(business_agent, 'business_tools')
    
    @pytest.mark.asyncio
    async def test_analyze_business_data(self, business_agent):
        """测试商业数据分析"""
        test_data = {
            "revenue": 1000000,
            "costs": 800000,
            "customers": 5000
        }
        
        with patch.object(business_agent, '_analyze_data', new_callable=AsyncMock) as mock_analyze:
            mock_analyze.return_value = {"profit_margin": 0.2, "roi": 0.25}
            
            result = await business_agent.analyze_business_data(test_data)
            
            assert "profit_margin" in result
            assert "roi" in result
            mock_analyze.assert_called_once_with(test_data)


class TestCustomerServiceAgent:
    """测试客服智能体"""
    
    @pytest.fixture
    def cs_agent(self, agent_config):
        return CustomerServiceAgent(config=agent_config)
    
    def test_cs_agent_initialization(self, cs_agent):
        """测试客服智能体初始化"""
        assert cs_agent.name == "test_chinese_agent"
        assert hasattr(cs_agent, 'knowledge_base')
    
    @pytest.mark.asyncio
    async def test_handle_customer_query(self, cs_agent):
        """测试客户查询处理"""
        query = "我想了解退货政策"
        
        with patch.object(cs_agent, '_search_knowledge', new_callable=AsyncMock) as mock_search:
            mock_search.return_value = "退货政策：30天内可退货"
            
            result = await cs_agent.handle_query(query)
            
            assert "退货政策" in result
            mock_search.assert_called_once_with(query)
    
    @pytest.mark.asyncio
    async def test_sentiment_analysis(self, cs_agent):
        """测试情感分析"""
        positive_text = "我很满意这个产品"
        negative_text = "这个产品太差了"
        
        with patch.object(cs_agent, '_analyze_sentiment', new_callable=AsyncMock) as mock_sentiment:
            mock_sentiment.side_effect = ["positive", "negative"]
            
            pos_result = await cs_agent.analyze_sentiment(positive_text)
            neg_result = await cs_agent.analyze_sentiment(negative_text)
            
            assert pos_result == "positive"
            assert neg_result == "negative"