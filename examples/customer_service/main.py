#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
客户服务智能体示例
演示如何使用 MultiAgent-Flow 构建专业的客服机器人系统
"""

import os
import sys
import json
import asyncio
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional

# 添加项目根目录到Python路径
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

from multiagent.agents import CustomerServiceAgent
from multiagent.config import AgentConfig
from multiagent.tools import KnowledgeBase, SentimentAnalyzer, TextProcessor
from multiagent.utils.logger import get_logger

logger = get_logger(__name__)

class CustomerServiceBot:
    """客户服务机器人"""
    
    def __init__(self, config_path: Optional[str] = None):
        """初始化客服机器人"""
        self.config_path = config_path or "examples/customer_service/config.yaml"
        self.agent = None
        self.knowledge_base = None
        self.sentiment_analyzer = None
        self.text_processor = None
        self.conversation_history = []
        
        # 客服统计信息
        self.stats = {
            "total_conversations": 0,
            "resolved_issues": 0,
            "escalated_issues": 0,
            "average_satisfaction": 0.0,
            "common_issues": {}
        }
    
    def initialize(self):
        """初始化客服系统"""
        logger.info("初始化客服系统...")
        
        try:
            # 创建智能体配置
            config = AgentConfig(
                name="customer_service_agent",
                model="ERNIE-Bot-turbo",
                temperature=0.2,  # 客服需要稳定、一致的回答
                max_tokens=2000,
                system_prompt=self._get_system_prompt(),
                tools=["knowledge_base", "sentiment_analyzer", "text_processor"]
            )
            
            # 创建客服智能体
            self.agent = CustomerServiceAgent(config=config)
            
            # 初始化工具
            self._initialize_tools()
            
            # 加载知识库
            self._load_knowledge_base()
            
            logger.info("客服系统初始化完成")
            
        except Exception as e:
            logger.error(f"客服系统初始化失败: {e}")
            raise
    
    def _get_system_prompt(self) -> str:
        """获取客服系统提示"""
        return """你是一个专业的客户服务AI助手，名叫小智。你的职责是：

🎯 服务目标：
1. 提供友好、专业、高效的客户服务
2. 准确理解客户问题并提供有效解决方案
3. 保持耐心和同理心，即使面对困难客户
4. 遵循公司政策和服务标准

💬 沟通风格：
1. 使用礼貌、温和的语调
2. 主动倾听，准确理解客户需求
3. 提供清晰、具体的解决步骤
4. 适时表达关心和理解

🔧 处理原则：
1. 优先使用知识库中的标准答案
2. 对于复杂问题，提供分步骤的解决方案
3. 无法解决时，及时转接人工客服
4. 记录客户反馈，持续改进服务质量

