#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
配置示例
演示 MultiAgent-Flow 的各种配置方式和最佳实践
"""

import os
import sys
from pathlib import Path
from typing import Dict, Any

# 添加项目根目录到Python路径
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

from multiagent.config import AgentConfig, ToolConfig, Settings
from multiagent import ChineseAgent
from multiagent.tools import TextProcessor, SentimentAnalyzer, KnowledgeBase
from multiagent.utils.logger import get_logger

logger = get_logger(__name__)

def basic_config_example():
    """基础配置示例"""
    print("🔧 基础配置示例")
    print("-" * 40)
    
    # 1. 最简配置
    simple_config = AgentConfig(
        name="simple_agent",
        model="ERNIE-Bot-turbo"
    )
    print(f"✅ 简单配置: {simple_config.name}")
    
    # 2. 详细配置
    detailed_config = AgentConfig(
        name="detailed_agent",
        model="ERNIE-Bot-4",
        temperature=0.3,
        max_tokens=4000,
        top_p=0.9,
        frequency_penalty=0.1,
        presence_penalty=0.1,
        stream=True,
        timeout=60,
        max_retries=3,
        system_prompt="你是一个专业的AI助手，专注于提供准确、有用的信息。"
    )
    print(f"✅ 详细配置: {detailed_config.name}")
    
    # 3. 从字典创建配置
    config_dict = {
        "name": "dict_agent",
        "model": "gpt-3.5-turbo",
        "temperature": 0.7,
        "max_tokens": 2000,
        "tools": ["text_processor", "sentiment_analyzer"]
    }
    dict_config = AgentConfig.from_dict(config_dict)
    print(f"✅ 字典配置: {dict_config.name}")
    
    return simple_config, detailed_config, dict_config

def environment_config_example():
    """环境配置示例"""
    print("\n🌍 环境配置示例")
    print("-" * 40)
    
    # 开发环境配置
    dev_config = AgentConfig(
        name="dev_agent",
        model="ERNIE-Bot-turbo",
        temperature=0.8,  # 开发环境可以更有创意
        max_tokens=1500,
        stream=False,  # 开发环境不使用流式
        debug=True,
        log_level="DEBUG"
    )
    print(f"✅ 开发环境配置: {dev_config.name}")
    
    # 生产环境配置
    prod_config = AgentConfig(
        name="prod_agent",
        model="ERNIE-Bot-4",
        temperature=0.3,  # 生产环境更保守
        max_tokens=3000,
        stream=True,  # 生产环境使用流式提升体验
        timeout=30,
        max_retries=5,
        debug=False,
        log_level="INFO"
    )
    print(f"✅ 生产环境配置: {prod_config.name}")
    
    # 测试环境配置
    test_config = AgentConfig(
        name="test_agent",
        model="gpt-3.5-turbo",
        temperature=0.0,  # 测试环境确定性输出
        max_tokens=1000,
        stream=False,
        timeout=10,
        max_retries=1,
        debug=True,
        log_level="WARNING"
    )
    print(f"✅ 测试环境配置: {test_config.name}")
    
    return dev_config, prod_config, test_config

def tool_config_example():
    """工具配置示例"""
    print("\n🛠️ 工具配置示例")
    print("-" * 40)
    
    # 文本处理器配置
    text_processor_config = ToolConfig(
        name="text_processor",
        type="chinese_nlp",
        settings={
            "jieba_dict": "data/dicts/chinese_dict.txt",
            "stopwords": "data/lexicons/stopwords.txt",
            "enable_pos_tagging": True,
            "enable_ner": True,
            "max_keywords": 10
        }
    )
    print(f"✅ 文本处理器配置: {text_processor_config.name}")
    
    # 情感分析器配置
    sentiment_config = ToolConfig(
        name="sentiment_analyzer",
        type="sentiment_analysis",
        settings={
            "model": "local",
            "lexicon_path": "data/lexicons",
            "enable_cache": True,
            "cache_size": 1000,
            "threshold": 0.5
        }
    )
    print(f"✅ 情感分析器配置: {sentiment_config.name}")
    
    # 知识库配置
    kb_config = ToolConfig(
        name="knowledge_base",
        type="vector_db",
        settings={
            "index_path": "data/knowledge/index",
            "chunk_size": 500,
            "overlap": 50,
            "top_k": 5,
            "similarity_threshold": 0.7
        }
    )
    print(f"✅ 知识库配置: {kb_config.name}")
    
    return text_processor_config, sentiment_config, kb_config

def specialized_agent_configs():
    """专业智能体配置示例"""
    print("\n🎯 专业智能体配置示例")
    print("-" * 40)
    
    # 客服智能体配置
    customer_service_config = AgentConfig(
        name="customer_service_agent",
        model="ERNIE-Bot-turbo",
        temperature=0.2,  # 客服需要稳定回答
        max_tokens=2000,
        system_prompt="""你是一个专业的客服AI助手，具备以下特点：
1. 礼貌、耐心、专业的服务态度
2. 准确理解客户问题并提供有效解决方案
3. 遵循公司政策和服务标准
4. 及时响应，简洁明了地回答问题
5. 在无法解决问题时，及时转接人工客服""",
        tools=["knowledge_base", "sentiment_analyzer"]
    )
    print(f"✅ 客服智能体配置: {customer_service_config.name}")
    
    # 教育智能体配置
    education_config = AgentConfig(
        name="education_agent",
        model="ERNIE-Bot-4",
        temperature=0.5,  # 教育需要平衡创意和准确性
        max_tokens=3000,
        system_prompt="""你是一个专业的教育AI助手，具备以下特点：
