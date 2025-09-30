"""
单元测试包

包含对MultiAgent-Flow框架各个组件的单元测试。
测试单个类、函数和模块的功能正确性。
"""

# 单元测试相关的导入和配置
UNIT_TEST_CONFIG = {
    "timeout": 30,  # 单个测试的超时时间（秒）
    "mock_external_apis": True,  # 是否模拟外部API调用
    "test_data_size": "small"  # 测试数据规模
}

# 单元测试模块列表
UNIT_TEST_MODULES = [
    "test_agents",           # 智能体测试
    "test_models",           # 模型客户端测试
    "test_tools",            # 工具测试
    "test_config_enhanced",  # 配置系统测试
    "test_web_api"           # Web API测试
]

def get_unit_test_config():
    """获取单元测试配置"""
    return UNIT_TEST_CONFIG.copy()

def get_unit_test_modules():
    """获取单元测试模块列表"""
    return UNIT_TEST_MODULES.copy()

__all__ = [
    "UNIT_TEST_CONFIG",
    "UNIT_TEST_MODULES", 
    "get_unit_test_config",
    "get_unit_test_modules"
]