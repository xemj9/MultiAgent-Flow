"""
MultiAgent-Flow 脚本工具包

提供项目运行、设置、部署等脚本工具的统一入口。
"""

import sys
from pathlib import Path

# 确保项目根目录在Python路径中
project_root = Path(__file__).parent.parent
if str(project_root) not in sys.path:
    sys.path.insert(0, str(project_root))

# 导入主要的脚本工具
try:
    from .run import MultiAgentRunner
    from .setup import setup_project, create_directories, install_dependencies
    __all__ = [
        "MultiAgentRunner",
        "setup_project", 
        "create_directories",
        "install_dependencies"
    ]
except ImportError:
    # 如果导入失败，提供空的__all__
    __all__ = []

# 脚本工具信息
SCRIPTS_INFO = {
    "run.py": "多智能体运行器，支持交互式、批量处理、Web服务等模式",
    "setup.py": "项目初始化脚本，用于设置开发环境",
    "deploy-production.sh": "生产环境部署脚本",
    "install.sh": "依赖安装脚本",
    "test_run.py": "测试运行脚本"
}

def get_available_scripts():
    """获取可用的脚本列表"""
    scripts_dir = Path(__file__).parent
    available_scripts = {}
    
    for script_name, description in SCRIPTS_INFO.items():
        script_path = scripts_dir / script_name
        if script_path.exists():
            available_scripts[script_name] = {
                "path": script_path,
                "description": description,
                "executable": script_path.suffix in ['.py', '.sh']
            }
    
    return available_scripts

def print_scripts_info():
    """打印脚本信息"""
    scripts = get_available_scripts()
    print("\n📜 MultiAgent-Flow 可用脚本:")
    for name, info in scripts.items():
        status = "✅" if info["executable"] else "📄"
        print(f"  {status} {name}: {info['description']}")
    print()