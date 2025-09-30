"""
ChineseAgent 配置示例

展示不同模型提供商的配置方式。
"""

from multiagent.config.agent_config import AgentConfig


# OpenAI 配置
OPENAI_CONFIG = AgentConfig(
    name="chinese_openai_agent",
    description="基于OpenAI的中文智能体",
    model_provider="openai",
    model_name="gpt-3.5-turbo",
    temperature=0.7,
    max_tokens=2000,
    system_prompt="你是一个专业的中文AI助手，擅长理解和回答各种中文问题。请用自然、流畅的中文回答。",
    enabled_tools=["text_processing"],
    enable_cache=True,
    log_level="INFO"
)

# DeepSeek 配置
DEEPSEEK_CONFIG = AgentConfig(
    name="chinese_deepseek_agent", 
    description="基于DeepSeek的中文智能体",
    model_provider="deepseek",
    model_name="deepseek-chat",
    temperature=0.8,
    max_tokens=4000,
    system_prompt="你是一个基于DeepSeek模型的中文AI助手。请提供准确、有用的中文回答。",
    enabled_tools=["text_processing", "code_analysis"],
    enable_cache=True,
    log_level="INFO"
)

# 百度千帆配置
QIANFAN_CONFIG = AgentConfig(
    name="chinese_qianfan_agent",
    description="基于百度千帆的中文智能体", 
    model_provider="baidu_qianfan",
    model_name="ERNIE-Bot-turbo",
    temperature=0.6,
    max_tokens=2000,
    system_prompt="你是一个基于百度文心一言的中文AI助手。请用地道的中文回答用户问题。",
    enabled_tools=["text_processing", "sentiment_analysis"],
    enable_cache=True,
    log_level="INFO"
)

# 高性能配置（适用于生产环境）
PRODUCTION_CONFIG = AgentConfig(
    name="chinese_production_agent",
    description="生产环境中文智能体",
    model_provider="openai",
    model_name="gpt-4",
    temperature=0.5,
    max_tokens=3000,
    timeout=60,
    max_retries=5,
    retry_delay=2.0,
    system_prompt="""你是一个专业的中文AI助手。请遵循以下原则：
1. 提供准确、有用的信息
2. 使用清晰、专业的中文表达
3. 对不确定的信息诚实说明
4. 保持礼貌和专业的语调
5. 根据上下文调整回答的详细程度""",
    enabled_tools=["text_processing", "sentiment_analysis", "knowledge_base"],
    enable_memory=True,
    memory_size=200,
    enable_cache=True,
    cache_ttl=7200,  # 2小时缓存
    content_filter=True,
    rate_limit=100,  # 每小时100次请求
    log_level="WARNING",  # 生产环境减少日志
    log_conversations=False  # 生产环境不记录对话
)

# 开发测试配置
DEVELOPMENT_CONFIG = AgentConfig(
    name="chinese_dev_agent",
    description="开发测试中文智能体",
    model_provider="openai",
    model_name="gpt-3.5-turbo",
    temperature=0.9,  # 更有创造性
    max_tokens=1000,
    timeout=15,  # 更短的超时
    max_retries=1,  # 快速失败
    system_prompt="你是一个用于开发测试的中文AI助手。请简洁地回答问题。",
    enabled_tools=["text_processing"],
    enable_memory=False,  # 不使用记忆
    enable_cache=False,   # 不使用缓存
    log_level="DEBUG",    # 详细日志
    log_conversations=True
)


def get_config_by_environment(env: str = "development") -> AgentConfig:
    """根据环境获取配置
    
    Args:
        env: 环境名称 (development, production, openai, deepseek, qianfan)
        
    Returns:
        AgentConfig: 对应的配置
    """
    configs = {
        "development": DEVELOPMENT_CONFIG,
        "production": PRODUCTION_CONFIG,
        "openai": OPENAI_CONFIG,
        "deepseek": DEEPSEEK_CONFIG,
        "qianfan": QIANFAN_CONFIG
    }
    
    return configs.get(env, DEVELOPMENT_CONFIG)