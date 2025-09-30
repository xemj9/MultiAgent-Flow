"""
性能测试包

包含对MultiAgent-Flow框架性能和负载的测试。
测试系统在不同负载下的响应时间、吞吐量和资源使用情况。
"""

# 性能测试配置
PERFORMANCE_TEST_CONFIG = {
    "timeout": 300,  # 性能测试的超时时间（秒）
    "warmup_iterations": 5,  # 预热迭代次数
    "test_iterations": 100,  # 测试迭代次数
    "concurrent_users": [1, 5, 10, 20],  # 并发用户数测试
    "memory_threshold_mb": 500,  # 内存使用阈值（MB）
    "response_time_threshold_ms": 1000  # 响应时间阈值（毫秒）
}

# 性能测试模块列表
PERFORMANCE_TEST_MODULES = [
    "test_agent_performance",  # 智能体性能测试
    "test_tool_performance"    # 工具性能测试
]

# 性能测试指标
PERFORMANCE_METRICS = {
    "response_time": "响应时间（毫秒）",
    "throughput": "吞吐量（请求/秒）", 
    "memory_usage": "内存使用量（MB）",
    "cpu_usage": "CPU使用率（%）",
    "cache_hit_rate": "缓存命中率（%）",
    "error_rate": "错误率（%）"
}

# 性能测试场景
PERFORMANCE_SCENARIOS = {
    "single_agent_load": "单智能体负载测试",
    "multi_agent_load": "多智能体负载测试",
    "tool_execution_performance": "工具执行性能测试",
    "cache_performance": "缓存系统性能测试",
    "memory_stress": "内存压力测试",
    "concurrent_requests": "并发请求测试"
}

def get_performance_test_config():
    """获取性能测试配置"""
    return PERFORMANCE_TEST_CONFIG.copy()

def get_performance_test_modules():
    """获取性能测试模块列表"""
    return PERFORMANCE_TEST_MODULES.copy()

def get_performance_metrics():
    """获取性能测试指标"""
    return PERFORMANCE_METRICS.copy()

def get_performance_scenarios():
    """获取性能测试场景"""
    return PERFORMANCE_SCENARIOS.copy()

__all__ = [
    "PERFORMANCE_TEST_CONFIG",
    "PERFORMANCE_TEST_MODULES", 
    "PERFORMANCE_METRICS",
    "PERFORMANCE_SCENARIOS",
    "get_performance_test_config",
    "get_performance_test_modules",
    "get_performance_metrics", 
    "get_performance_scenarios"
]