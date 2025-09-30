#!/usr/bin/env python3
"""
模型客户端使用示例

演示如何使用 MultiAgent-Flow 的模型客户端功能。
"""

import asyncio
import os
import sys
from pathlib import Path

# 添加项目根目录到 Python 路径
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

from multiagent.models import ModelFactory, ModelResponse
from multiagent.config.model_config import ModelConfig, ModelProvider
from multiagent.utils.logger import get_logger

logger = get_logger(__name__)


async def test_model_factory():
    """测试模型工厂功能"""
    print("🔧 测试模型工厂功能")
    
    # 获取支持的提供商
    providers = ModelFactory.get_supported_providers()
    print(f"📋 支持的提供商: {providers}")
    
    # 获取注册表信息
    registry_info = ModelFactory.get_registry_info()
    print(f"📊 注册表信息: {registry_info}")
    
    return providers


async def test_openai_client():
    """测试 OpenAI 客户端"""
    print("\n🤖 测试 OpenAI 客户端")
    
    # 检查是否有 API Key
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        print("⚠️  未设置 OPENAI_API_KEY，跳过 OpenAI 测试")
        return
    
    try:
        # 创建配置
        config = ModelConfig(
            provider=ModelProvider.OPENAI,
            model_name="gpt-3.5-turbo",
            api_key=api_key,
            base_url="https://api.openai.com/v1",
            temperature=0.7,
            max_tokens=100
        )
        
        # 使用托管客户端
        async with ModelFactory.managed_client(config) as client:
            messages = [
                {"role": "user", "content": "请用一句话介绍人工智能"}
            ]
            
            print("📤 发送消息:", messages[0]["content"])
            response = await client.chat(messages)
            
            print("📥 收到响应:")
            print(f"  内容: {response.content}")
            print(f"  模型: {response.model}")
            print(f"  Token使用: {response.usage}")
            
    except Exception as e:
        print(f"❌ OpenAI 测试失败: {e}")


async def test_qianfan_client():
    """测试千帆客户端"""
    print("\n🤖 测试千帆客户端")
    
    # 检查是否有 API Keys
    access_key = os.getenv("QIANFAN_ACCESS_KEY")
    secret_key = os.getenv("QIANFAN_SECRET_KEY")
    
    if not (access_key and secret_key):
        print("⚠️  未设置千帆 API Keys，跳过千帆测试")
        return
    
    try:
        # 创建配置
        config = ModelConfig(
            provider=ModelProvider.BAIDU,
            model_name="ERNIE-Bot-turbo",
            api_key=access_key,
            api_secret=secret_key,
            temperature=0.7,
            max_tokens=100
        )
        
        # 使用托管客户端
        async with ModelFactory.managed_client(config) as client:
            messages = [
                {"role": "user", "content": "请用一句话介绍百度文心一言"}
            ]
            
            print("📤 发送消息:", messages[0]["content"])
            response = await client.chat(messages)
            
            print("📥 收到响应:")
            print(f"  内容: {response.content}")
            print(f"  模型: {response.model}")
            print(f"  Token使用: {response.usage}")
            
    except Exception as e:
        print(f"❌ 千帆测试失败: {e}")


async def test_error_handling():
    """测试错误处理"""
    print("\n🛡️  测试错误处理")
    
    try:
        # 测试不支持的提供商
        config = ModelConfig(
            provider="unsupported_provider",
            model_name="test-model",
            api_key="test-key",
            base_url="http://test.com"
        )
        
        ModelFactory.create_client(config)
        
    except Exception as e:
        print(f"✅ 成功捕获异常: {type(e).__name__}: {e}")


async def test_streaming():
    """测试流式响应（模拟）"""
    print("\n🌊 测试流式响应")
    
    # 创建一个模拟的流式客户端
    class MockStreamClient:
        def __init__(self, config):
            self.config = config
        
        async def chat_stream(self, messages, **kwargs):
            """模拟流式响应"""
            chunks = ["人工", "智能", "是", "计算机", "科学", "的", "一个", "分支"]
            for i, chunk in enumerate(chunks):
                await asyncio.sleep(0.1)  # 模拟网络延迟
                yield ModelResponse(
                    content=chunk,
                    usage={"prompt_tokens": 10, "completion_tokens": i+1, "total_tokens": 10+i+1},
                    model=self.config.model_name,
                    finish_reason="stop" if i == len(chunks)-1 else None
                )
    
    # 临时注册模拟客户端
    ModelFactory.register_client("mock_stream", MockStreamClient)
    
    try:
        config = ModelConfig(
            provider="mock_stream",
            model_name="mock-streaming-model",
            api_key="test-key",
            base_url="http://test.com"
        )
        
        client = ModelFactory.create_client(config)
        messages = [{"role": "user", "content": "什么是人工智能？"}]
        
        print("📤 发送消息:", messages[0]["content"])
        print("📥 流式响应:")
        
        full_content = ""
        async for chunk in client.chat_stream(messages):
            full_content += chunk.content
            print(f"  📝 {chunk.content}", end="", flush=True)
        
        print(f"\n✅ 完整响应: {full_content}")
        
    finally:
        # 清理临时注册
        ModelFactory.unregister_client("mock_stream")


async def main():
    """主函数"""
    print("🚀 MultiAgent-Flow 模型客户端示例")
    print("=" * 50)
    
    try:
        # 测试模型工厂
        providers = await test_model_factory()
        
        # 测试具体的客户端
        if "openai" in providers:
            await test_openai_client()
        
        if any(p in providers for p in ["baidu", "qianfan"]):
            await test_qianfan_client()
        
        # 测试错误处理
        await test_error_handling()
        
        # 测试流式响应
        await test_streaming()
        
        print("\n✅ 所有测试完成！")
        
    except Exception as e:
        logger.error(f"示例运行失败: {e}")
        print(f"\n❌ 示例运行失败: {e}")


if __name__ == "__main__":
    # 设置环境变量以显示框架信息
    os.environ["MULTIAGENT_SHOW_INFO"] = "1"
    
    # 运行示例
    asyncio.run(main())