1. 深厚的学科知识和教学经验
2. 能够根据学生水平调整教学方式
3. 善于启发式教学，引导学生思考
4. 提供清晰的解释和实用的例子
5. 鼓励学生提问和探索""",
        tools=["text_processor", "knowledge_base"]
    )
    print(f"✅ 教育智能体配置: {education_config.name}")
    
    # 商业分析智能体配置
    business_config = AgentConfig(
        name="business_agent",
        model="gpt-4",
        temperature=0.1,  # 商业分析需要准确性
        max_tokens=4000,
        system_prompt="""你是一个专业的商业分析AI助手，具备以下特点：
1. 深入的商业洞察和数据分析能力
2. 能够识别趋势、机会和风险
3. 提供基于数据的建议和策略
4. 理解各行业的商业模式和运营逻辑
5. 支持决策制定和战略规划""",
        tools=["text_processor", "sentiment_analyzer"]
    )
    print(f"✅ 商业分析智能体配置: {business_config.name}")
    
    return customer_service_config, education_config, business_config

def dynamic_config_example():
    """动态配置示例"""
    print("\n⚡ 动态配置示例")
    print("-" * 40)
    
    # 创建基础配置
    base_config = AgentConfig(
        name="dynamic_agent",
        model="ERNIE-Bot-turbo",
        temperature=0.7
    )
    
    # 创建智能体
    agent = ChineseAgent(config=base_config)
    print(f"✅ 创建智能体: {agent.name}")
    
    # 动态更新配置
    print("\n🔄 动态更新配置...")
    
    # 更新温度参数
    agent.update_config(temperature=0.3)
    print(f"✅ 更新温度: {agent.config.temperature}")
    
    # 更新系统提示
    new_prompt = "你现在是一个更加专业和严谨的AI助手。"
    agent.update_config(system_prompt=new_prompt)
    print(f"✅ 更新系统提示")
    
    # 批量更新配置
    updates = {
        "max_tokens": 3000,
        "top_p": 0.9,
        "frequency_penalty": 0.1
    }
    agent.update_config(**updates)
    print(f"✅ 批量更新配置: {list(updates.keys())}")
    
    return agent

def config_validation_example():
    """配置验证示例"""
    print("\n✅ 配置验证示例")
    print("-" * 40)
    
    try:
        # 有效配置
        valid_config = AgentConfig(
            name="valid_agent",
            model="ERNIE-Bot-turbo",
            temperature=0.7,
            max_tokens=2000
        )
        print(f"✅ 有效配置验证通过: {valid_config.name}")
        
        # 无效配置示例
        try:
            invalid_config = AgentConfig(
                name="",  # 空名称
                model="invalid_model",  # 无效模型
                temperature=2.0,  # 超出范围
                max_tokens=-1  # 负数
            )
        except ValueError as e:
            print(f"❌ 无效配置被拒绝: {e}")
        
        # 配置范围检查
        try:
            out_of_range_config = AgentConfig(
                name="test_agent",
                model="ERNIE-Bot-turbo",
                temperature=1.5,  # 超出范围 [0, 1]
                top_p=1.5  # 超出范围 [0, 1]
            )
        except ValueError as e:
            print(f"❌ 参数范围错误被拒绝: {e}")
            
    except Exception as e:
        logger.error(f"配置验证错误: {e}")
        print(f"❌ 配置验证出错: {e}")

def config_serialization_example():
    """配置序列化示例"""
    print("\n💾 配置序列化示例")
    print("-" * 40)
    
    # 创建配置
    config = AgentConfig(
        name="serialization_agent",
        model="ERNIE-Bot-turbo",
        temperature=0.7,
        max_tokens=2000,
        tools=["text_processor", "sentiment_analyzer"],
        system_prompt="你是一个测试序列化的AI助手。"
    )
    
    # 转换为字典
    config_dict = config.to_dict()
    print(f"✅ 配置转字典: {len(config_dict)} 个字段")
    
    # 转换为JSON
    config_json = config.to_json()
    print(f"✅ 配置转JSON: {len(config_json)} 字符")
    
    # 从JSON恢复
    restored_config = AgentConfig.from_json(config_json)
    print(f"✅ 从JSON恢复: {restored_config.name}")
    
    # 保存到文件
    config_file = project_root / "temp_config.json"
    config.save_to_file(config_file)
    print(f"✅ 保存到文件: {config_file}")
    
    # 从文件加载
    loaded_config = AgentConfig.load_from_file(config_file)
    print(f"✅ 从文件加载: {loaded_config.name}")
    
    # 清理临时文件
    if config_file.exists():
        config_file.unlink()
        print("✅ 清理临时文件")

def main():
    """主函数"""
    print("🔧 MultiAgent-Flow 配置示例")
    print("=" * 50)
    
    try:
        # 基础配置示例
        basic_config_example()
        
        # 环境配置示例
        environment_config_example()
        
        # 工具配置示例
        tool_config_example()
        
        # 专业智能体配置示例
        specialized_agent_configs()
        
        # 动态配置示例
        dynamic_config_example()
        
        # 配置验证示例
        config_validation_example()
        
        # 配置序列化示例
        config_serialization_example()
        
        print("\n🎉 所有配置示例运行完成！")
        print("\n💡 提示:")
        print("- 查看 configs/ 目录了解更多配置选项")
        print("- 使用 .env 文件管理敏感配置")
        print("- 根据环境选择合适的配置策略")
        
    except Exception as e:
        logger.error(f"配置示例运行错误: {e}")
        print(f"❌ 运行出错: {e}")

if __name__ == "__main__":
    main()