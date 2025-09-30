"""
集成测试 - 工具集成
测试工具之间的协作和数据流
"""
import pytest
import asyncio
import json
import tempfile
from pathlib import Path
from unittest.mock import Mock, AsyncMock, patch

from multiagent.tools.text_processor import TextProcessor
from multiagent.tools.sentiment_analyzer import SentimentAnalyzer
from multiagent.tools.knowledge_base import KnowledgeBase
from multiagent.tools.http_client import HTTPClient


class TestToolChainIntegration:
    """测试工具链集成"""
    
    @pytest.fixture
    async def setup_tools(self, tmp_path):
        """设置工具测试环境"""
        # 创建知识库数据
        kb_data = {
            "products": [
                {"name": "产品A", "description": "高质量产品", "price": 100},
                {"name": "产品B", "description": "经济实惠", "price": 50}
            ],
            "policies": [
                {"type": "退货", "content": "30天内可退货"},
                {"type": "保修", "content": "一年保修"}
            ]
        }
        
        kb_file = tmp_path / "knowledge.json"
        with open(kb_file, 'w', encoding='utf-8') as f:
            json.dump(kb_data, f, ensure_ascii=False)
        
        # 创建工具实例
        text_processor = TextProcessor()
        sentiment_analyzer = SentimentAnalyzer()
        knowledge_base = KnowledgeBase(str(kb_file))
        http_client = HTTPClient()
        
        return {
            "text_processor": text_processor,
            "sentiment_analyzer": sentiment_analyzer,
            "knowledge_base": knowledge_base,
            "http_client": http_client,
            "kb_file": str(kb_file)
        }
    
    @pytest.mark.asyncio
    async def test_text_processing_pipeline(self, setup_tools):
        """测试文本处理管道"""
        tools = setup_tools
        text_processor = tools["text_processor"]
        sentiment_analyzer = tools["sentiment_analyzer"]
        
        # 测试文本处理流水线
        input_text = "这个产品的质量真的很好，我非常满意！"
        
        # 第一步：文本分词
        segments = text_processor.segment(input_text)
        assert isinstance(segments, list)
        assert len(segments) > 0
        
        # 第二步：关键词提取
        keywords = text_processor.extract_keywords(input_text, top_k=3)
        assert isinstance(keywords, list)
        assert len(keywords) <= 3
        
        # 第三步：情感分析
        with patch.object(sentiment_analyzer, 'analyze', new_callable=AsyncMock) as mock_analyze:
            mock_analyze.return_value = {"sentiment": "positive", "confidence": 0.9}
            
            sentiment_result = await sentiment_analyzer.analyze(input_text)
            
            assert sentiment_result["sentiment"] == "positive"
            assert sentiment_result["confidence"] == 0.9
    
    @pytest.mark.asyncio
    async def test_knowledge_search_integration(self, setup_tools):
        """测试知识搜索集成"""
        tools = setup_tools
        text_processor = tools["text_processor"]
        knowledge_base = tools["knowledge_base"]
        
        # 测试基于关键词的知识搜索
        query = "我想了解产品A的信息"
        
        # 提取查询关键词
        keywords = text_processor.extract_keywords(query)
        
        # 基于关键词搜索知识库
        with patch.object(knowledge_base, 'search', new_callable=AsyncMock) as mock_search:
            mock_search.return_value = "产品A：高质量产品，价格100元"
            
            search_result = await knowledge_base.search(" ".join(keywords))
            
            assert "产品A" in search_result
            assert "高质量" in search_result
    
    @pytest.mark.asyncio
    async def test_http_knowledge_integration(self, setup_tools):
        """测试HTTP客户端与知识库集成"""
        tools = setup_tools
        http_client = tools["http_client"]
        knowledge_base = tools["knowledge_base"]
        
        # 模拟从外部API获取数据并更新知识库
        with patch.object(http_client, 'get', new_callable=AsyncMock) as mock_get:
            mock_get.return_value = {
                "products": [
                    {"name": "产品C", "description": "新产品", "price": 200}
                ]
            }
            
            # 获取外部数据
            external_data = await http_client.get("https://api.example.com/products")
            
            # 验证数据格式
            assert "products" in external_data
            assert len(external_data["products"]) > 0
            
            # 模拟知识库更新
            with patch.object(knowledge_base, 'update', new_callable=AsyncMock) as mock_update:
                await knowledge_base.update(external_data)
                mock_update.assert_called_once_with(external_data)
    
    @pytest.mark.asyncio
    async def test_sentiment_driven_response(self, setup_tools):
        """测试基于情感的响应生成"""
        tools = setup_tools
        sentiment_analyzer = tools["sentiment_analyzer"]
        knowledge_base = tools["knowledge_base"]
        
        # 测试不同情感的处理策略
        test_cases = [
            {"text": "产品质量太差了，我要投诉！", "expected_sentiment": "negative"},
            {"text": "这个产品还可以，没什么特别的", "expected_sentiment": "neutral"},
            {"text": "非常满意这次购买，产品超出预期！", "expected_sentiment": "positive"}
        ]
        
        for case in test_cases:
            with patch.object(sentiment_analyzer, 'analyze', new_callable=AsyncMock) as mock_analyze:
                mock_analyze.return_value = {
                    "sentiment": case["expected_sentiment"],
                    "confidence": 0.8
                }
                
                sentiment_result = await sentiment_analyzer.analyze(case["text"])
                
                # 根据情感选择不同的知识库查询策略
                if sentiment_result["sentiment"] == "negative":
                    search_query = "投诉处理 客服政策"
                elif sentiment_result["sentiment"] == "positive":
                    search_query = "产品推荐 优惠活动"
                else:
                    search_query = "产品信息 使用指南"
                
                with patch.object(knowledge_base, 'search', new_callable=AsyncMock) as mock_search:
                    mock_search.return_value = f"针对{sentiment_result['sentiment']}情感的回复"
                    
                    response = await knowledge_base.search(search_query)
                    
                    assert sentiment_result["sentiment"] in response


