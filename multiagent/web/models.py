"""
Web API 数据模型
"""

from typing import Optional, Dict, Any, List
from pydantic import BaseModel, Field
from enum import Enum

class AgentType(str, Enum):
    """智能体类型枚举"""
    CHINESE = "chinese"
    BUSINESS = "business"
    EDUCATION = "education"
    CUSTOMER_SERVICE = "customer_service"

class ChatRequest(BaseModel):
    """聊天请求模型"""
    message: str = Field(..., description="用户消息", min_length=1, max_length=10000)
    agent_type: AgentType = Field(default=AgentType.CHINESE, description="智能体类型")
    session_id: Optional[str] = Field(None, description="会话ID")
    context: Optional[Dict[str, Any]] = Field(None, description="上下文信息")
    
    class Config:
        json_schema_extra = {
            "example": {
                "message": "你好，请帮我分析一下市场趋势",
                "agent_type": "chinese",
                "session_id": "session_123",
                "context": {"user_id": "user_456"}
            }
        }

class ChatResponse(BaseModel):
    """聊天响应模型"""
    response: str = Field(..., description="智能体回复")
    agent_type: str = Field(..., description="处理的智能体类型")
    session_id: Optional[str] = Field(None, description="会话ID")
    processing_time: float = Field(..., description="处理时间（秒）")
    success: bool = Field(..., description="处理是否成功")
    error: Optional[str] = Field(None, description="错误信息")
    
    class Config:
        json_schema_extra = {
            "example": {
                "response": "您好！我来帮您分析市场趋势...",
                "agent_type": "chinese",
                "session_id": "session_123",
                "processing_time": 1.23,
                "success": True,
                "error": None
            }
        }

class AgentStatus(BaseModel):
    """智能体状态模型"""
    name: str = Field(..., description="智能体名称")
    type: str = Field(..., description="智能体类型")
    status: str = Field(..., description="状态：active/inactive/error")
    last_used: Optional[str] = Field(None, description="最后使用时间")
    total_requests: int = Field(default=0, description="总请求数")
    
class HealthResponse(BaseModel):
    """健康检查响应模型"""
    status: str = Field(..., description="服务状态")
    agents: List[AgentStatus] = Field(..., description="智能体状态列表")
    uptime: float = Field(..., description="运行时间（秒）")
    version: str = Field(..., description="版本号")