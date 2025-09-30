#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
简单聊天示例
演示如何使用 MultiAgent-Flow 创建一个基础的中文聊天机器人
"""

import os
import sys
import asyncio
from pathlib import Path

# 添加项目根目录到Python路径
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

from multiagent import ChineseAgent
from multiagent.config import AgentConfig
from multiagent.utils.logger import get_logger

# 设置日志
logger = get_logger(__name__)

def load_environment():
    """加载环境变量"""
    from dotenv import load_dotenv
    
    # 加载.env文件
    env_path = project_root / ".env"
    if env_path.exists():
        load_dotenv(env_path)
        logger.info("已加载环境配置文件")
    else:
        logger.warning("未找到.env文件，请确保已配置API密钥")

def create_simple_agent():
    """创建简单的中文智能体"""
    
    # 基础配置
    config = AgentConfig(
        name="simple_chat_agent",
        model="ERNIE-Bot-turbo",  # 使用百度文心一言
        temperature=0.7,
        max_tokens=2000,
        stream=False,
        system_prompt="""你是一个友好、有用的中文AI助手。你的特点：
1. 用简洁、清晰的中文回答问题
2. 保持礼貌和专业的语调
3. 如果不确定答案，会诚实地说不知道
4. 能够理解中文的语境和文化背景
5. 乐于帮助用户解决问题"""
    )
    
    # 创建智能体
    agent = ChineseAgent(config=config)
    logger.info(f"创建智能体成功: {agent.name}")
    
    return agent

def interactive_chat(agent):
    """交互式聊天"""
    print("\n" + "="*50)
    print("🤖 MultiAgent-Flow 简单聊天示例")
    print("="*50)
    print("输入 'quit', 'exit' 或 '退出' 来结束对话")
    print("输入 'clear' 或 '清空' 来清空对话历史")
    print("输入 'help' 或 '帮助' 来查看帮助信息")
    print("-"*50)
    
    conversation_history = []
    
    while True:
        try:
            # 获取用户输入
            user_input = input("\n👤 您: ").strip()
            
            # 检查退出命令
            if user_input.lower() in ['quit', 'exit', '退出', 'q']:
                print("\n👋 再见！感谢使用 MultiAgent-Flow！")
                break
            
            # 检查清空命令
            if user_input.lower() in ['clear', '清空', 'c']:
                conversation_history.clear()
                agent.clear_history()
                print("\n🧹 对话历史已清空")
                continue
            
            # 检查帮助命令
            if user_input.lower() in ['help', '帮助', 'h']:
                show_help()
                continue
            
            # 检查空输入
            if not user_input:
                print("⚠️  请输入有效的消息")
                continue
            
            # 发送消息给智能体
            print("\n🤖 AI助手正在思考...")
            
            try:
                response = agent.chat(user_input)
                
                # 显示回复
                print(f"\n🤖 AI助手: {response.content}")
                
                # 记录对话历史
                conversation_history.append({
                    "user": user_input,
                    "assistant": response.content,
                    "timestamp": response.timestamp
                })
                
                # 显示统计信息
                if hasattr(response, 'usage'):
                    print(f"\n📊 使用统计: {response.usage}")
                
            except Exception as e:
                logger.error(f"智能体响应错误: {e}")
                print(f"\n❌ 抱歉，处理您的消息时出现错误: {e}")
                print("请检查网络连接和API配置")
        
        except KeyboardInterrupt:
            print("\n\n👋 检测到中断信号，正在退出...")
            break
        except Exception as e:
            logger.error(f"交互过程中出现错误: {e}")
            print(f"\n❌ 出现意外错误: {e}")

def show_help():
    """显示帮助信息"""
    help_text = """
📖 帮助信息:

🎯 基本命令:
  - quit/exit/退出/q: 退出程序
  - clear/清空/c: 清空对话历史
  - help/帮助/h: 显示此帮助信息

💡 使用技巧:
  - 可以进行多轮对话，AI会记住上下文
  - 支持中文自然语言交流
  - 可以询问各种问题，如知识问答、创作、分析等

🔧 配置说明:
  - 确保已在.env文件中配置API密钥
  - 可以修改config参数调整AI行为
  - 查看日志文件了解详细运行信息

📚 更多示例:
  - examples/basic_usage/tool_usage.py: 工具使用示例
  - examples/customer_service/: 客服场景示例
  - examples/education/: 教育场景示例
"""
    print(help_text)

async def async_chat_example(agent):
    """异步聊天示例"""
    print("\n🚀 异步聊天示例")
    print("-" * 30)
    
    messages = [
        "你好，请介绍一下自己",
        "你能帮我做什么？",
        "请用一句话总结人工智能的发展趋势"
    ]
    
    for i, message in enumerate(messages, 1):
        print(f"\n📤 消息 {i}: {message}")
        
        try:
            # 异步发送消息
            response = await agent.async_chat(message)
            print(f"📥 回复 {i}: {response.content}")
            
        except Exception as e:
            logger.error(f"异步聊天错误: {e}")
            print(f"❌ 错误: {e}")

def batch_chat_example(agent):
    """批量聊天示例"""
    print("\n📦 批量聊天示例")
    print("-" * 30)
    
    questions = [
        "什么是机器学习？",
        "Python有哪些优势？",
        "如何学习人工智能？",
        "中文自然语言处理的挑战是什么？"
    ]
    
    responses = []
    
    for i, question in enumerate(questions, 1):
        print(f"\n处理问题 {i}/{len(questions)}: {question}")
        
        try:
            response = agent.chat(question)
            responses.append({
                "question": question,
                "answer": response.content,
                "timestamp": response.timestamp
            })
            print(f"✅ 完成")
            
        except Exception as e:
            logger.error(f"批量处理错误: {e}")
            print(f"❌ 错误: {e}")
    
    # 显示结果摘要
    print(f"\n📋 批量处理完成，共处理 {len(responses)} 个问题")
    for i, resp in enumerate(responses, 1):
        print(f"{i}. {resp['question'][:30]}...")

def main():
    """主函数"""
    try:
        # 加载环境配置
        load_environment()
        
        # 创建智能体
        agent = create_simple_agent()
        
        # 检查命令行参数
        if len(sys.argv) > 1:
            mode = sys.argv[1].lower()
            
            if mode == "interactive":
                # 交互模式
                interactive_chat(agent)
            elif mode == "async":
                # 异步模式
                asyncio.run(async_chat_example(agent))
            elif mode == "batch":
                # 批量模式
                batch_chat_example(agent)
            else:
                print(f"❌ 未知模式: {mode}")
                print("支持的模式: interactive, async, batch")
                return
        else:
            # 默认交互模式
            interactive_chat(agent)
    
    except KeyboardInterrupt:
        print("\n👋 程序被用户中断")
    except Exception as e:
        logger.error(f"程序运行错误: {e}")
        print(f"❌ 程序运行出错: {e}")
        print("请检查配置和日志文件")

if __name__ == "__main__":
    main()