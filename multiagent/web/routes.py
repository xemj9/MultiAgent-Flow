"""
Web API 路由定义
"""

from fastapi import APIRouter, HTTPException, Depends, BackgroundTasks, Request
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel, Field
from typing import Dict, Any, Optional, List
import logging
import asyncio
import hashlib
import json

from .models import ChatRequest, ChatResponse, HealthResponse, AgentInfo
from .auth import verify_token, verify_api_key, get_current_user
from ..utils.secure_error_handler import (
    handle_secure_error,
    create_security_validation_error,
    get_secure_error_handler
)
from ..utils.improved_cache import get_improved_cache_manager

logger = logging.getLogger(__name__)
security = HTTPBearer()

def create_chat_router(agents: Dict[str, Any]) -> APIRouter:
    """创建聊天路由"""
    
    router = APIRouter(tags=["chat"])
    cache_manager = get_improved_cache_manager()
    secure_error_handler = get_secure_error_handler()
    
    def _generate_cache_key(agent_name: str, request: ChatRequest) -> str:
        """生成缓存键"""
        key_data = {
            "agent": agent_name,
            "message": request.message,
            "context": request.context or {}
        }
        key_string = json.dumps(key_data, sort_keys=True, ensure_ascii=False)
        return f"chat:{hashlib.md5(key_string.encode()).hexdigest()}"
    
    @router.post("/chat/{agent_name}", response_model=ChatResponse)
    async def chat_with_agent(
        agent_name: str,
        request: ChatRequest,
        background_tasks: BackgroundTasks,
        http_request: Request,
        current_user: Dict[str, Any] = Depends(get_current_user)
    ):
        """与指定智能体聊天"""
        
        try:
            # 构建安全上下文
            security_context = {
                "client_ip": getattr(http_request.state, "client_ip", None),
                "user_agent": getattr(http_request.state, "user_agent", ""),
                "path": getattr(http_request.state, "request_path", ""),
                "method": getattr(http_request.state, "request_method", ""),
                "user_id": current_user.get("user_id"),
                "agent_name": agent_name,
                "operation": "chat_with_agent"
            }
            
            # 验证智能体存在
            if agent_name not in agents:
                raise create_security_validation_error(
                    f"智能体不存在: {agent_name}",
                    field="agent_name"
                )
            
            # 验证请求数据
            if not request.message or len(request.message.strip()) == 0:
                raise create_security_validation_error(
                    "消息内容不能为空",
                    field="message"
                )
            
            if len(request.message) > 10000:
                raise create_security_validation_error(
                    "消息内容过长",
                    field="message"
                )
            
            # 生成缓存键
            cache_key = _generate_cache_key(agent_name, request)
            
            # 尝试从缓存获取
            if cache_manager._initialized:
                try:
                    cached_response = await cache_manager.get(cache_key)
                    if cached_response:
                        logger.debug(f"缓存命中: {cache_key}")
                        return cached_response
                except Exception as e:
                    logger.warning(f"缓存获取失败: {e}")
            
            # 处理请求
            agent = agents[agent_name]
            
            try:
                result = await agent.process(
                    message=request.message,
                    context=request.context or {},
                    config=request.config or {}
                )
                
                response = ChatResponse(
                    agent_name=agent_name,
                    response=result.get("response", ""),
                    metadata=result.get("metadata", {}),
                    success=True
                )
                
                # 缓存响应（高优先级，较短TTL）
                if cache_manager._initialized:
                    background_tasks.add_task(
                        _cache_response,
                        cache_key,
                        response,
                        ttl=1800,  # 30分钟
                        priority=2  # 中等优先级
                    )
                
                return response
                
            except Exception as e:
                logger.error(f"智能体 {agent_name} 处理失败: {e}")
                raise handle_secure_error(e, security_context)
                
        except Exception as e:
            if isinstance(e, HTTPException):
                raise e
            
            error = handle_secure_error(e, security_context)
            raise error.to_http_exception()
    
    async def _cache_response(
        cache_key: str, 
        response: ChatResponse, 
        ttl: Optional[float] = None,
        priority: int = 1
    ):
        """缓存响应（后台任务）"""
        try:
            await cache_manager.set(cache_key, response, ttl=ttl, priority=priority)
        except Exception as e:
            logger.warning(f"缓存响应失败: {e}")
    
    return router


