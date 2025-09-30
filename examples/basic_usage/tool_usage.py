#!/usr/bin/env python3
"""
工具使用示例
演示如何在 MultiAgent-Flow 中使用各种工具
"""

import asyncio
import os
import sys
from pathlib import Path

# 添加项目根目录到 Python 路径
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

from multiagent.agents.chinese_agent import ChineseAgent
from multiagent.tools.http_client import HTTPClient
from multiagent.tools.knowledge_base import KnowledgeBase
from multiagent.tools.sentiment_analyzer import SentimentAnalyzer
from multiagent.tools.text_processor import TextProcessor
from multiagent.config.settings import Settings
from multiagent.utils.logger import get_logger

logger = get_logger(__name__)


class ToolUsageDemo:
    """工具使用演示类"""
    
    def __init__(self):
        """初始化演示类"""
        self.settings = Settings()
        self.agent = None
        self.tools = {}
        
    async def initialize(self):
        """初始化智能体和工具"""
        try:
            # 加载智能体配置
            agent_config = self.settings.load_agent_config("chinese_agent")
            
            # 创建中文智能体
            self.agent = ChineseAgent(
                name="demo_agent",
                config=agent_config
            )
            
            # 初始化工具
            await self._initialize_tools()
            
            logger.info("工具演示初始化完成")
            
        except Exception as e:
            logger.error(f"初始化失败: {e}")
            raise
    
    async def _initialize_tools(self):
        """初始化各种工具"""
        try:
            # HTTP客户端工具
            self.tools['http_client'] = HTTPClient(
                name="http_client",
                config={
                    'timeout': 30,
                    'max_retries': 3,
                    'headers': {
                        'User-Agent': 'MultiAgent-Flow/1.0'
                    }
                }
            )
            
            # 知识库工具
            self.tools['knowledge_base'] = KnowledgeBase(
                name="knowledge_base",
                config={
                    'data_path': 'data/knowledge',
                    'index_type': 'faiss'
                }
            )
            
            # 情感分析工具
            self.tools['sentiment_analyzer'] = SentimentAnalyzer(
                name="sentiment_analyzer",
                config={
                    'model_path': 'data/models/sentiment',
                    'threshold': 0.5
                }
            )
            
            # 文本处理工具
            self.tools['text_processor'] = TextProcessor(
                name="text_processor",
                config={
                    'dict_path': 'configs/dicts/chinese_dict.txt'
                }
            )
            
            logger.info("工具初始化完成")
            
        except Exception as e:
            logger.error(f"工具初始化失败: {e}")
            raise
    
    async def demo_http_client(self):
        """演示HTTP客户端工具"""
        logger.info("=== HTTP客户端工具演示 ===")
        
        http_client = self.tools['http_client']
        
        try:
            # GET请求示例
            response = await http_client.get("https://httpbin.org/get")
            logger.info(f"GET请求结果: {response.get('status', 'unknown')}")
            
            # POST请求示例
            post_data = {"message": "Hello from MultiAgent-Flow"}
            response = await http_client.post(
                "https://httpbin.org/post",
                data=post_data
            )
            logger.info(f"POST请求结果: {response.get('status', 'unknown')}")
            
        except Exception as e:
            logger.error(f"HTTP客户端演示失败: {e}")
    
    async def demo_knowledge_base(self):
        """演示知识库工具"""
        logger.info("=== 知识库工具演示 ===")
        
        kb = self.tools['knowledge_base']
        
        try:
            # 添加知识
            await kb.add_document(
                "doc1",
                "MultiAgent-Flow是一个强大的多智能体框架"
            )
            
            # 搜索知识
            results = await kb.search("多智能体框架", top_k=5)
            logger.info(f"知识库搜索结果: {len(results)} 条")
            
            # 获取相关文档
            docs = await kb.get_relevant_documents("框架特性")
            logger.info(f"相关文档: {len(docs)} 个")
            
        except Exception as e:
            logger.error(f"知识库演示失败: {e}")
    
    async def demo_sentiment_analyzer(self):
        """演示情感分析工具"""
        logger.info("=== 情感分析工具演示 ===")
        
        analyzer = self.tools['sentiment_analyzer']
        
        try:
            # 分析正面情感
            positive_text = "这个产品真的很棒，我非常满意！"
            result = await analyzer.analyze(positive_text)
            logger.info(f"正面文本分析: {result}")
            
            # 分析负面情感
            negative_text = "这个服务太差了，完全不满意。"
            result = await analyzer.analyze(negative_text)
            logger.info(f"负面文本分析: {result}")
            
            # 批量分析
            texts = [
                "产品质量很好",
                "服务态度不错",
                "价格有点贵",
                "总体还算满意"
            ]
            results = await analyzer.batch_analyze(texts)
            logger.info(f"批量分析结果: {len(results)} 条")
            
        except Exception as e:
            logger.error(f"情感分析演示失败: {e}")
    
    async def demo_text_processor(self):
        """演示文本处理工具"""
        logger.info("=== 文本处理工具演示 ===")
        
        processor = self.tools['text_processor']
        
        try:
            # 文本分词
            text = "MultiAgent-Flow是一个优秀的多智能体开发框架"
            tokens = await processor.tokenize(text)
            logger.info(f"分词结果: {tokens}")
            
            # 关键词提取
            keywords = await processor.extract_keywords(text, top_k=5)
            logger.info(f"关键词: {keywords}")
            
            # 文本摘要
            long_text = """
            MultiAgent-Flow是一个专为中文场景优化的多智能体框架。
            它提供了丰富的智能体实现，支持百度生态系统集成，
            并且针对客服、教育、商业分析等垂直领域进行了优化。
            框架采用高性能的异步架构，能够处理大规模的并发请求。
            """
            summary = await processor.summarize(long_text, max_length=50)
            logger.info(f"文本摘要: {summary}")
            
        except Exception as e:
            logger.error(f"文本处理演示失败: {e}")
    
    async def demo_agent_with_tools(self):
        """演示智能体使用工具"""
        logger.info("=== 智能体工具集成演示 ===")
        
        try:
            # 为智能体配置工具
            self.agent.add_tool(self.tools['http_client'])
            self.agent.add_tool(self.tools['knowledge_base'])
            self.agent.add_tool(self.tools['sentiment_analyzer'])
            self.agent.add_tool(self.tools['text_processor'])
            
            # 构建智能体
            await self.agent.build()
            
            # 执行任务
            input_data = {
                "query": "请帮我分析一下用户反馈的情感，并从知识库中找到相关的解决方案",
                "user_feedback": "这个产品的使用体验不太好，希望能够改进"
            }
            
            trace = await self.agent.run(input_data)
            logger.info(f"智能体执行结果: {trace.get_summary()}")
            
        except Exception as e:
            logger.error(f"智能体工具集成演示失败: {e}")
    
    async def run_all_demos(self):
        """运行所有演示"""
        logger.info("开始运行工具使用演示...")
        
        await self.demo_http_client()
        await self.demo_knowledge_base()
        await self.demo_sentiment_analyzer()
        await self.demo_text_processor()
        await self.demo_agent_with_tools()
        
        logger.info("所有演示完成！")


async def main():
    """主函数"""
    demo = ToolUsageDemo()
    
    try:
        await demo.initialize()
        await demo.run_all_demos()
        
    except Exception as e:
        logger.error(f"演示运行失败: {e}")
        return 1
    
    finally:
        # 清理资源
        if demo.agent:
            await demo.agent.cleanup()
    
    return 0


if __name__ == "__main__":
    exit_code = asyncio.run(main())
    sys.exit(exit_code)