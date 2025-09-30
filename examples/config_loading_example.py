"""
配置加载机制使用示例

展示如何使用智能配置加载功能。
"""

import os
import logging
from pathlib import Path

from multiagent.config import (
    load_config,
    load_agent_config,
    load_model_config,
    load_tool_config,
    get_config_manager,
    ConfigurationError
)

# 设置日志
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def basic_config_loading_example():
    """基础配置加载示例"""
    print("=== 基础配置加载示例 ===")
    
    try:
        # 基础配置加载
        settings = load_config("configs")
        config_manager = get_config_manager()
        
        # 获取配置值
        app_name = config_manager.get("app.name", "Unknown")
        server_port = config_manager.get("server.port", 8000)
        debug_mode = config_manager.get("app.debug", False)
        
        print(f"应用名称: {app_name}")
        print(f"服务器端口: {server_port}")
        print(f"调试模式: {debug_mode}")
        
    except ConfigurationError as e:
        logger.error(f"配置加载失败: {e}")


def environment_specific_loading_example():
    """环境特定配置加载示例"""
    print("\n=== 环境特定配置加载示例 ===")
    
    # 设置不同环境
    environments = ["development", "production", "staging"]
    
    for env in environments:
        print(f"\n--- {env.upper()} 环境 ---")
        
        try:
            # 设置环境变量
            os.environ["ENVIRONMENT"] = env
            
            # 加载环境特定配置
            settings = load_config("configs", environment=env)
            config_manager = get_config_manager()
            
            # 显示环境特定配置
            debug_mode = config_manager.get("app.debug", False)
            log_level = config_manager.get("app.log_level", "INFO")
            
            print(f"调试模式: {debug_mode}")
            print(f"日志级别: {log_level}")
            
        except ConfigurationError as e:
            logger.error(f"{env} 环境配置加载失败: {e}")


def agent_config_loading_example():
    """智能体配置加载示例"""
    print("\n=== 智能体配置加载示例 ===")
    
    agent_names = ["chinese_agent", "business_agent", "customer_service"]
    
    for agent_name in agent_names:
        try:
            # 加载智能体配置
            agent_config = load_agent_config(agent_name)
            
            print(f"\n--- {agent_name} ---")
            print(f"名称: {agent_config.name}")
            print(f"描述: {agent_config.description}")
            print(f"模型提供商: {agent_config.model_provider}")
            print(f"模型名称: {agent_config.model_name}")
            print(f"温度: {agent_config.temperature}")
            
        except FileNotFoundError:
            logger.warning(f"智能体配置文件不存在: {agent_name}")
        except Exception as e:
            logger.error(f"加载智能体配置失败 {agent_name}: {e}")


def model_config_loading_example():
    """模型配置加载示例"""
    print("\n=== 模型配置加载示例 ===")
    
    model_names = ["openai", "deepseek", "qianfan"]
    
    for model_name in model_names:
        try:
            # 加载模型配置
            model_config = load_model_config(model_name)
            
            print(f"\n--- {model_name} ---")
            print(f"名称: {model_config.name}")
            print(f"提供商: {model_config.provider}")
            print(f"API端点: {getattr(model_config, 'api_endpoint', 'N/A')}")
            
        except Exception as e:
            logger.error(f"加载模型配置失败 {model_name}: {e}")


def tool_config_loading_example():
    """工具配置加载示例"""
    print("\n=== 工具配置加载示例 ===")
    
    tool_names = ["text_processor", "sentiment_analyzer", "knowledge_base"]
    
    for tool_name in tool_names:
        try:
            # 加载工具配置
            tool_config = load_tool_config(tool_name)
            
            print(f"\n--- {tool_name} ---")
            print(f"名称: {tool_config.name}")
            print(f"描述: {tool_config.description}")
            print(f"启用状态: {tool_config.enabled}")
            
        except FileNotFoundError:
            logger.warning(f"工具配置文件不存在: {tool_name}")
        except Exception as e:
            logger.error(f"加载工具配置失败 {tool_name}: {e}")


def config_validation_example():
    """配置验证示例"""
    print("\n=== 配置验证示例 ===")
    
    try:
        # 启用配置验证
        settings = load_config("configs", validate_config=True)
        config_manager = get_config_manager()
        
        # 检查必需配置
        required_configs = [
            "app.name",
            "server.host",
            "server.port",
            "agent.default_model"
        ]
        
        print("配置验证结果:")
        for config_key in required_configs:
            value = config_manager.get(config_key)
            status = "✓" if value is not None else "✗"
            print(f"{status} {config_key}: {value}")
        
    except ConfigurationError as e:
        logger.error(f"配置验证失败: {e}")


def config_auto_reload_example():
    """配置自动重载示例"""
    print("\n=== 配置自动重载示例 ===")
    
    try:
        # 启用自动重载
        settings = load_config("configs", auto_reload=True)
        config_manager = get_config_manager()
        
        print("配置自动重载已启用")
        print("修改配置文件时将自动重载配置")
        
        # 显示当前配置
        current_port = config_manager.get("server.port", 8000)
        print(f"当前服务器端口: {current_port}")
        
        # 注意：在实际应用中，这里会监听文件变化
        print("提示：修改 configs/environments/development.yaml 文件来测试自动重载")
        
    except Exception as e:
        logger.error(f"配置自动重载设置失败: {e}")


def config_priority_example():
    """配置优先级示例"""
    print("\n=== 配置优先级示例 ===")
    
    try:
        # 设置环境变量
        os.environ["PORT"] = "9999"
        os.environ["DEBUG"] = "true"
        
        # 加载配置
        settings = load_config("configs")
        config_manager = get_config_manager()
        
        print("配置优先级演示:")
        print(f"服务器端口 (环境变量): {config_manager.get('server.port')}")
        print(f"调试模式 (环境变量): {config_manager.get('app.debug')}")
        
        # 运行时设置（最高优先级）
        config_manager.set("server.port", 7777)
        print(f"服务器端口 (运行时设置): {config_manager.get('server.port')}")
        
        # 显示配置来源
        port_source = config_manager.get_source("server.port")
        debug_source = config_manager.get_source("app.debug")
        
        print(f"端口配置来源: {port_source.value if port_source else 'unknown'}")
        print(f"调试配置来源: {debug_source.value if debug_source else 'unknown'}")
        
    except Exception as e:
        logger.error(f"配置优先级演示失败: {e}")


def config_summary_example():
    """配置摘要示例"""
    print("\n=== 配置摘要示例 ===")
    
    try:
        settings = load_config("configs")
        config_manager = get_config_manager()
        
        # 获取配置摘要
        summary = config_manager.get_config_summary()
        
        print("配置摘要 (前10项):")
        for i, (key, info) in enumerate(summary.items()):
            if i >= 10:  # 只显示前10项
                break
            print(f"{key}: {info['value']} (来源: {info['source']})")
        
        print(f"\n总配置项数量: {len(summary)}")
        
    except Exception as e:
        logger.error(f"获取配置摘要失败: {e}")


def main():
    """主函数"""
    print("MultiAgent-Flow 配置加载机制示例")
    print("=" * 50)
    
    # 运行各种示例
    basic_config_loading_example()
    environment_specific_loading_example()
    agent_config_loading_example()
    model_config_loading_example()
    tool_config_loading_example()
    config_validation_example()
    config_auto_reload_example()
    config_priority_example()
    config_summary_example()
    
    print("\n示例运行完成！")


if __name__ == "__main__":
    main()