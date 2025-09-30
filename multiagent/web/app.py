"""
FastAPI 应用创建和配置
"""

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
import logging
from typing import Dict, Any, Optional, List

from .routes import create_chat_router, create_health_router
from ..config.unified_config import get_config_manager
from ..utils.error_handler import init_error_handler, WebErrorHandler
from ..utils.secure_error_handler import init_secure_error_handler, SecurityErrorHandler
from ..utils.improved_cache import get_improved_cache_manager

logger = logging.getLogger(__name__)

def create_app(
    agents: Optional[Dict[str, Any]] = None,
    app_name: str = "MultiAgent Flow API",
    debug: bool = False,
    environment: str = "production"
) -> FastAPI:
    """
    创建 FastAPI 应用实例
    
    Args:
        agents: 智能体实例字典
        app_name: 应用名称
        debug: 是否启用调试模式
        environment: 运行环境
        
    Returns:
        FastAPI: 配置好的应用实例
    """
    
    # 获取配置管理器
    config = get_config_manager()
    
    # 初始化安全错误处理器
    secure_error_handler = init_secure_error_handler(
        logger=logger,
        enable_detailed_errors=debug  # 只在调试模式下启用详细错误
    )
    
    # 初始化Web错误处理器
    web_error_handler = WebErrorHandler(secure_error_handler, debug_mode=debug)
    
    # 获取改进的缓存管理器
    cache_manager = get_improved_cache_manager()
    
    # 创建应用实例
    app = FastAPI(
        title=app_name,
        description="多智能体流程管理API",
        version="1.0.0",
        debug=debug,
        docs_url="/docs" if debug else None,  # 生产环境禁用文档
        redoc_url="/redoc" if debug else None,
        openapi_url="/openapi.json" if debug else None
    )
    
    # 配置CORS
    cors_config = config.get_config("cors", {
        "allow_origins": ["http://localhost:3000"] if debug else [],
        "allow_credentials": True,
        "allow_methods": ["GET", "POST"],
        "allow_headers": ["Content-Type", "Authorization"],
        "max_age": 600
    })
    
    app.add_middleware(
        CORSMiddleware,
        allow_origins=cors_config.get("allow_origins", []),
        allow_credentials=cors_config.get("allow_credentials", True),
        allow_methods=cors_config.get("allow_methods", ["GET", "POST"]),
        allow_headers=cors_config.get("allow_headers", ["Content-Type", "Authorization"]),
        max_age=cors_config.get("max_age", 600),
    )
    
    # 记录CORS配置
    logger.info(f"CORS配置 - 环境: {environment}, 允许来源: {cors_config.get('allow_origins')}")
    
    # 如果没有提供智能体，使用空字典
    if agents is None:
        agents = {}
        logger.warning("没有提供智能体实例，API 功能将受限")
    
    # 安全中间件
    @app.middleware("http")
    async def security_middleware(request: Request, call_next):
        """安全中间件"""
        
        # 提取请求信息用于安全处理
        request.state.client_ip = request.client.host if request.client else None
        request.state.user_agent = request.headers.get("user-agent", "")
        request.state.request_path = str(request.url.path)
        request.state.request_method = request.method
        
        # 检查是否为被阻止的IP
        if (request.state.client_ip and 
            request.state.client_ip in secure_error_handler.blocked_ips):
            return JSONResponse(
                status_code=403,
                content={"error": "访问被拒绝"}
            )
        
        response = await call_next(request)
        return response
    
    # 注册路由
    try:
        # 聊天相关路由
        chat_router = create_chat_router(agents)
        app.include_router(chat_router, prefix="/api/v1")
        
        # 健康检查路由
        health_router = create_health_router(agents)
        app.include_router(health_router, prefix="/api/v1")
        
        logger.info(f"成功注册路由，可用智能体: {list(agents.keys())}")
        
    except Exception as e:
        # 使用安全错误处理
        unified_error = secure_error_handler.handle_error(e, {
            "component": "app_initialization",
            "operation": "register_routes"
        })
        logger.error(f"注册路由失败: {unified_error.context.error_id}")
        raise unified_error.to_http_exception()
    
    # 根路径
    @app.get("/")
    async def root():
        """根路径"""
        return {
            "message": f"欢迎使用 {app_name}",
            "version": "1.0.0",
            "status": "running"
        }
    
    # 配置信息接口（仅调试模式）
    if debug:
        @app.get("/config")
        async def get_config_info():
            """获取配置信息（仅调试模式）"""
            return {
                "config_summary": config.get_config_summary(),
                "environment": environment
            }
        
        @app.get("/cache/stats")
        async def get_cache_stats():
            """获取缓存统计信息（仅调试模式）"""
            try:
                if cache_manager._initialized:
                    stats = await cache_manager.get_stats()
                    return {
                        "cache_stats": {
                            "hits": stats.hits,
                            "misses": stats.misses,
                            "hit_rate": stats.hit_rate,
                            "entry_count": stats.entry_count,
                            "memory_usage": stats.memory_usage,
                            "peak_memory_usage": stats.peak_memory_usage,
                            "evictions": stats.evictions,
                            "memory_evictions": stats.memory_evictions
                        }
                    }
                else:
                    return {"cache_stats": "缓存未初始化"}
            except Exception as e:
                return {"error": f"获取缓存统计失败: {str(e)}"}
        
        @app.get("/security/stats")
        async def get_security_stats():
            """获取安全统计信息（仅调试模式）"""
            try:
                return {
                    "blocked_ips": list(secure_error_handler.blocked_ips),
                    "rate_limiter_stats": {
                        "active_clients": len(secure_error_handler.rate_limiter.requests)
                    }
                }
            except Exception as e:
                return {"error": f"获取安全统计失败: {str(e)}"}
    
    # 统一异常处理
    @app.exception_handler(Exception)
    async def global_exception_handler(request: Request, exc: Exception):
        """全局异常处理器"""
        
        # 构建安全上下文
        context = {
            "client_ip": getattr(request.state, "client_ip", None),
            "user_agent": getattr(request.state, "user_agent", ""),
            "path": getattr(request.state, "request_path", ""),
            "method": getattr(request.state, "request_method", ""),
            "headers": dict(request.headers)
        }
        
        return await web_error_handler.handle_http_error(request, exc)
    
    # 启动事件
    @app.on_event("startup")
    async def startup_event():
        """应用启动事件"""
        logger.info(f"{app_name} 服务启动 - 环境: {environment}")
        logger.info(f"可用智能体数量: {len(agents)}")
        for agent_name in agents.keys():
            logger.info(f"  - {agent_name}")
        
        # 初始化改进的缓存系统
        try:
            await cache_manager.initialize()
            logger.info("改进的缓存系统初始化完成")
        except Exception as e:
            logger.error(f"缓存系统初始化失败: {e}")
        
        # 记录安全配置
        logger.info(f"安全错误处理器已启用 - 详细错误: {debug}")
    
    # 关闭事件
    @app.on_event("shutdown")
    async def shutdown_event():
        """应用关闭事件"""
        logger.info(f"{app_name} 服务关闭")
        
        # 清理改进的缓存系统
        try:
            await cache_manager.cleanup()
            logger.info("改进的缓存系统清理完成")
        except Exception as e:
            logger.error(f"缓存系统清理失败: {e}")
    
    return app