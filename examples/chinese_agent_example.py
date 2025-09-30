"""
ChineseAgent 使用示例

展示如何配置和使用集成了AI模型的中文智能体。
"""

import asyncio
import os
from multiagent.agents.chinese_agent import ChineseAgent
from multiagent.config.agent_config import AgentConfig


async def main():
    """主函数"""
    
    # 配置中文智能体
    config = AgentConfig(
        name="chinese_assistant",
        description="中文智能助手",
        
        # 模型配置
        model_provider="openai",  # 可选: openai, deepseek, baidu_qianfan
        model_name="gpt-3.5-turbo",
        temperature=0.7,
        max_tokens=2000,
        timeout=30,
        
        # 系统提示
        system_prompt="你是一个专业的中文AI助手，擅长理解和回答各种中文问题。",
        
        # 工具配置
        enabled_tools=["text_processing", "sentiment_analysis"],
        
        # 行为配置
        max_retries=3,
        retry_delay=1.0,
        enable_memory=True,
        memory_size=100,
        
        # 性能配置
        enable_cache=True,
        cache_ttl=3600,
        
        # 日志配置
        log_level="INFO",
        log_conversations=True
    )
    
    # 创建智能体实例
    agent = ChineseAgent("chinese_assistant", config)
    
    try:
        # 构建智能体
        await agent.build()
        
        # 测试基本对话
        print("=== 基本对话测试 ===")
        response = await agent.process(
            message="你好，请介绍一下你自己。",
            context={"domain": "general"}
        )
        print(f"用户: 你好，请介绍一下你自己。")
        print(f"助手: {response['response']}")
        print(f"元数据: {response['metadata']}")
        print()
        
        # 测试带上下文的对话
        print("=== 上下文对话测试 ===")
        context_with_history = {
            "domain": "technology",
            "history": [
                {"role": "user", "content": "什么是人工智能？"},
                {"role": "assistant", "content": "人工智能（AI）是计算机科学的一个分支，致力于创建能够执行通常需要人类智能的任务的系统。"}
            ],
            "user_preferences": {
                "formality": "专业"
            }
        }
        
        response = await agent.process(
            message="AI在医疗领域有哪些应用？",
            context=context_with_history
        )
        print(f"用户: AI在医疗领域有哪些应用？")
        print(f"助手: {response['response']}")
        print(f"Token使用: {response['metadata'].get('tokens_used', {})}")
        print()
        
        # 测试错误处理
        print("=== 错误处理测试 ===")
        response = await agent.process(
            message="",  # 空消息
            context={}
        )
        print(f"用户: (空消息)")
        print(f"助手: {response['response']}")
        print()
        
        # 获取智能体能力
        print("=== 智能体能力 ===")
        capabilities = agent.get_capabilities()
        print(f"支持的能力: {capabilities}")
        
    except Exception as e:
        print(f"运行出错: {e}")
        
    finally:
        # 清理资源
        await agent.cleanup()
        print("资源清理完成")


if __name__ == "__main__":
    # 设置环境变量（示例）
    # os.environ["OPENAI_API_KEY"] = "your-api-key-here"
    
    asyncio.run(main())