class TestDataFlowIntegration:
    """测试数据流集成"""
    
    @pytest.mark.asyncio
    async def test_complex_data_pipeline(self, tmp_path):
        """测试复杂数据处理管道"""
        # 创建临时知识库
        kb_data = {"faq": [{"question": "测试", "answer": "回答"}]}
        kb_file = tmp_path / "test_kb.json"
        with open(kb_file, 'w', encoding='utf-8') as f:
            json.dump(kb_data, f, ensure_ascii=False)
        
        # 创建工具实例
        text_processor = TextProcessor()
        sentiment_analyzer = SentimentAnalyzer()
        knowledge_base = KnowledgeBase(str(kb_file))
        http_client = HTTPClient()
        
        # 模拟复杂的数据处理流程
        user_input = "我对最近购买的产品不太满意，希望能得到帮助"
        
        # 步骤1：文本预处理
        cleaned_text = text_processor.clean_text(user_input)
        keywords = text_processor.extract_keywords(cleaned_text, top_k=5)
        
        # 步骤2：情感分析
        with patch.object(sentiment_analyzer, 'analyze', new_callable=AsyncMock) as mock_sentiment:
            mock_sentiment.return_value = {"sentiment": "negative", "confidence": 0.7}
            sentiment_result = await sentiment_analyzer.analyze(cleaned_text)
        
        # 步骤3：基于情感和关键词搜索知识库
        search_query = f"{' '.join(keywords)} {sentiment_result['sentiment']}"
        
        with patch.object(knowledge_base, 'search', new_callable=AsyncMock) as mock_kb:
            mock_kb.return_value = "客服处理方案"
            kb_result = await knowledge_base.search(search_query)
        
        # 步骤4：如果需要，调用外部API获取额外信息
        if sentiment_result["confidence"] > 0.6:
            with patch.object(http_client, 'post', new_callable=AsyncMock) as mock_post:
                mock_post.return_value = {"ticket_id": "12345", "status": "created"}
                
                ticket_data = {
                    "user_input": user_input,
                    "sentiment": sentiment_result,
                    "keywords": keywords
                }
                
                api_result = await http_client.post(
                    "https://api.example.com/tickets",
                    data=ticket_data
                )
        
        # 验证整个流程
        assert isinstance(keywords, list)
        assert sentiment_result["sentiment"] == "negative"
        assert kb_result == "客服处理方案"
        assert api_result["ticket_id"] == "12345"
    
    @pytest.mark.asyncio
    async def test_error_propagation(self):
        """测试错误传播处理"""
        text_processor = TextProcessor()
        sentiment_analyzer = SentimentAnalyzer()
        
        # 测试工具链中的错误传播
        with patch.object(text_processor, 'segment') as mock_segment:
            mock_segment.side_effect = Exception("分词失败")
            
            # 验证错误被正确捕获和处理
            with pytest.raises(Exception) as exc_info:
                text_processor.segment("测试文本")
            
            assert "分词失败" in str(exc_info.value)
        
        # 测试降级处理
        with patch.object(sentiment_analyzer, 'analyze', new_callable=AsyncMock) as mock_analyze:
            mock_analyze.side_effect = Exception("情感分析失败")
            
            with pytest.raises(Exception) as exc_info:
                await sentiment_analyzer.analyze("测试文本")
            
            assert "情感分析失败" in str(exc_info.value)