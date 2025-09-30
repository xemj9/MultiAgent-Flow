"""
集成测试包

包含对MultiAgent-Flow框架组件间交互的集成测试。
测试智能体、模型、工具等组件的协同工作。
"""

# 集成测试相关的配置
INTEGRATION_TEST_CONFIG = {
    "timeout": 120,  # 集成测试的超时时间（秒）
    "require_external_apis": False,  # 是否需要真实的外部API
    "test_data_size": "medium",  # 测试数据规模
    "parallel_execution": False  # 是否并行执行测试
}

# 集成测试模块列表
INTEGRATION_TEST_MODULES = [
    "test_agent_integration",    # 智能体集成测试
    "test_model_integration",    # 模型集成测试
    "test_tool_integration",     # 工具集成测试
    "test_end_to_end"           # 端到端测试
]

# 集成测试场景
INTEGRATION_SCENARIOS = {
    "agent_model_interaction": "智能体与模型的交互测试",
    "agent_tool_integration": "智能体与工具的集成测试", 
    "multi_agent_collaboration": "多智能体协作测试",
    "config_loading_integration": "配置加载集成测试",
    "cache_integration": "缓存系统集成测试"
}

def get_integration_test_config():
    """获取集成测试配置"""
    return INTEGRATION_TEST_CONFIG.copy()

def get_integration_test_modules():
    """获取集成测试模块列表"""
    return INTEGRATION_TEST_MODULES.copy()

def get_integration_scenarios():
    """获取集成测试场景"""
    return INTEGRATION_SCENARIOS.copy()

__all__ = [
    "INTEGRATION_TEST_CONFIG",
    "INTEGRATION_TEST_MODULES",
    "INTEGRATION_SCENARIOS",
    "get_integration_test_config", 
    "get_integration_test_modules",
    "get_integration_scenarios"
]