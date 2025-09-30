"""Model configuration classes."""

from dataclasses import dataclass, field
from typing import Dict, Any, Optional, List, Union
from enum import Enum
import warnings

from ..models.exceptions import ValidationError, ConfigurationError


class ModelProvider(Enum):
    """模型提供商枚举"""
    OPENAI = "openai"
    BAIDU_QIANFAN = "baidu_qianfan"
    BAIDU_AIP = "baidu_aip"
    DEEPSEEK = "deepseek"
    WENXIN = "wenxin"
    HUGGINGFACE = "huggingface"
    LOCAL = "local"


class ModelType(Enum):
    """模型类型枚举"""
    CHAT = "chat"
    COMPLETION = "completion"
    EMBEDDING = "embedding"
    IMAGE = "image"
    AUDIO = "audio"


@dataclass
class ModelConfig:
    """模型配置类"""
    
    # 基本信息
    provider: ModelProvider = ModelProvider.OPENAI
    model_name: str = "gpt-3.5-turbo"
    model_type: ModelType = ModelType.CHAT
    version: str = "latest"
    
    # API配置
    api_key: Optional[str] = None
    api_base: Optional[str] = None
    api_version: Optional[str] = None
    organization: Optional[str] = None
    
    # 生成参数
    temperature: float = 0.7
    max_tokens: int = 2000
    top_p: float = 1.0
    frequency_penalty: float = 0.0
    presence_penalty: float = 0.0
    stop_sequences: List[str] = field(default_factory=list)
    
    # 请求配置
    timeout: int = 30
    max_retries: int = 3
    retry_delay: float = 1.0
    
    # 批处理配置
    batch_size: int = 1
    max_concurrent_requests: int = 5
    
    # 缓存配置
    enable_cache: bool = True
    cache_ttl: int = 3600
    
    # 提供商特定配置
    provider_config: Dict[str, Any] = field(default_factory=dict)

    def __post_init__(self):
        """初始化后处理"""
        # 确保provider是ModelProvider枚举类型
        if isinstance(self.provider, str):
            try:
                self.provider = ModelProvider(self.provider)
            except ValueError:
                raise ValidationError(
                    f"Unsupported provider: {self.provider}",
                    field="provider",
                    value=self.provider,
                    constraint=f"Must be one of: {[p.value for p in ModelProvider]}"
                )
        
        # 设置默认模型名称（在验证之前）
        self._set_default_model_name()

    def validate(self, strict: bool = True) -> List[str]:
        """验证配置参数
        
        Args:
            strict: 是否严格模式，严格模式下遇到错误会抛出异常
            
        Returns:
            List[str]: 警告信息列表
            
        Raises:
            ValidationError: 严格模式下配置验证失败时抛出
        """
        warnings_list = []
        
        try:
            # 验证通用参数
            self._validate_common_params()
            
            # 验证提供商特定配置
            provider_warnings = self._validate_provider_config()
            warnings_list.extend(provider_warnings)
            
        except ValidationError:
            if strict:
                raise
            # 非严格模式下，将错误转为警告
            import sys
            exc_info = sys.exc_info()
            warnings_list.append(str(exc_info[1]))
        
        return warnings_list

    def _validate_common_params(self) -> None:
        """验证通用参数"""
        if not (0 <= self.temperature <= 2):
            raise ValidationError(
                "Temperature must be between 0 and 2",
                field="temperature",
                value=self.temperature,
                constraint="0 <= temperature <= 2"
            )
        
        if self.max_tokens <= 0:
            raise ValidationError(
                "Max tokens must be positive",
                field="max_tokens",
                value=self.max_tokens,
                constraint="max_tokens > 0"
            )
        
        if not (0 <= self.top_p <= 1):
            raise ValidationError(
                "Top-p must be between 0 and 1",
                field="top_p",
                value=self.top_p,
                constraint="0 <= top_p <= 1"
            )
        
        if self.timeout <= 0:
            raise ValidationError(
                "Timeout must be positive",
                field="timeout",
                value=self.timeout,
                constraint="timeout > 0"
            )
        
        if self.max_retries < 0:
            raise ValidationError(
                "Max retries must be non-negative",
                field="max_retries",
                value=self.max_retries,
                constraint="max_retries >= 0"
            )
        
        if self.retry_delay < 0:
            raise ValidationError(
                "Retry delay must be non-negative",
                field="retry_delay",
                value=self.retry_delay,
                constraint="retry_delay >= 0"
            )

    def _validate_provider_config(self) -> List[str]:
        """验证提供商特定配置
        
        Returns:
            List[str]: 警告信息列表
        """
        warnings_list = []
        
        if self.provider == ModelProvider.OPENAI:
            warnings_list.extend(self._validate_openai_config())
        elif self.provider == ModelProvider.BAIDU_QIANFAN:
            warnings_list.extend(self._validate_baidu_qianfan_config())
        elif self.provider == ModelProvider.BAIDU_AIP:
            warnings_list.extend(self._validate_baidu_aip_config())
        elif self.provider == ModelProvider.DEEPSEEK:
            warnings_list.extend(self._validate_deepseek_config())
        elif self.provider == ModelProvider.WENXIN:
            warnings_list.extend(self._validate_wenxin_config())
        
        return warnings_list

    def _validate_openai_config(self) -> List[str]:
        """验证OpenAI配置"""
        warnings = []
        
        if not self.api_key:
            raise ValidationError(
                "OpenAI requires api_key",
                field="api_key",
                value=None,
                constraint="api_key must be provided"
            )
        
        # 验证模型名称
        valid_models = [
            "gpt-3.5-turbo", "gpt-3.5-turbo-16k",
            "gpt-4", "gpt-4-32k", "gpt-4-turbo", "gpt-4o",
            "gpt-4o-mini", "text-davinci-003", "text-embedding-ada-002"
        ]
        
        if self.model_name not in valid_models:
            warnings.append(f"Model '{self.model_name}' may not be a valid OpenAI model. "
                          f"Valid models include: {', '.join(valid_models[:5])}...")
        
        return warnings

    def _validate_baidu_qianfan_config(self) -> List[str]:
        """验证百度千帆配置"""
        warnings = []
        
        if not self.api_key:
            raise ValidationError(
                "Baidu Qianfan requires api_key",
                field="api_key",
                value=None,
                constraint="api_key must be provided"
            )
        
        if not self.provider_config.get("secret_key"):
            raise ValidationError(
                "Baidu Qianfan requires secret_key in provider_config",
                field="provider_config.secret_key",
                value=None,
                constraint="secret_key must be provided in provider_config"
            )
        
        return warnings

    def _validate_baidu_aip_config(self) -> List[str]:
        """验证百度AIP配置"""
        warnings = []
        
        if not self.api_key:
            raise ValidationError(
                "Baidu AIP requires api_key",
                field="api_key",
                value=None,
                constraint="api_key must be provided"
            )
        
        return warnings

    def _validate_deepseek_config(self) -> List[str]:
        """验证DeepSeek配置"""
        warnings = []
        
        if not self.api_key:
            raise ValidationError(
                "DeepSeek requires api_key",
                field="api_key",
                value=None,
                constraint="api_key must be provided"
            )
        
        valid_models = ["deepseek-chat", "deepseek-coder"]
        if self.model_name not in valid_models:
            warnings.append(f"Model '{self.model_name}' may not be a valid DeepSeek model. "
                          f"Valid models: {', '.join(valid_models)}")
        
        return warnings

    def _validate_wenxin_config(self) -> List[str]:
        """验证文心一言配置"""
        warnings = []
        
        if not self.api_key:
            raise ValidationError(
                "Wenxin requires api_key",
                field="api_key",
                value=None,
                constraint="api_key must be provided"
            )
        
        if not self.provider_config.get("secret_key"):
            raise ValidationError(
                "Wenxin requires secret_key in provider_config",
                field="provider_config.secret_key",
                value=None,
                constraint="secret_key must be provided in provider_config"
            )
        
        return warnings

    def _set_default_model_name(self) -> None:
        """设置默认模型名称"""
        if self.model_name == "gpt-3.5-turbo":  # 默认值，需要根据provider调整
            if self.provider == ModelProvider.DEEPSEEK:
                self.model_name = "deepseek-chat"
            elif self.provider == ModelProvider.WENXIN:
                self.model_name = "ernie-bot-turbo"
            elif self.provider == ModelProvider.BAIDU_QIANFAN:
                self.model_name = "ernie-bot-turbo"
            elif self.provider == ModelProvider.BAIDU_AIP:
                self.model_name = "ernie-bot"

    def to_dict(self) -> Dict[str, Any]:
        """转换为字典"""
        return {
            "provider": self.provider.value,
            "model_name": self.model_name,
            "model_type": self.model_type.value,
            "version": self.version,
            "api_key": self.api_key,
            "api_base": self.api_base,
            "api_version": self.api_version,
            "organization": self.organization,
            "temperature": self.temperature,
            "max_tokens": self.max_tokens,
            "top_p": self.top_p,
            "frequency_penalty": self.frequency_penalty,
            "presence_penalty": self.presence_penalty,
            "stop_sequences": self.stop_sequences,
            "timeout": self.timeout,
            "max_retries": self.max_retries,
            "retry_delay": self.retry_delay,
            "batch_size": self.batch_size,
            "max_concurrent_requests": self.max_concurrent_requests,
            "enable_cache": self.enable_cache,
            "cache_ttl": self.cache_ttl,
            "provider_config": self.provider_config,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "ModelConfig":
        """从字典创建配置"""
        return cls(**data)

    def get_api_params(self) -> Dict[str, Any]:
        """获取API调用参数"""
        return {
            "temperature": self.temperature,
            "max_tokens": self.max_tokens,
            "top_p": self.top_p,
            "frequency_penalty": self.frequency_penalty,
            "presence_penalty": self.presence_penalty,
            "stop": self.stop_sequences if self.stop_sequences else None,
        }

    def get_headers(self) -> Dict[str, str]:
        """获取请求头"""
        headers = {"Content-Type": "application/json"}
        
        if self.provider == ModelProvider.OPENAI:
            headers["Authorization"] = f"Bearer {self.api_key}"
            if self.organization:
                headers["OpenAI-Organization"] = self.organization
        elif self.provider == ModelProvider.DEEPSEEK:
            headers["Authorization"] = f"Bearer {self.api_key}"
        
        return headers

    def get_endpoint_url(self) -> str:
        """获取API端点URL"""
        if self.api_base:
            return self.api_base
        
        return self._get_default_base_url()

    def _get_default_base_url(self) -> str:
        """获取默认的基础URL"""
        if self.provider == ModelProvider.OPENAI:
            return "https://api.openai.com/v1"
        elif self.provider == ModelProvider.DEEPSEEK:
            return "https://api.deepseek.com/v1"
        elif self.provider == ModelProvider.WENXIN:
            return "https://aip.baidubce.com/rpc/2.0/ai_custom/v1/wenxinworkshop"
        elif self.provider == ModelProvider.BAIDU_QIANFAN:
            return "https://aip.baidubce.com/rpc/2.0/ai_custom/v1/wenxinworkshop"
        elif self.provider == ModelProvider.BAIDU_AIP:
            return "https://aip.baidubce.com/rest/2.0/nlp"
        elif self.provider == ModelProvider.HUGGINGFACE:
            return "https://api-inference.huggingface.co"
        else:
            return "http://localhost:8000"