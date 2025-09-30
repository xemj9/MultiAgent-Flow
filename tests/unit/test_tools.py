"""
单元测试 - 工具模块
测试各种工具的基本功能
"""
import pytest
import asyncio
from unittest.mock import Mock, AsyncMock, patch, mock_open
from multiagent.tools.text_processor import TextProcessor
from multiagent.tools.sentiment_analyzer import SentimentAnalyzer
from multiagent.tools.knowledge_base import KnowledgeBase
from multiagent.tools.http_client import HTTPClient


class TestTextProcessor:
    """测试文本处理器"""
    
    @pytest.fixture
    def text_processor(self):
        return TextProcessor()
    
    def test_initialization(self, text_processor):
        """测试初始化"""
        assert text_processor is not None
        assert hasattr(text_processor, 'segment')
        assert hasattr(text_processor, 'extract_keywords')
    
    def test_chinese_segmentation(self, text_processor):
        """测试中文分词"""
        text = "我爱北京天安门"
        result = text_processor.segment(text)
        
        assert isinstance(result, list)
        assert len(result) > 0
        assert all(isinstance(word, str) for word in result)
    
    def test_keyword_extraction(self, text_processor):
        """测试关键词提取"""
        text = "人工智能是未来科技发展的重要方向，机器学习和深度学习是其核心技术"
        keywords = text_processor.extract_keywords(text, top_k=5)
        
        assert isinstance(keywords, list)
        assert len(keywords) <= 5
        assert all(isinstance(kw, str) for kw in keywords)
    
    def test_text_cleaning(self, text_processor):
        """测试文本清理"""
        dirty_text = "  这是一个\n\t包含空格和换行的\r\n文本  "
        clean_text = text_processor.clean_text(dirty_text)
        
        assert clean_text.strip() == clean_text
        assert "\n" not in clean_text
        assert "\t" not in clean_text
        assert "\r" not in clean_text
    
    def test_empty_text_handling(self, text_processor):
        """测试空文本处理"""
        assert text_processor.segment("") == []
        assert text_processor.extract_keywords("") == []
        assert text_processor.clean_text("") == ""


class TestSentimentAnalyzer:
    """测试情感分析器"""
    
    @pytest.fixture
    def sentiment_analyzer(self):
        return SentimentAnalyzer()
    
    def test_initialization(self, sentiment_analyzer):
        """测试初始化"""
        assert sentiment_analyzer is not None
        assert hasattr(sentiment_analyzer, 'analyze')
    
    @pytest.mark.asyncio
    async def test_positive_sentiment(self, sentiment_analyzer):
        """测试积极情感分析"""
        positive_texts = [
            "我很喜欢这个产品",
            "服务态度非常好",
            "质量很棒，推荐购买"
        ]
        
        for text in positive_texts:
            result = await sentiment_analyzer.analyze(text)
            assert result['sentiment'] in ['positive', 'neutral']
            assert 0 <= result['confidence'] <= 1
    
    @pytest.mark.asyncio
    async def test_negative_sentiment(self, sentiment_analyzer):
        """测试消极情感分析"""
        negative_texts = [
            "这个产品太差了",
            "服务态度很恶劣",
            "质量不好，不推荐"
        ]
        
        for text in negative_texts:
            result = await sentiment_analyzer.analyze(text)
            assert result['sentiment'] in ['negative', 'neutral']
            assert 0 <= result['confidence'] <= 1
    
    @pytest.mark.asyncio
    async def test_batch_analysis(self, sentiment_analyzer):
        """测试批量分析"""
        texts = [
            "很好的产品",
            "一般般",
            "太差了"
        ]
        
        results = await sentiment_analyzer.batch_analyze(texts)
        
        assert len(results) == len(texts)
        for result in results:
            assert 'sentiment' in result
            assert 'confidence' in result


class TestKnowledgeBase:
    """测试知识库"""
    
    @pytest.fixture
    def knowledge_base(self, tmp_path):
        # 创建临时知识库文件
        kb_file = tmp_path / "test_kb.json"
        kb_data = {
            "faq": [
                {"question": "如何退货", "answer": "30天内可退货"},
                {"question": "配送时间", "answer": "3-5个工作日"}
            ]
        }
        
        import json
        with open(kb_file, 'w', encoding='utf-8') as f:
            json.dump(kb_data, f, ensure_ascii=False)
        
        return KnowledgeBase(str(kb_file))
    
    def test_initialization(self, knowledge_base):
        """测试初始化"""
        assert knowledge_base is not None
        assert hasattr(knowledge_base, 'search')
    
    @pytest.mark.asyncio
    async def test_search_existing_question(self, knowledge_base):
        """测试搜索已存在的问题"""
        result = await knowledge_base.search("退货")
        
        assert result is not None
        assert "30天内可退货" in result
    
    @pytest.mark.asyncio
    async def test_search_nonexistent_question(self, knowledge_base):
        """测试搜索不存在的问题"""
        result = await knowledge_base.search("不存在的问题")
        
        assert result is None or result == ""
    
    @pytest.mark.asyncio
    async def test_fuzzy_search(self, knowledge_base):
        """测试模糊搜索"""
        result = await knowledge_base.search("配送")
        
        assert result is not None
        assert "工作日" in result


class TestHTTPClient:
    """测试HTTP客户端"""
    
    @pytest.fixture
    def http_client(self):
        return HTTPClient()
    
    def test_initialization(self, http_client):
        """测试初始化"""
        assert http_client is not None
        assert hasattr(http_client, 'get')
        assert hasattr(http_client, 'post')
    
    @pytest.mark.asyncio
    async def test_get_request(self, http_client):
        """测试GET请求"""
        with patch('aiohttp.ClientSession.get') as mock_get:
            mock_response = AsyncMock()
            mock_response.status = 200
            mock_response.json.return_value = {"status": "success"}
            mock_get.return_value.__aenter__.return_value = mock_response
            
            result = await http_client.get("https://api.example.com/test")
            
            assert result['status'] == "success"
            mock_get.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_post_request(self, http_client):
        """测试POST请求"""
        with patch('aiohttp.ClientSession.post') as mock_post:
            mock_response = AsyncMock()
            mock_response.status = 201
            mock_response.json.return_value = {"id": 123, "created": True}
            mock_post.return_value.__aenter__.return_value = mock_response
            
            data = {"name": "test", "value": "data"}
            result = await http_client.post("https://api.example.com/create", data=data)
            
            assert result['created'] is True
            assert result['id'] == 123
            mock_post.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_request_timeout(self, http_client):
        """测试请求超时"""
        with patch('aiohttp.ClientSession.get') as mock_get:
            mock_get.side_effect = asyncio.TimeoutError()
            
            with pytest.raises(asyncio.TimeoutError):
                await http_client.get("https://api.example.com/slow", timeout=1)