#!/usr/bin/env python3
"""
MultiAgent-Flow项目初始化脚本
用于设置开发环境和创建必要的目录结构
"""

import os
import sys
import subprocess
import shutil
from pathlib import Path
from typing import List, Optional

def run_command(cmd: List[str], cwd: Optional[Path] = None) -> bool:
    """执行命令并返回是否成功"""
    try:
        result = subprocess.run(cmd, cwd=cwd, check=True, capture_output=True, text=True)
        print(f"✅ 成功执行: {' '.join(cmd)}")
        return True
    except subprocess.CalledProcessError as e:
        print(f"❌ 命令执行失败: {' '.join(cmd)}")
        print(f"错误信息: {e.stderr}")
        return False

def create_directories(project_root: Path) -> None:
    """创建必要的目录结构"""
    directories = [
        "data/cache",
        "data/models", 
        "data/temp",
        "logs",
        "configs/dicts",
        "tests/fixtures",
        "docs/build",
        "examples/outputs"
    ]
    
    print("📁 创建目录结构...")
    for dir_path in directories:
        full_path = project_root / dir_path
        full_path.mkdir(parents=True, exist_ok=True)
        print(f"   创建目录: {dir_path}")

def setup_git_hooks(project_root: Path) -> None:
    """设置Git钩子"""
    print("🔧 设置Git钩子...")
    if run_command(["pre-commit", "install"], cwd=project_root):
        print("   Pre-commit钩子已安装")
    else:
        print("   Pre-commit钩子安装失败，请手动安装")

def install_dependencies(project_root: Path, dev: bool = True) -> None:
    """安装项目依赖"""
    print("📦 安装项目依赖...")
    
    # 安装基础依赖
    if dev:
        cmd = ["pip", "install", "-e", ".[dev,baidu,web]"]
    else:
        cmd = ["pip", "install", "-e", "."]
    
    if run_command(cmd, cwd=project_root):
        print("   依赖安装成功")
    else:
        print("   依赖安装失败")
        return False

def create_config_files(project_root: Path) -> None:
    """创建配置文件"""
    print("⚙️ 创建配置文件...")
    
    # 创建.env文件（如果不存在）
    env_file = project_root / ".env"
    env_example = project_root / ".env.example"
    
    if not env_file.exists() and env_example.exists():
        shutil.copy(env_example, env_file)
        print("   已创建.env文件，请根据需要修改配置")
    
    # 创建日志配置
    logs_dir = project_root / "logs"
    logs_dir.mkdir(exist_ok=True)
    
    # 创建gitkeep文件保持空目录
    gitkeep_dirs = ["data/cache", "data/models", "data/temp", "logs"]
    for dir_path in gitkeep_dirs:
        gitkeep_file = project_root / dir_path / ".gitkeep"
        gitkeep_file.touch()

def main():
    """主函数"""
    print("🚀 MultiAgent-Flow 项目初始化")
    print("=" * 50)
    
    # 获取项目根目录
    project_root = Path(__file__).parent.parent
    print(f"项目根目录: {project_root}")
    
    # 检查是否在正确的目录
    if not (project_root / "pyproject.toml").exists():
        print("❌ 错误：未找到pyproject.toml文件，请确保在项目根目录运行")
        sys.exit(1)
    
    try:
        # 1. 创建目录结构
        create_directories(project_root)
        
        # 2. 安装依赖
        dev_mode = "--dev" in sys.argv or "-d" in sys.argv
        install_dependencies(project_root, dev=dev_mode)
        
        # 3. 创建配置文件
        create_config_files(project_root)
        
        # 4. 设置Git钩子（仅开发模式）
        if dev_mode:
            setup_git_hooks(project_root)
        
        print("\n✅ 项目初始化完成！")
        print("\n下一步操作：")
        print("1. 编辑 .env 文件，配置API密钥")
        print("2. 运行 'make test' 验证安装")
        print("3. 运行 'python scripts/run.py --help' 查看使用方法")
        
    except Exception as e:
        print(f"\n❌ 初始化过程中出现错误: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()