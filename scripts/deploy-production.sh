#!/bin/bash

# =============================================================================
# MultiAgent-Flow 生产环境部署脚本
# =============================================================================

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

# 检查必要的工具
check_requirements() {
    log_info "检查部署环境..."
    
    # 检查Docker
    if ! command -v docker &> /dev/null; then
        log_error "Docker 未安装，请先安装 Docker"
        exit 1
    fi
    
    # 检查Docker Compose
    if ! command -v docker-compose &> /dev/null; then
        log_error "Docker Compose 未安装，请先安装 Docker Compose"
        exit 1
    fi
    
    # 检查环境变量文件
    if [ ! -f ".env" ]; then
        log_error ".env 文件不存在，请先创建环境变量配置文件"
        exit 1
    fi
    
    log_success "环境检查通过"
}

# 创建必要的目录
create_directories() {
    log_info "创建必要的目录..."
    
    mkdir -p data/{cache,knowledge,models,sentiment}
    mkdir -p logs/{app,nginx,postgres,redis}
    mkdir -p configs/ssl
    mkdir -p monitoring/{prometheus,grafana}
    mkdir -p backups/{db,config,logs}
    
    log_success "目录创建完成"
}

# 设置权限
set_permissions() {
    log_info "设置文件权限..."
    
    # 设置数据目录权限
    chmod -R 755 data/
    chmod -R 755 logs/
    chmod -R 755 configs/
    
    # 设置SSL证书权限
    if [ -d "configs/ssl" ]; then
        chmod 600 configs/ssl/*.key 2>/dev/null || true
        chmod 644 configs/ssl/*.crt 2>/dev/null || true
    fi
    
    log_success "权限设置完成"
}

# 生成SSL证书 (自签名，生产环境请使用正式证书)
generate_ssl_cert() {
    log_info "生成SSL证书..."
    
    if [ ! -f "configs/ssl/multiagent.crt" ]; then
        openssl req -x509 -nodes -days 365 -newkey rsa:2048 \
            -keyout configs/ssl/multiagent.key \
            -out configs/ssl/multiagent.crt \
            -subj "/C=CN/ST=Beijing/L=Beijing/O=MultiAgent/CN=multiagent-flow.local"
        
        log_success "SSL证书生成完成"
    else
        log_info "SSL证书已存在，跳过生成"
    fi
}

# 构建Docker镜像
build_image() {
    log_info "构建Docker镜像..."
    
    docker build -t multiagent-flow:latest .
    
    log_success "Docker镜像构建完成"
}

# 启动服务
start_services() {
    log_info "启动生产环境服务..."
    
    # 停止现有服务
    docker-compose -f configs/deployment/docker-compose.prod.yml down
    
    # 启动服务
    docker-compose -f configs/deployment/docker-compose.prod.yml up -d
    
    log_success "服务启动完成"
}

# 等待服务就绪
wait_for_services() {
    log_info "等待服务就绪..."
    
    # 等待数据库
    log_info "等待PostgreSQL启动..."
    while ! docker-compose -f configs/deployment/docker-compose.prod.yml exec postgres pg_isready -U multiagent -d multiagent_flow; do
        sleep 2
    done
    
    # 等待Redis
    log_info "等待Redis启动..."
    while ! docker-compose -f configs/deployment/docker-compose.prod.yml exec redis redis-cli ping; do
        sleep 2
    done
    
    # 等待应用
    log_info "等待应用启动..."
    while ! curl -f http://localhost:8000/health; do
        sleep 5
    done
    
    log_success "所有服务已就绪"
}

# 运行数据库迁移
run_migrations() {
    log_info "运行数据库迁移..."
    
    docker-compose -f configs/deployment/docker-compose.prod.yml exec multiagent-flow \
        python -m alembic upgrade head
    
    log_success "数据库迁移完成"
}

# 健康检查
health_check() {
    log_info "执行健康检查..."
    
    # 检查应用健康状态
    if curl -f http://localhost:8000/health; then
        log_success "应用健康检查通过"
    else
        log_error "应用健康检查失败"
        return 1
    fi
    
    # 检查数据库连接
    if docker-compose -f configs/deployment/docker-compose.prod.yml exec postgres pg_isready -U multiagent -d multiagent_flow; then
        log_success "数据库连接正常"
    else
        log_error "数据库连接失败"
        return 1
    fi
    
    # 检查Redis连接
    if docker-compose -f configs/deployment/docker-compose.prod.yml exec redis redis-cli ping | grep -q PONG; then
        log_success "Redis连接正常"
    else
        log_error "Redis连接失败"
        return 1
    fi
    
    log_success "所有健康检查通过"
}

# 显示部署信息
show_deployment_info() {
    log_success "=== 部署完成 ==="
    echo ""
    echo "服务访问地址："
    echo "  - 主应用: http://localhost:8000"
    echo "  - API文档: http://localhost:8000/docs"
    echo "  - 健康检查: http://localhost:8000/health"
    echo "  - Prometheus: http://localhost:9090"
    echo "  - Grafana: http://localhost:3000"
    echo "  - Kibana: http://localhost:5601"
    echo ""
    echo "管理命令："
    echo "  - 查看日志: docker-compose -f configs/deployment/docker-compose.prod.yml logs -f"
    echo "  - 停止服务: docker-compose -f configs/deployment/docker-compose.prod.yml down"
    echo "  - 重启服务: docker-compose -f configs/deployment/docker-compose.prod.yml restart"
    echo ""
}

# 主函数
main() {
    log_info "开始MultiAgent-Flow生产环境部署..."
    
    check_requirements
    create_directories
    set_permissions
    generate_ssl_cert
    build_image
    start_services
    wait_for_services
    run_migrations
    health_check
    show_deployment_info
    
    log_success "生产环境部署完成！"
}

# 错误处理
trap 'log_error "部署过程中发生错误，请检查日志"; exit 1' ERR

# 执行主函数
main "$@"