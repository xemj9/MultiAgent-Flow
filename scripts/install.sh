#!/bin/bash

# MultiAgent-Flow 项目安装脚本
# 用于自动化安装项目依赖和配置开发环境

set -e  # 遇到错误立即退出

# 颜色定义
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# 日志函数
log_info() {
    echo -e "${BLUE}[INFO]${NC} $1"
}

log_success() {
    echo -e "${GREEN}[SUCCESS]${NC} $1"
}

log_warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1"
}

log_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

# 检查Python版本
check_python() {
    log_info "检查Python版本..."
    if ! command -v python3 &> /dev/null; then
        log_error "Python3 未安装，请先安装Python 3.8+"
        exit 1
    fi
    
    python_version=$(python3 -c "import sys; print('.'.join(map(str, sys.version_info[:2])))")
    log_info "当前Python版本: $python_version"
    
    if python3 -c "import sys; exit(0 if sys.version_info >= (3, 8) else 1)"; then
        log_success "Python版本检查通过"
    else
        log_error "需要Python 3.8或更高版本"
        exit 1
    fi
}

# 检查pip
check_pip() {
    log_info "检查pip..."
    if ! command -v pip3 &> /dev/null; then
        log_error "pip3 未安装，请先安装pip"
        exit 1
    fi
    log_success "pip检查通过"
}

# 创建虚拟环境
create_venv() {
    if [ "$1" = "--venv" ]; then
        log_info "创建虚拟环境..."
        if [ ! -d "venv" ]; then
            python3 -m venv venv
            log_success "虚拟环境创建成功"
        else
            log_warning "虚拟环境已存在"
        fi
        
        log_info "激活虚拟环境..."
        source venv/bin/activate
        log_success "虚拟环境已激活"
    fi
}

# 安装依赖
install_dependencies() {
    local mode=$1
    log_info "安装项目依赖..."
    
    # 升级pip
    pip3 install --upgrade pip
    
    # 安装基础依赖
    pip3 install -r requirements.txt
    
    if [ "$mode" = "dev" ]; then
        log_info "安装开发依赖..."
        pip3 install pytest pytest-cov pytest-asyncio black isort mypy pre-commit
        pip3 install fastapi uvicorn[standard] streamlit
    fi
    
    # 安装项目本身（开发模式）
    pip3 install -e .
    
    log_success "依赖安装完成"
}

# 设置pre-commit钩子
setup_precommit() {
    if command -v pre-commit &> /dev/null; then
        log_info "设置pre-commit钩子..."
        pre-commit install
        log_success "pre-commit钩子设置完成"
    else
        log_warning "pre-commit未安装，跳过钩子设置"
    fi
}

# 创建必要目录
create_directories() {
    log_info "创建必要目录..."
    
    directories=(
        "data/cache"
        "data/models"
        "logs"
        "examples/outputs"
        "docs/build"
        "tests/fixtures"
    )
    
    for dir in "${directories[@]}"; do
        if [ ! -d "$dir" ]; then
            mkdir -p "$dir"
            touch "$dir/.gitkeep"
        fi
    done
    
    log_success "目录创建完成"
}

# 复制配置文件
setup_config() {
    log_info "设置配置文件..."
    
    if [ ! -f ".env" ] && [ -f ".env.example" ]; then
        cp .env.example .env
        log_success "环境配置文件已创建，请编辑 .env 文件"
    else
        log_warning ".env 文件已存在或 .env.example 不存在"
    fi
}

# 运行测试
run_tests() {
    if [ "$1" = "--test" ]; then
        log_info "运行测试..."
        python3 -m pytest tests/ -v
        log_success "测试完成"
    fi
}

# 显示帮助信息
show_help() {
    echo "MultiAgent-Flow 安装脚本"
    echo ""
    echo "用法: $0 [选项]"
    echo ""
    echo "选项:"
    echo "  --dev       安装开发依赖"
    echo "  --venv      创建并使用虚拟环境"
    echo "  --test      安装后运行测试"
    echo "  --help      显示此帮助信息"
    echo ""
    echo "示例:"
    echo "  $0                    # 基础安装"
    echo "  $0 --dev             # 开发环境安装"
    echo "  $0 --venv --dev      # 在虚拟环境中安装开发环境"
    echo "  $0 --dev --test      # 安装开发环境并运行测试"
}

# 主函数
main() {
    log_info "开始安装 MultiAgent-Flow..."
    
    # 解析参数
    dev_mode=false
    use_venv=false
    run_test=false
    
    for arg in "$@"; do
        case $arg in
            --dev)
                dev_mode=true
                ;;
            --venv)
                use_venv=true
                ;;
            --test)
                run_test=true
                ;;
            --help)
                show_help
                exit 0
                ;;
            *)
                log_error "未知参数: $arg"
                show_help
                exit 1
                ;;
        esac
    done
    
    # 执行安装步骤
    check_python
    check_pip
    
    if [ "$use_venv" = true ]; then
        create_venv --venv
    fi
    
    create_directories
    setup_config
    
    if [ "$dev_mode" = true ]; then
        install_dependencies dev
        setup_precommit
    else
        install_dependencies
    fi
    
    if [ "$run_test" = true ]; then
        run_tests --test
    fi
    
    log_success "MultiAgent-Flow 安装完成！"
    echo ""
    log_info "下一步："
    log_info "1. 编辑 .env 文件配置API密钥"
    log_info "2. 运行 'python scripts/run.py --help' 查看使用方法"
    log_info "3. 查看 examples/ 目录了解使用示例"
}

# 运行主函数
main "$@"