"""模型响应数据类定义"""

from dataclasses import dataclass, field
from typing import Dict, Any, Optional


@dataclass
class ModelResponse:
    """模型响应数据类
    
    统一封装各种模型提供商的响应数据。
    """
    
    # 核心响应内容
    content: str
    
    # 模型信息
    model: str
    provider: Optional[str] = None
    
    # Token使用统计
    prompt_tokens: int = 0
    completion_tokens: int = 0
    total_tokens: int = 0
    
    # 请求信息
    request_id: Optional[str] = None
    finish_reason: Optional[str] = None
    
    # 额外信息
    extra_info: Dict[str, Any] = field(default_factory=dict)
    
    # 兼容性字段（用于向后兼容）
    usage: Optional[Dict[str, Any]] = None
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    def __post_init__(self):
        """初始化后处理，确保数据一致性"""
        # 如果提供了usage字段，同步到对应的token字段
        if self.usage:
            self.prompt_tokens = self.usage.get('prompt_tokens', self.prompt_tokens)
            self.completion_tokens = self.usage.get('completion_tokens', self.completion_tokens)
            self.total_tokens = self.usage.get('total_tokens', self.total_tokens)
        
        # 如果没有设置total_tokens，自动计算
        if self.total_tokens == 0 and (self.prompt_tokens > 0 or self.completion_tokens > 0):
            self.total_tokens = self.prompt_tokens + self.completion_tokens
    
    @property
    def token_usage(self) -> Dict[str, int]:
        """获取token使用统计"""
        return {
            'prompt_tokens': self.prompt_tokens,
            'completion_tokens': self.completion_tokens,
            'total_tokens': self.total_tokens
        }
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典格式"""
        return {
            'content': self.content,
            'model': self.model,
            'provider': self.provider,
            'prompt_tokens': self.prompt_tokens,
            'completion_tokens': self.completion_tokens,
            'total_tokens': self.total_tokens,
            'request_id': self.request_id,
            'finish_reason': self.finish_reason,
            'extra_info': self.extra_info,
            'usage': self.token_usage,
            'metadata': self.metadata
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "ModelResponse":
        """从字典创建响应对象"""
        return cls(**data)
    
    def __str__(self) -> str:
        """字符串表示"""
        return f"ModelResponse(content='{self.content[:50]}...', model='{self.model}', tokens={self.total_tokens})"
    
    def __repr__(self) -> str:
        """详细字符串表示"""
        return (f"ModelResponse(content='{self.content}', model='{self.model}', "
                f"provider='{self.provider}', tokens={self.total_tokens})")