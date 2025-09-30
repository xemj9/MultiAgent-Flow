import pytest
import time
import threading
import psutil
from concurrent.futures import ThreadPoolExecutor, as_completed
from multiagent.tools.text_processor import TextProcessor
from multiagent.tools.sentiment_analyzer import SentimentAnalyzer
from multiagent.tools.knowledge_base import KnowledgeBase
from multiagent.tools.http_client import HTTPClient
from multiagent.config.settings import Settings


class TestToolPerformance:
    """工具性能测试类"""
    
    @pytest.fixture(autouse=True)
    def setup_method(self):
        """测试前设置"""
        self.settings = Settings()
        self.text_processor = TextProcessor(self.settings.get_tool_config("text_processor"))
        self.sentiment_analyzer = SentimentAnalyzer(self.settings.get_tool_config("sentiment_analyzer"))
        self.knowledge_base = KnowledgeBase(self.settings.get_tool_config("knowledge_base"))
        self.http_client = HTTPClient(self.settings.get_tool_config("http_client"))
        
        # 测试数据
        self.test_texts = [
            "这是一个非常好的产品，我很满意",
            "服务态度很差，完全不推荐",
            "价格合理，质量不错，值得购买",
            "物流速度太慢了，等了很久才收到",
            "客服回复及时，解决问题很专业"
        ]
        
        self.long_text = "这是一个很长的文本" * 1000
    
    def test_text_processing_performance(self):
        """测试文本处理性能"""
        # 测试分词性能
        start_time = time.time()
        for text in self.test_texts:
            tokens = self.text_processor.tokenize(text)
            assert len(tokens) > 0, "分词结果为空"
        tokenize_time = time.time() - start_time
        
        # 测试关键词提取性能
        start_time = time.time()
        for text in self.test_texts:
            keywords = self.text_processor.extract_keywords(text)
            assert len(keywords) >= 0, "关键词提取失败"
        keyword_time = time.time() - start_time
        
        print(f"分词性能: {tokenize_time:.3f}秒 ({len(self.test_texts)}个文本)")
        print(f"关键词提取性能: {keyword_time:.3f}秒 ({len(self.test_texts)}个文本)")
        
        # 断言性能要求
        assert tokenize_time < 2.0, f"分词性能过慢: {tokenize_time:.3f}秒"
        assert keyword_time < 3.0, f"关键词提取性能过慢: {keyword_time:.3f}秒"
    
    def test_sentiment_analysis_performance(self):
        """测试情感分析性能"""
        start_time = time.time()
        results = []
        
        for text in self.test_texts:
            sentiment = self.sentiment_analyzer.analyze(text)
            results.append(sentiment)
            assert sentiment is not None, "情感分析结果为空"
        
        analysis_time = time.time() - start_time
        avg_time_per_text = analysis_time / len(self.test_texts)
        
        print(f"情感分析性能: {analysis_time:.3f}秒 ({len(self.test_texts)}个文本)")
        print(f"平均每个文本: {avg_time_per_text:.3f}秒")
        
        # 断言性能要求
        assert analysis_time < 5.0, f"情感分析性能过慢: {analysis_time:.3f}秒"
        assert avg_time_per_text < 1.0, f"单个文本分析过慢: {avg_time_per_text:.3f}秒"
    
    def test_knowledge_base_search_performance(self):
        """测试知识库搜索性能"""
        search_queries = [
            "退换货政策",
            "配送时间",
            "支付方式",
            "售后服务",
            "产品保修"
        ]
        
        start_time = time.time()
        results = []
        
        for query in search_queries:
            search_result = self.knowledge_base.search(query)
            results.append(search_result)
            assert search_result is not None, f"知识库搜索失败: {query}"
        
        search_time = time.time() - start_time
        avg_search_time = search_time / len(search_queries)
        
        print(f"知识库搜索性能: {search_time:.3f}秒 ({len(search_queries)}个查询)")
        print(f"平均每个查询: {avg_search_time:.3f}秒")
        
        # 断言性能要求
        assert search_time < 3.0, f"知识库搜索性能过慢: {search_time:.3f}秒"
        assert avg_search_time < 0.6, f"单个查询过慢: {avg_search_time:.3f}秒"
    
    def test_concurrent_tool_processing(self):
        """测试工具并发处理性能"""
        def process_text_concurrently(text):
            start_time = time.time()
            
            # 并发执行多个工具
            tokens = self.text_processor.tokenize(text)
            sentiment = self.sentiment_analyzer.analyze(text)
            keywords = self.text_processor.extract_keywords(text)
            
            end_time = time.time()
            return end_time - start_time, (tokens, sentiment, keywords)
        
        concurrent_count = 3
        with ThreadPoolExecutor(max_workers=concurrent_count) as executor:
            futures = []
            for i in range(concurrent_count):
                future = executor.submit(process_text_concurrently, self.test_texts[i % len(self.test_texts)])
                futures.append(future)
            
            processing_times = []
            for future in as_completed(futures):
                processing_time, results = future.result()
                processing_times.append(processing_time)
                
                tokens, sentiment, keywords = results
                assert len(tokens) > 0, "并发分词失败"
                assert sentiment is not None, "并发情感分析失败"
                assert keywords is not None, "并发关键词提取失败"
            
            avg_processing_time = sum(processing_times) / len(processing_times)
            max_processing_time = max(processing_times)
            
            print(f"并发工具处理平均时间: {avg_processing_time:.3f}秒")
            print(f"并发工具处理最大时间: {max_processing_time:.3f}秒")
            
            # 断言并发性能
            assert avg_processing_time < 4.0, f"并发处理平均时间过长: {avg_processing_time:.3f}秒"
            assert max_processing_time < 6.0, f"并发处理最大时间过长: {max_processing_time:.3f}秒"
    
    def test_large_text_processing_performance(self):
        """测试大文本处理性能"""
        start_time = time.time()
        
        # 处理大文本
        tokens = self.text_processor.tokenize(self.long_text)
        tokenize_time = time.time() - start_time
        
        start_time = time.time()
        sentiment = self.sentiment_analyzer.analyze(self.long_text)
        sentiment_time = time.time() - start_time
        
        start_time = time.time()
        keywords = self.text_processor.extract_keywords(self.long_text)
        keyword_time = time.time() - start_time
        
        print(f"大文本分词时间: {tokenize_time:.3f}秒 (文本长度: {len(self.long_text)})")
        print(f"大文本情感分析时间: {sentiment_time:.3f}秒")
        print(f"大文本关键词提取时间: {keyword_time:.3f}秒")
        
        # 断言大文本处理性能
        assert tokenize_time < 10.0, f"大文本分词时间过长: {tokenize_time:.3f}秒"
        assert sentiment_time < 15.0, f"大文本情感分析时间过长: {sentiment_time:.3f}秒"
        assert keyword_time < 12.0, f"大文本关键词提取时间过长: {keyword_time:.3f}秒"
        
        # 验证结果
        assert len(tokens) > 0, "大文本分词结果为空"
        assert sentiment is not None, "大文本情感分析结果为空"
        assert keywords is not None, "大文本关键词提取结果为空"
    
    def test_tool_memory_usage(self):
        """测试工具内存使用情况"""
        process = psutil.Process()
        initial_memory = process.memory_info().rss / 1024 / 1024  # MB
        
        # 执行大量工具操作
        for i in range(100):
            text = self.test_texts[i % len(self.test_texts)]
            
            self.text_processor.tokenize(text)
            self.sentiment_analyzer.analyze(text)
            self.text_processor.extract_keywords(text)
            
            if i % 20 == 0:
                current_memory = process.memory_info().rss / 1024 / 1024
                memory_increase = current_memory - initial_memory
                print(f"第{i}次操作后内存使用: {current_memory:.2f}MB (增长: {memory_increase:.2f}MB)")
        
        final_memory = process.memory_info().rss / 1024 / 1024
        total_memory_increase = final_memory - initial_memory
        
        print(f"工具操作总内存增长: {total_memory_increase:.2f}MB")
        
        # 断言内存使用合理
        assert total_memory_increase < 50, f"工具内存使用过多: {total_memory_increase:.2f}MB"


if __name__ == "__main__":
    pytest.main(["-v", __file__])