def create_agent_router(agents: Dict[str, Any]) -> APIRouter:
    """创建智能体管理路由"""
    
    router = APIRouter(tags=["agents"])
    cache_manager = get_improved_cache_manager()
    
    @router.get("/agents", response_model=List[AgentInfo])
    async def list_agents(
        http_request: Request,
        current_user: Dict[str, Any] = Depends(get_current_user)
    ):
        """获取可用智能体列表"""
        
        try:
            # 构建安全上下文
            security_context = {
                "client_ip": getattr(http_request.state, "client_ip", None),
                "user_id": current_user.get("user_id"),
                "operation": "list_agents"
            }
            
            cache_key = "agents:list"
            
            # 尝试从缓存获取
            if cache_manager._initialized:
                try:
                    cached_agents = await cache_manager.get(cache_key)
                    if cached_agents:
                        return cached_agents
                except Exception as e:
                    logger.warning(f"缓存获取失败: {e}")
            
            # 构建智能体信息
            agent_list = []
            for name, agent in agents.items():
                try:
                    agent_info = AgentInfo(
                        name=name,
                        type=getattr(agent, 'agent_type', 'unknown'),
                        description=getattr(agent, 'description', ''),
                        status="active",
                        capabilities=getattr(agent, 'capabilities', [])
                    )
                    agent_list.append(agent_info)
                except Exception as e:
                    logger.warning(f"获取智能体 {name} 信息失败: {e}")
            
            # 缓存结果（低优先级，较长TTL）
            if cache_manager._initialized:
                try:
                    await cache_manager.set(
                        cache_key, 
                        agent_list, 
                        ttl=3600,  # 1小时
                        priority=1  # 低优先级
                    )
                except Exception as e:
                    logger.warning(f"缓存设置失败: {e}")
            
            return agent_list
            
        except Exception as e:
            security_context = {
                "client_ip": getattr(http_request.state, "client_ip", None),
                "user_id": current_user.get("user_id"),
                "operation": "list_agents"
            }
            
            error = handle_secure_error(e, security_context)
            raise error.to_http_exception()
    
    return router


def create_health_router(agents: Dict[str, Any]) -> APIRouter:
    """创建健康检查路由"""
    
    router = APIRouter(tags=["health"])
    cache_manager = get_improved_cache_manager()
    
    @router.get("/health", response_model=HealthResponse)
    async def health_check(http_request: Request):
        """健康检查"""
        
        try:
            # 构建安全上下文
            security_context = {
                "client_ip": getattr(http_request.state, "client_ip", None),
                "operation": "health_check"
            }
            
            cache_key = "health:status"
            
            # 尝试从缓存获取
            if cache_manager._initialized:
                try:
                    cached_health = await cache_manager.get(cache_key)
                    if cached_health:
                        return cached_health
                except Exception as e:
                    logger.warning(f"健康检查缓存获取失败: {e}")
            
            # 检查智能体状态
            agent_statuses = []
            for name, agent in agents.items():
                try:
                    # 简单的健康检查
                    status = "active" if hasattr(agent, 'process') else "inactive"
                    agent_statuses.append({
                        "name": name,
                        "status": status,
                        "type": getattr(agent, 'agent_type', 'unknown')
                    })
                except Exception as e:
                    logger.warning(f"检查智能体 {name} 状态失败: {e}")
                    agent_statuses.append({
                        "name": name,
                        "status": "error",
                        "type": "unknown"
                    })
            
            health_response = HealthResponse(
                status="healthy",
                agents=agent_statuses,
                timestamp=datetime.now().isoformat(),
                version="1.0.0"
            )
            
            # 缓存结果（低优先级，短TTL）
            if cache_manager._initialized:
                try:
                    await cache_manager.set(
                        cache_key, 
                        health_response, 
                        ttl=30,  # 30秒
                        priority=1  # 低优先级
                    )
                except Exception as e:
                    logger.warning(f"健康检查缓存设置失败: {e}")
            
            return health_response
            
        except Exception as e:
            security_context = {
                "client_ip": getattr(http_request.state, "client_ip", None),
                "operation": "health_check"
            }
            
            error = handle_secure_error(e, security_context)
            raise error.to_http_exception()
    
    return router