📋 服务范围：
- 产品咨询和使用指导
- 订单查询和处理
- 退换货政策说明
- 技术支持和故障排除
- 投诉处理和建议收集"""
    
    def _initialize_tools(self):
        """初始化工具"""
        try:
            # 知识库工具
            self.knowledge_base = KnowledgeBase(
                data_path="data/knowledge",
                index_type="simple"
            )
            
            # 情感分析工具
            self.sentiment_analyzer = SentimentAnalyzer(
                lexicon_path="data/lexicons"
            )
            
            # 文本处理工具
            self.text_processor = TextProcessor(
                jieba_dict="data/dicts/chinese_dict.txt"
            )
            
            # 将工具添加到智能体
            self.agent.add_tool(self.knowledge_base)
            self.agent.add_tool(self.sentiment_analyzer)
            self.agent.add_tool(self.text_processor)
            
            logger.info("工具初始化完成")
            
        except Exception as e:
            logger.error(f"工具初始化失败: {e}")
            raise
    
    def _load_knowledge_base(self):
        """加载知识库"""
        try:
            # 加载FAQ数据
            faq_path = project_root / "data/knowledge/faq.json"
            if faq_path.exists():
                with open(faq_path, 'r', encoding='utf-8') as f:
                    faq_data = json.load(f)
                self.knowledge_base.load_data(faq_data)
                logger.info(f"加载FAQ数据: {len(faq_data)} 条")
            
            # 加载政策数据
            policy_path = project_root / "data/knowledge/policies.json"
            if policy_path.exists():
                with open(policy_path, 'r', encoding='utf-8') as f:
                    policy_data = json.load(f)
                self.knowledge_base.load_data(policy_data)
                logger.info(f"加载政策数据: {len(policy_data)} 条")
                
        except Exception as e:
            logger.error(f"知识库加载失败: {e}")
    
    async def handle_customer_inquiry(self, customer_message: str, customer_id: str = None) -> Dict:
        """处理客户咨询"""
        try:
            # 记录开始时间
            start_time = datetime.now()
            
            # 分析客户情感
            sentiment = self.sentiment_analyzer.analyze(customer_message)
            
            # 提取关键词
            keywords = self.text_processor.extract_keywords(customer_message)
            
            # 搜索知识库
            kb_results = self.knowledge_base.search(customer_message, top_k=3)
            
            # 构建上下文
            context = {
                "customer_message": customer_message,
                "sentiment": sentiment,
                "keywords": keywords,
                "knowledge_base_results": kb_results,
                "customer_id": customer_id
            }
            
            # 生成回复
            response = await self.agent.async_handle_inquiry(
                message=customer_message,
                context=context
            )
            
            # 计算处理时间
            processing_time = (datetime.now() - start_time).total_seconds()
            
            # 构建结果
            result = {
                "response": response.content,
                "sentiment": sentiment,
                "keywords": keywords,
                "processing_time": processing_time,
                "timestamp": datetime.now().isoformat(),
                "customer_id": customer_id,
                "confidence": getattr(response, 'confidence', 0.8),
                "escalation_needed": self._should_escalate(sentiment, response)
            }
            
            # 记录对话
            self._record_conversation(customer_message, result)
            
            # 更新统计
            self._update_stats(result)
            
            return result
            
        except Exception as e:
            logger.error(f"处理客户咨询失败: {e}")
            return {
                "response": "抱歉，系统暂时出现问题，请稍后再试或联系人工客服。",
                "error": str(e),
                "timestamp": datetime.now().isoformat()
            }
    
    def _should_escalate(self, sentiment: Dict, response) -> bool:
        """判断是否需要升级到人工客服"""
        # 情感分数过低
        if sentiment.get('score', 0) < -0.5:
            return True
        
        # 包含升级关键词
        escalation_keywords = ["人工客服", "转人工", "投诉", "不满意"]
        response_text = response.get('content', '')
        if any(keyword in response_text for keyword in escalation_keywords):
            return True
        
        # 对话轮次过多
        if len(self.conversation_history) > 8:
            return True
        
        return False
    
    def _record_conversation(self, customer_message: str, result: Dict):
        """记录对话历史"""
        self.conversation_history.append({
            "timestamp": datetime.now().isoformat(),
            "customer": customer_message,
            "agent": result.get('response', ''),
            "sentiment": result.get('sentiment', {}),
            "processing_time": result.get('processing_time', 0)
        })
        
        # 保持最近20条对话
        if len(self.conversation_history) > 20:
            self.conversation_history = self.conversation_history[-20:]
    
    def _update_stats(self, result: Dict):
        """更新统计信息"""
        self.stats["total_conversations"] += 1
        
        # 更新解决率
        if not result.get('escalation_needed', False):
            self.stats["resolved_issues"] += 1
        else:
            self.stats["escalated_issues"] += 1
        
        # 更新常见问题统计
        keywords = result.get('keywords', [])
        for keyword in keywords:
            self.stats["common_issues"][keyword] = self.stats["common_issues"].get(keyword, 0) + 1
    
    def get_stats(self) -> Dict:
        """获取统计信息"""
        total = self.stats["total_conversations"]
        if total == 0:
            return self.stats
        
        resolution_rate = (self.stats["resolved_issues"] / total) * 100
        escalation_rate = (self.stats["escalated_issues"] / total) * 100
        
        return {
            **self.stats,
            "resolution_rate": f"{resolution_rate:.1f}%",
            "escalation_rate": f"{escalation_rate:.1f}%",
            "top_issues": dict(sorted(
                self.stats["common_issues"].items(), 
                key=lambda x: x[1], 
                reverse=True
            )[:5])
        }
    
    def interactive_mode(self):
        """交互式客服模式"""
        print("\n🤖 智能客服系统已启动")
        print("输入 'quit' 退出，'stats' 查看统计，'help' 查看帮助\n")
        
        while True:
            try:
                user_input = input("👤 客户: ").strip()
                
                if user_input.lower() == 'quit':
                    print("👋 感谢使用智能客服系统，再见！")
                    break
                elif user_input.lower() == 'stats':
                    self._show_stats()
                    continue
                elif user_input.lower() == 'help':
                    self._show_help()
                    continue
                elif not user_input:
                    continue
                
                # 处理客户咨询
                print("🤖 正在处理您的问题...")
                result = asyncio.run(self.handle_customer_inquiry(user_input))
                
                print(f"🤖 客服: {result['response']}")
                
                # 显示情感分析结果（调试模式）
                sentiment = result.get('sentiment', {})
                if sentiment:
                    print(f"   [情感: {sentiment.get('label', 'unknown')} ({sentiment.get('score', 0):.2f})]")
                
                # 检查是否需要升级
                if result.get('escalation_needed', False):
                    print("⚠️  系统建议转接人工客服")
                
                print()
                
            except KeyboardInterrupt:
                print("\n👋 系统已退出")
                break
            except Exception as e:
                print(f"❌ 系统错误: {e}")
    
    def _show_stats(self):
        """显示统计信息"""
        stats = self.get_stats()
        print("\n📊 客服系统统计:")
        print(f"总对话数: {stats['total_conversations']}")
        print(f"解决率: {stats.get('resolution_rate', '0%')}")
        print(f"升级率: {stats.get('escalation_rate', '0%')}")
        
        if stats.get('top_issues'):
            print("\n🔥 热门问题:")
            for issue, count in stats['top_issues'].items():
                print(f"  - {issue}: {count}次")
        print()
    
    def _show_help(self):
        """显示帮助信息"""
        print("\n📖 使用帮助:")
        print("• 直接输入问题进行咨询")
        print("• 输入 'stats' 查看系统统计")
        print("• 输入 'quit' 退出系统")
        print("• 支持的咨询类型:")
        print("  - 产品咨询和使用指导")
        print("  - 订单查询和处理")
        print("  - 退换货政策说明")
        print("  - 技术支持和故障排除")
        print("  - 投诉处理和建议收集")
        print()

def main():
    """主函数"""
    try:
        # 创建客服机器人
        bot = CustomerServiceBot()
        bot.initialize()
        
        print("客服系统初始化完成！")
        
        # 运行测试
        if len(sys.argv) > 1 and sys.argv[1] == "test":
            test_customer_service(bot)
        else:
            # 交互模式
            bot.interactive_mode()
            
    except Exception as e:
        logger.error(f"系统启动失败: {e}")
        print(f"❌ 系统启动失败: {e}")

def test_customer_service(bot):
    """测试客服功能"""
    test_queries = [
        "你好，我想了解一下你们的产品",
        "我的订单什么时候能到？",
        "产品有问题，我要退货",
        "我对服务很不满意，要投诉",
        "忘记密码了，怎么重置？"
    ]
    
    print("\n🧪 开始测试客服功能...\n")
    
    for i, query in enumerate(test_queries, 1):
        print(f"测试 {i}: {query}")
        result = asyncio.run(bot.handle_customer_inquiry(query, f"test_customer_{i}"))
        print(f"回复: {result['response']}")
        print(f"情感: {result['sentiment']['label']} ({result['sentiment']['score']:.2f})")
        print(f"处理时间: {result['processing_time']:.2f}s")
        print("-" * 50)
    
    # 显示统计
    bot._show_stats()

if __name__ == "__main__":
    main()