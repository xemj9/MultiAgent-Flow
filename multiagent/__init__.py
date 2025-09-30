"""
MultiAgent-Flow: 多智能体协作框架

一个强大、灵活的多智能体协作框架，支持多种大语言模型和工具集成。
"""

__version__ = "0.1.0"
__author__ = "xiemj"
__email__ = "785631669@qq.com"

# 核心配置类
from .config.agent_config import AgentConfig
from .config.model_config import ModelConfig, ModelProvider
from .config.base_config import BaseConfig
from .config.cache_config import CacheConfig, CacheType

# 工具基类和执行器
from .tools.base import BaseTool
from .tools.executor import ToolExecutor

# 智能体基类和实现
from .agents.base_agent import BaseAgent
from .agents.chinese_agent import ChineseAgent
from .agents.tool_integration import ToolIntegratedAgent

# 模型客户端
from .models import (
    BaseModelClient,
    ModelResponse,
    ModelFactory,
    ModelException,
    ConfigurationError,
    AuthenticationError,
    RateLimitError
)

# 实用工具
from .utils.logger import get_logger
from .utils.resource_manager import get_resource_manager, ManagedResource
from .utils.trace import TraceRecorder
from .utils.performance import PerformanceMonitor
from .utils.cache import get_cache_manager, CacheManager, cached

# 配置加载
from .config import load_config

__all__ = [
    # 版本信息
    "__version__",
    "__author__", 
    "__email__",
    
    # 配置类
    "AgentConfig",
    "ModelConfig",
    "ModelProvider",
    "BaseConfig",
    "CacheConfig",
    "CacheType",
    
    # 工具系统
    "BaseTool",
    "ToolExecutor",
    
    # 智能体
    "BaseAgent",
    "ChineseAgent",
    "ToolIntegratedAgent",
    
    # 模型客户端
    "BaseModelClient",
    "ModelResponse",
    "ModelFactory",
    "ModelException",
    "ConfigurationError",
    "AuthenticationError",
    "RateLimitError",
    
    # 实用工具
    "get_logger",
    "get_resource_manager",
    "ManagedResource",
    "TraceRecorder",
    "PerformanceMonitor",
    "get_cache_manager",
    "CacheManager",
    "cached",
    
    # 配置加载
    "load_config"
]

# 初始化日志系统
def _init_logging():
    """初始化日志系统"""
    try:
        from .utils.logger import setup_logger
        setup_logger("multiagent")
    except Exception:
        # 如果初始化失败，使用标准日志
        import logging
        logging.basicConfig(level=logging.INFO)

# 执行初始化
_init_logging()

# 框架信息
FRAMEWORK_INFO = {
    "name": "MultiAgent-Flow",
    "version": __version__,
    "description": "多智能体协作框架",
    "features": [
        "多模型支持 (OpenAI, 百度千帆, DeepSeek)",
        "智能体协作",
        "工具集成",
        "性能监控",
        "资源管理",
        "缓存系统",
        "中文优化"
    ],
    "supported_models": [
        "OpenAI GPT系列",
        "百度文心一言",
        "DeepSeek系列"
    ]
}

def get_framework_info() -> dict:
    """获取框架信息
    
    Returns:
        dict: 框架信息字典
    """
    return FRAMEWORK_INFO.copy()

def print_framework_info():
    """打印框架信息"""
    info = get_framework_info()
    print(f"\n🤖 {info['name']} v{info['version']}")
    print(f"📝 {info['description']}")
    print("\n✨ 主要特性:")
    for feature in info['features']:
        print(f"  • {feature}")
    print("\n🔧 支持的模型:")
    for model in info['supported_models']:
        print(f"  • {model}")
    print()

# 可选的启动信息
import os
if os.getenv("MULTIAGENT_SHOW_INFO", "").lower() in ("1", "true", "yes"):
    print_framework_info()

# Web API (可选)
try:
    from .web import create_app
    __all__.append("create_app")
except ImportError:
    # FastAPI 依赖可选，如果没有安装则跳过
    pass