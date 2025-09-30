"""
MultiAgent-Flow 测试包

提供测试相关的公共工具、fixtures和配置。
"""

import sys
from pathlib import Path

# 确保项目根目录在Python路径中
project_root = Path(__file__).parent.parent
if str(project_root) not in sys.path:
    sys.path.insert(0, str(project_root))

# 测试相关的公共导入
try:
    import pytest
    PYTEST_AVAILABLE = True
except ImportError:
    PYTEST_AVAILABLE = False

# 测试配置
TEST_CONFIG = {
    "test_data_dir": Path(__file__).parent / "data",
    "temp_dir": Path(__file__).parent / "temp",
    "fixtures_dir": Path(__file__).parent / "fixtures"
}

# 测试工具函数
def get_test_config():
    """获取测试配置"""
    return TEST_CONFIG.copy()

def setup_test_environment():
    """设置测试环境"""
    # 创建测试所需的目录
    for dir_path in TEST_CONFIG.values():
        if isinstance(dir_path, Path):
            dir_path.mkdir(parents=True, exist_ok=True)

def cleanup_test_environment():
    """清理测试环境"""
    # 清理临时文件
    temp_dir = TEST_CONFIG["temp_dir"]
    if temp_dir.exists():
        import shutil
        shutil.rmtree(temp_dir, ignore_errors=True)

# 测试套件信息
TEST_SUITES = {
    "unit": "单元测试 - 测试单个组件的功能",
    "integration": "集成测试 - 测试组件间的交互",
    "performance": "性能测试 - 测试系统性能和负载"
}

def get_test_suites():
    """获取测试套件信息"""
    return TEST_SUITES.copy()

def print_test_info():
    """打印测试信息"""
    print("\n🧪 MultiAgent-Flow 测试套件:")
    for suite_name, description in TEST_SUITES.items():
        suite_dir = Path(__file__).parent / suite_name
        status = "✅" if suite_dir.exists() else "❌"
        print(f"  {status} {suite_name}: {description}")
    
    if PYTEST_AVAILABLE:
        print("\n✅ pytest 可用")
    else:
        print("\n❌ pytest 不可用，请安装: pip install pytest")
    print()

__all__ = [
    "get_test_config",
    "setup_test_environment", 
    "cleanup_test_environment",
    "get_test_suites",
    "print_test_info",
    "TEST_CONFIG",
    "TEST_SUITES",
    "PYTEST_AVAILABLE"
]