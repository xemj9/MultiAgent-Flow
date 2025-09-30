#!/usr/bin/env python3
"""
测试启动脚本的修复
"""

import asyncio
import sys
from pathlib import Path

# 添加项目根目录到Python路径
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

async def test_agent_initialization():
    """测试Agent初始化"""
    print("🧪 测试Agent初始化...")
    
    try:
        from multiagent.config import AgentConfig
        from multiagent.agents import ChineseAgent
        from multiagent.models.factory import ModelFactory
        
        # 检查模型客户端注册状态
        print(f"已注册的模型提供商: {ModelFactory.get_supported_providers()}")
        
        # 创建配置
        config = AgentConfig(
            name="test_agent",
            description="测试智能体",
            model_provider="qianfan",
            model_name="ERNIE-Bot-turbo",
            temperature=0.7,
            max_tokens=1000,
            system_prompt="你是一个测试助手。"
        )
        
        # 验证配置
        config.validate()
        print("✅ 配置验证通过")
        
        # 创建Agent
        agent = ChineseAgent(name="test_agent", config=config)
        print("✅ Agent创建成功")
        
        # 构建Agent
        await agent.build()
        print("✅ Agent构建成功")
        
        # 测试简单对话
        response = await agent.process("你好，请介绍一下自己。")
        print(f"✅ 对话测试成功: {response.get('response', '无响应')[:100]}...")
        
        # 清理资源
        await agent.cleanup()
        print("✅ 资源清理完成")
        
        return True
        
    except Exception as e:
        print(f"❌ 测试失败: {e}")
        import traceback
        traceback.print_exc()
        return False

async def test_config_loading():
    """测试配置加载"""
    print("\n🧪 测试配置加载...")
    
    try:
        from multiagent.config import load_config
        
        # 测试默认配置加载
        config = load_config()
        print(f"✅ 默认配置加载成功，包含 {len(config)} 个配置项")
        
        # 检查关键配置项
        required_keys = ["model_provider", "model_name", "temperature"]
        for key in required_keys:
            if key in config:
                print(f"  - {key}: {config[key]}")
            else:
                print(f"  ⚠️ 缺少配置项: {key}")
        
        return True
        
    except Exception as e:
        print(f"❌ 配置加载测试失败: {e}")
        import traceback
        traceback.print_exc()
        return False

async def test_model_factory():
    """测试模型工厂"""
    print("\n🧪 测试模型工厂...")
    
    try:
        from multiagent.models.factory import ModelFactory
        from multiagent.config import ModelConfig, ModelProvider
        
        # 检查支持的提供商
        providers = ModelFactory.get_supported_providers()
        print(f"✅ 支持的提供商: {providers}")
        
        # 检查注册表信息
        registry_info = ModelFactory.get_registry_info()
        for provider, client_class in registry_info.items():
            print(f"  - {provider}: {client_class}")
        
        # 测试客户端创建（如果有可用的提供商）
        if providers:
            test_provider = providers[0]
            print(f"测试创建 {test_provider} 客户端...")
            
            try:
                model_config = ModelConfig(
                    provider=ModelProvider(test_provider),
                    model_name="test-model",
                    temperature=0.7
                )
                
                client = ModelFactory.create_client(model_config)
                print(f"✅ {test_provider} 客户端创建成功: {type(client).__name__}")
                
                # 清理客户端
                if hasattr(client, 'close'):
                    await client.close()
                
            except Exception as e:
                print(f"⚠️ 创建 {test_provider} 客户端失败: {e}")
        
        return True
        
    except Exception as e:
        print(f"❌ 模型工厂测试失败: {e}")
        import traceback
        traceback.print_exc()
        return False

async def main():
    """主测试函数"""
    print("🚀 开始测试MultiAgent-Flow启动脚本修复...")
    
    tests = [
        ("配置加载", test_config_loading),
        ("模型工厂", test_model_factory),
        ("Agent初始化", test_agent_initialization)
    ]
    
    results = []
    
    for test_name, test_func in tests:
        print(f"\n{'='*50}")
        print(f"测试: {test_name}")
        print('='*50)
        
        try:
            result = await test_func()
            results.append((test_name, result))
        except Exception as e:
            print(f"❌ 测试 {test_name} 出现异常: {e}")
            results.append((test_name, False))
    
    # 输出测试结果摘要
    print(f"\n{'='*50}")
    print("测试结果摘要")
    print('='*50)
    
    passed = 0
    total = len(results)
    
    for test_name, result in results:
        status = "✅ 通过" if result else "❌ 失败"
        print(f"{test_name}: {status}")
        if result:
            passed += 1
    
    print(f"\n总计: {passed}/{total} 个测试通过")
    
    if passed == total:
        print("🎉 所有测试通过！启动脚本修复成功。")
        return 0
    else:
        print("⚠️ 部分测试失败，需要进一步检查。")
        return 1

if __name__ == "__main__":
    exit_code = asyncio.run(main())
    sys.exit(exit_code)