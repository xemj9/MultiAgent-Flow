"""
认证和授权中间件
"""

import jwt
import time
from typing import Optional, Dict, Any
from fastapi import HTTPException, Request, Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
import logging

from ..config.unified_config import get_config_manager
from ..utils.error_handler import create_auth_error, create_validation_error, handle_error

logger = logging.getLogger(__name__)

security = HTTPBearer(auto_error=False)


def get_auth_config() -> Dict[str, Any]:
    """获取认证配置"""
    config = get_config_manager()
    return config.get_all_with_prefix("auth")


def create_jwt_token(user_data: Dict[str, Any]) -> str:
    """创建 JWT token
    
    Args:
        user_data: 用户数据
        
    Returns:
        JWT token 字符串
        
    Raises:
        UnifiedError: 创建token失败时抛出
    """
    try:
        auth_config = get_auth_config()
        
        payload = {
            "user_data": user_data,
            "exp": time.time() + (auth_config.get("jwt_expiration_hours", 24) * 3600),
            "iat": time.time()
        }
        return jwt.encode(payload, auth_config.get("jwt_secret", "change-me"), algorithm="HS256")
    
    except Exception as e:
        unified_error = create_auth_error(
            f"创建JWT token失败: {str(e)}",
            details={"user_data": user_data}
        )
        raise unified_error


def verify_jwt_token(token: str) -> Dict[str, Any]:
    """验证 JWT token
    
    Args:
        token: JWT token 字符串
        
    Returns:
        解码后的用户数据
        
    Raises:
        UnifiedError: 认证失败时抛出
    """
    auth_config = get_auth_config()
    
    try:
        payload = jwt.decode(token, auth_config.get("jwt_secret", "change-me"), algorithms=["HS256"])
        return payload.get("user_data", {})
    except jwt.ExpiredSignatureError:
        raise create_auth_error("Token 已过期")
    except jwt.InvalidTokenError:
        raise create_auth_error("无效的 Token")
    except Exception as e:
        raise create_auth_error(f"Token验证失败: {str(e)}")


def verify_api_key(api_key: str) -> bool:
    """验证 API Key
    
    Args:
        api_key: API Key 字符串
        
    Returns:
        验证结果
    """
    try:
        auth_config = get_auth_config()
        valid_api_keys = auth_config.get("api_keys", [])
        
        if not valid_api_keys:
            logger.warning("未配置有效的 API Keys")
            return False
        
        return api_key in valid_api_keys
    
    except Exception as e:
        handle_error(e, {"operation": "verify_api_key"})
        return False


async def get_current_user(
    request: Request,
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(security)
) -> Dict[str, Any]:
    """获取当前用户信息
    
    Args:
        request: FastAPI请求对象
        credentials: HTTP认证凭据
        
    Returns:
        用户信息字典
        
    Raises:
        HTTPException: 认证失败时抛出
    """
    try:
        if not credentials:
            raise create_auth_error("缺少认证凭据")
        
        token = credentials.credentials
        
        # 尝试JWT验证
        try:
            user_data = verify_jwt_token(token)
            # 将用户信息存储到请求状态中
            request.state.user_id = user_data.get("user_id")
            return user_data
        except Exception:
            # JWT验证失败，尝试API Key验证
            if verify_api_key(token):
                api_user = {
                    "user_id": "api_user",
                    "role": "api",
                    "auth_type": "api_key"
                }
                request.state.user_id = api_user["user_id"]
                return api_user
            else:
                raise create_auth_error("无效的认证凭据")
    
    except Exception as e:
        if hasattr(e, 'to_http_exception'):
            raise e.to_http_exception()
        else:
            unified_error = handle_error(e, {
                "operation": "get_current_user",
                "request_path": str(request.url.path)
            })
            raise unified_error.to_http_exception()


async def require_auth(current_user: Dict[str, Any] = Depends(get_current_user)) -> Dict[str, Any]:
    """要求认证的依赖项
    
    Args:
        current_user: 当前用户信息
        
    Returns:
        用户信息
    """
    return current_user


async def require_admin(current_user: Dict[str, Any] = Depends(get_current_user)) -> Dict[str, Any]:
    """要求管理员权限的依赖项
    
    Args:
        current_user: 当前用户信息
        
    Returns:
        用户信息
        
    Raises:
        HTTPException: 权限不足时抛出 403 错误
    """
    try:
        if current_user.get("role") not in ["admin", "api"]:
            raise create_auth_error(
                "权限不足：需要管理员权限",
                details={"user_role": current_user.get("role"), "required_roles": ["admin", "api"]}
            )
        return current_user
    
    except Exception as e:
        if hasattr(e, 'to_http_exception'):
            raise e.to_http_exception()
        else:
            unified_error = handle_error(e, {"operation": "require_admin"})
            raise unified_error.to_http_exception()


def get_rate_limit_key(request: Request, user: Dict[str, Any]) -> str:
    """获取速率限制的键
    
    Args:
        request: FastAPI 请求对象
        user: 用户信息
        
    Returns:
        速率限制键
    """
    if user.get("role") == "api":
        return f"api:{user.get('api_key', 'unknown')}"
    elif user.get("user_id"):
        return f"user:{user['user_id']}"
    else:
        # 使用 IP 地址作为后备
        client_ip = request.client.host if request.client else "unknown"
        return f"ip:{client_ip}"