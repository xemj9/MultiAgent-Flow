#!/usr/bin/env python3
"""
交互式演示
展示 MultiAgent-Flow 的交互式功能和用户界面
"""

import asyncio
import json
import os
import sys
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Any, Optional

# 添加项目根目录到 Python 路径
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

from multiagent.agents.chinese_agent import ChineseAgent
from multiagent.agents.customer_service_agent import CustomerServiceAgent
from multiagent.agents.business_agent import BusinessAgent
from multiagent.agents.education_agent import EducationAgent
from multiagent.tools.knowledge_base import KnowledgeBase
from multiagent.tools.sentiment_analyzer import SentimentAnalyzer
from multiagent.config.settings import Settings
from multiagent.utils.logger import get_logger

logger = get_logger(__name__)


class InteractiveDemo:
    """交互式演示系统"""
    
    def __init__(self):
        """初始化演示系统"""
        self.settings = Settings()
        self.agents = {}
        self.current_agent = None
        self.conversation_history = []
        self.session_stats = {
            "start_time": datetime.now(),
            "messages_count": 0,
            "agents_used": set(),
            "features_used": set()
        }
        
    async def initialize(self):
        """初始化演示系统"""
        try:
            print("正在初始化 MultiAgent-Flow 交互式演示...")
            
            # 初始化各种智能体
            await self._initialize_agents()
            
            # 设置默认智能体
            self.current_agent = self.agents["chinese"]
            
            print("初始化完成！")
            logger.info("交互式演示系统初始化完成")
            
        except Exception as e:
            logger.error(f"演示系统初始化失败: {e}")
            raise
    
    async def _initialize_agents(self):
        """初始化各种智能体"""
        # 中文智能体
        self.agents["chinese"] = ChineseAgent(
            name="中文助手",
            description="通用中文对话智能体",
            config=self.settings.get_agent_config("chinese_agent")
        )
        
        # 客服智能体
        self.agents["customer_service"] = CustomerServiceAgent(
            name="智能客服",
            description="专业客户服务智能体",
            config=self.settings.get_agent_config("customer_service")
        )
        
        # 商业分析智能体
        self.agents["business"] = BusinessAgent(
            name="商业分析师",
            description="专业商业分析智能体",
            config=self.settings.get_agent_config("business_agent")
        )
        
        # 教育智能体
        self.agents["education"] = EducationAgent(
            name="智能教师",
            description="个性化教育智能体",
            config=self.settings.get_agent_config("education_agent")
        )
        
        # 为所有智能体添加工具
        knowledge_base = KnowledgeBase(
            config=self.settings.get_tool_config("knowledge_base")
        )
        sentiment_analyzer = SentimentAnalyzer(
            config=self.settings.get_tool_config("sentiment_analyzer")
        )
        
        for agent in self.agents.values():
            agent.register_tool("knowledge_base", knowledge_base)
            agent.register_tool("sentiment_analyzer", sentiment_analyzer)
    
    def show_welcome(self):
        """显示欢迎信息"""
        print("\n" + "=" * 60)
        print("🤖 欢迎使用 MultiAgent-Flow 交互式演示系统！")
        print("=" * 60)
        print()
        print("本演示系统展示了以下功能：")
        print("• 多种专业智能体（中文助手、客服、商业分析、教育）")
        print("• 智能工具集成（知识库、情感分析等）")
        print("• 对话历史管理")
        print("• 实时性能监控")
        print("• 多模态交互支持")
        print()
        print("输入 'help' 查看所有可用命令")
        print("输入 'quit' 退出演示")
        print("=" * 60)
    
    def show_help(self):
        """显示帮助信息"""
        print("\n📖 可用命令：")
        print("-" * 40)
        print("🤖 智能体管理：")
        print("  agents          - 查看所有可用智能体")
        print("  switch <name>   - 切换到指定智能体")
        print("  current         - 查看当前智能体信息")
        print()
        print("💬 对话功能：")
        print("  chat <message>  - 与当前智能体对话")
        print("  history         - 查看对话历史")
        print("  clear           - 清空对话历史")
        print()
        print("🔧 工具功能：")
        print("  analyze <text>  - 情感分析")
        print("  search <query>  - 知识库搜索")
        print("  tools           - 查看可用工具")
        print()
        print("📊 系统功能：")
        print("  stats           - 查看会话统计")
        print("  export          - 导出对话记录")
        print("  demo            - 运行功能演示")
        print("  help            - 显示此帮助")
        print("  quit            - 退出系统")
        print("-" * 40)
    
    def show_agents(self):
        """显示所有智能体"""
        print("\n🤖 可用智能体：")
        print("-" * 40)
        for key, agent in self.agents.items():
            status = "✅ 当前" if agent == self.current_agent else "⚪"
            print(f"  {status} {key:<15} - {agent.name} ({agent.description})")
        print("-" * 40)
    
    async def switch_agent(self, agent_name: str):
        """切换智能体"""
        if agent_name in self.agents:
            self.current_agent = self.agents[agent_name]
            self.session_stats["agents_used"].add(agent_name)
            print(f"✅ 已切换到智能体: {self.current_agent.name}")
            logger.info(f"切换到智能体: {agent_name}")
        else:
            print(f"❌ 未找到智能体: {agent_name}")
            print("可用智能体:", list(self.agents.keys()))
    
    def show_current_agent(self):
        """显示当前智能体信息"""
        if self.current_agent:
            print(f"\n🤖 当前智能体: {self.current_agent.name}")
            print(f"📝 描述: {self.current_agent.description}")
            print(f"🔧 已注册工具: {len(self.current_agent.tools) if hasattr(self.current_agent, 'tools') else 0} 个")
        else:
            print("❌ 没有选择智能体")
    
    async def chat_with_agent(self, message: str):
        """与智能体对话"""
        if not self.current_agent:
            print("❌ 请先选择一个智能体")
            return
        
        try:
            print(f"\n👤 您: {message}")
            print("🤖 正在思考...")
            
            # 记录对话开始时间
            start_time = datetime.now()
            
            # 处理消息
            response = await self.current_agent.process_message(message)
            
            # 计算响应时间
            response_time = (datetime.now() - start_time).total_seconds()
            
            print(f"🤖 {self.current_agent.name}: {response}")
            print(f"⏱️ 响应时间: {response_time:.2f}秒")
            
            # 记录对话历史
            self.conversation_history.append({
                "timestamp": start_time.isoformat(),
                "agent": self.current_agent.name,
                "user_message": message,
                "agent_response": response,
                "response_time": response_time
            })
            
            # 更新统计
            self.session_stats["messages_count"] += 1
            self.session_stats["features_used"].add("chat")
            
        except Exception as e:
            logger.error(f"对话处理失败: {e}")
            print(f"❌ 对话处理失败: {e}")
    
    async def analyze_sentiment(self, text: str):
        """情感分析"""
        try:
            print(f"\n📊 正在分析文本情感: {text[:50]}...")
            
            # 使用情感分析工具
            if hasattr(self.current_agent, 'tools') and 'sentiment_analyzer' in self.current_agent.tools:
                result = await self.current_agent.tools['sentiment_analyzer'].analyze(text)
                
                print("📊 情感分析结果:")
                print(f"  情感倾向: {result.get('sentiment', 'unknown')}")
                print(f"  置信度: {result.get('confidence', 0):.2f}")
                if 'details' in result:
                    print(f"  详细信息: {result['details']}")
                
                self.session_stats["features_used"].add("sentiment_analysis")
            else:
                print("❌ 当前智能体没有情感分析工具")
                
        except Exception as e:
            logger.error(f"情感分析失败: {e}")
            print(f"❌ 情感分析失败: {e}")
    
    async def search_knowledge(self, query: str):
        """搜索知识库"""
        try:
            print(f"\n🔍 正在搜索: {query}")
            
            # 使用知识库工具
            if hasattr(self.current_agent, 'tools') and 'knowledge_base' in self.current_agent.tools:
                results = await self.current_agent.tools['knowledge_base'].search(query, top_k=3)
                
                print(f"🔍 搜索结果 ({len(results)} 条):")
                for i, result in enumerate(results, 1):
                    print(f"  {i}. {result.get('title', 'N/A')}")
                    print(f"     {result.get('content', '')[:100]}...")
                    print()
                
                self.session_stats["features_used"].add("knowledge_search")
            else:
                print("❌ 当前智能体没有知识库工具")
                
        except Exception as e:
            logger.error(f"知识库搜索失败: {e}")
            print(f"❌ 知识库搜索失败: {e}")
    
    def show_tools(self):
        """显示可用工具"""
        print("\n🔧 可用工具:")
        print("-" * 30)
        if hasattr(self.current_agent, 'tools'):
            for tool_name in self.current_agent.tools:
                print(f"  ✅ {tool_name}")
        else:
            print("  ❌ 当前智能体没有注册工具")
        print("-" * 30)
    
    def show_history(self):
        """显示对话历史"""
        print(f"\n📜 对话历史 ({len(self.conversation_history)} 条):")
        print("-" * 50)
        
        if not self.conversation_history:
            print("  暂无对话记录")
        else:
            for i, record in enumerate(self.conversation_history[-10:], 1):  # 显示最近10条
                timestamp = datetime.fromisoformat(record["timestamp"]).strftime("%H:%M:%S")
                print(f"  {i}. [{timestamp}] {record['agent']}")
                print(f"     👤: {record['user_message'][:50]}...")
                print(f"     🤖: {record['agent_response'][:50]}...")
                print(f"     ⏱️: {record['response_time']:.2f}s")
                print()
        print("-" * 50)
    
    def clear_history(self):
        """清空对话历史"""
        self.conversation_history.clear()
        print("✅ 对话历史已清空")
    
    def show_stats(self):
        """显示会话统计"""
        duration = datetime.now() - self.session_stats["start_time"]
        
        print("\n📊 会话统计:")
        print("-" * 30)
        print(f"  开始时间: {self.session_stats['start_time'].strftime('%Y-%m-%d %H:%M:%S')}")
        print(f"  会话时长: {duration}")
        print(f"  消息数量: {self.session_stats['messages_count']}")
        print(f"  使用智能体: {len(self.session_stats['agents_used'])}")
        print(f"  使用功能: {len(self.session_stats['features_used'])}")
        print(f"  智能体列表: {', '.join(self.session_stats['agents_used'])}")
        print(f"  功能列表: {', '.join(self.session_stats['features_used'])}")
        print("-" * 30)
    
    def export_conversation(self):
        """导出对话记录"""
        try:
            filename = f"conversation_export_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
            
            export_data = {
                "session_info": {
                    "start_time": self.session_stats["start_time"].isoformat(),
                    "export_time": datetime.now().isoformat(),
                    "messages_count": self.session_stats["messages_count"],
                    "agents_used": list(self.session_stats["agents_used"]),
                    "features_used": list(self.session_stats["features_used"])
                },
                "conversation_history": self.conversation_history
            }
            
            with open(filename, 'w', encoding='utf-8') as f:
                json.dump(export_data, f, ensure_ascii=False, indent=2)
            
            print(f"✅ 对话记录已导出到: {filename}")
            
        except Exception as e:
            logger.error(f"导出对话记录失败: {e}")
            print(f"❌ 导出失败: {e}")
    
    async def run_demo(self):
        """运行功能演示"""
        print("\n🎬 运行功能演示...")
        
        demo_messages = [
            "你好，请介绍一下你的功能",
            "请分析这句话的情感：我今天心情很好！",
            "请搜索关于人工智能的信息",
            "谢谢你的帮助"
        ]
        
        for message in demo_messages:
            print(f"\n🎭 演示消息: {message}")
            await self.chat_with_agent(message)
            await asyncio.sleep(1)  # 短暂延迟
        
        print("\n🎬 功能演示完成！")
    
    async def run(self):
        """运行交互式演示"""
        self.show_welcome()
        
        while True:
            try:
                user_input = input("\n💬 请输入命令 (输入 'help' 查看帮助): ").strip()
                
                if not user_input:
                    continue
                
                # 解析命令
                parts = user_input.split(' ', 1)
                command = parts[0].lower()
                args = parts[1] if len(parts) > 1 else ""
                
                # 处理命令
                if command == "quit":
                    break
                elif command == "help":
                    self.show_help()
                elif command == "agents":
                    self.show_agents()
                elif command == "switch":
                    if args:
                        await self.switch_agent(args)
                    else:
                        print("❌ 请指定智能体名称")
                elif command == "current":
                    self.show_current_agent()
                elif command == "chat":
                    if args:
                        await self.chat_with_agent(args)
                    else:
                        print("❌ 请输入要发送的消息")
                elif command == "analyze":
                    if args:
                        await self.analyze_sentiment(args)
                    else:
                        print("❌ 请输入要分析的文本")
                elif command == "search":
                    if args:
                        await self.search_knowledge(args)
                    else:
                        print("❌ 请输入搜索关键词")
                elif command == "tools":
                    self.show_tools()
                elif command == "history":
                    self.show_history()
                elif command == "clear":
                    self.clear_history()
                elif command == "stats":
                    self.show_stats()
                elif command == "export":
                    self.export_conversation()
                elif command == "demo":
                    await self.run_demo()
                else:
                    # 如果不是命令，当作聊天消息处理
                    await self.chat_with_agent(user_input)
                
            except KeyboardInterrupt:
                break
            except Exception as e:
                logger.error(f"命令处理失败: {e}")
                print(f"❌ 命令处理失败: {e}")
        
        print("\n👋 感谢使用 MultiAgent-Flow 交互式演示！")
        self.show_stats()


async def main():
    """主函数"""
    # 加载环境变量
    from dotenv import load_dotenv
    load_dotenv()
    
    demo = InteractiveDemo()
    
    try:
        await demo.initialize()
        await demo.run()
        
    except KeyboardInterrupt:
        print("\n演示被用户中断")
    except Exception as e:
        logger.error(f"演示运行失败: {e}")
        sys.exit(1)


if __name__ == "__main__":
    asyncio.run(main())