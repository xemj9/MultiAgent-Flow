"""中文文本处理工具。"""

import asyncio
import re
from typing import Any, Dict, List, Optional, Union
from dataclasses import dataclass

from .base import BaseTool
from .decorators import tool
from ..config.tool_config import ToolConfig, ToolType, ToolCategory
from ..utils.logging_config import get_logger


@dataclass
class TextProcessorConfig(ToolConfig):
    """文本处理工具配置"""
    enable_paddle: bool = False
    custom_dict_path: Optional[str] = None
    stop_words_path: Optional[str] = None
    max_text_length: int = 10000
    
    def __post_init__(self):
        super().__post_init__()
        self.tool_type = ToolType.TEXT_PROCESSING
        self.category = ToolCategory.CORE
        self.dependencies.required_packages = ["jieba"]
        self.dependencies.optional_packages = ["paddlepaddle", "paddlenlp"]
    
    async def _validate_tool_specific_config(self) -> None:
        """验证文本处理特定配置"""
        if self.max_text_length <= 0:
            raise ValueError("Max text length must be positive")
        
        # 验证文件路径
        if self.custom_dict_path:
            import os
            if not os.path.exists(self.custom_dict_path):
                raise ValueError(f"Custom dict file not found: {self.custom_dict_path}")
        
        if self.stop_words_path:
            import os
            if not os.path.exists(self.stop_words_path):
                raise ValueError(f"Stop words file not found: {self.stop_words_path}")


@tool(
    name="TextProcessor",
    description="中文文本处理工具，支持分词、词性标注、关键词提取等功能",
    version="2.0.0",
    author="MultiAgent-Flow Team",
    category="text_processing",
    tags=["nlp", "chinese", "text", "processing"],
    dependencies=["jieba"],
    config_class=TextProcessorConfig
)
class TextProcessor(BaseTool):
    """中文文本处理工具"""
    
    def __init__(self, config: Optional[TextProcessorConfig] = None, **kwargs):
        """初始化文本处理工具
        
        Args:
            config: 工具配置
            **kwargs: 其他参数
        """
        if config is None:
            config = TextProcessorConfig()
        
        super().__init__(name="TextProcessor", config=config)
        
        # 内部状态
        self._stop_words: set = set()
        self._custom_words: set = set()
        self._jieba_initialized = False
        self._paddle_initialized = False
        
        # 正则表达式模式
        self._patterns = {
            'email': re.compile(r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b'),
            'url': re.compile(r'http[s]?://(?:[a-zA-Z]|[0-9]|[$-_@.&+]|[!*\\(\\),]|(?:%[0-9a-fA-F][0-9a-fA-F]))+'),
            'phone': re.compile(r'1[3-9]\d{9}'),
            'chinese': re.compile(r'[\u4e00-\u9fff]+'),
            'english': re.compile(r'[a-zA-Z]+'),
            'number': re.compile(r'\d+')
        }
    
    async def _validate_tool_specific_config(self) -> None:
        """验证工具特定配置"""
        config = self.config
        if config.max_text_length <= 0:
            raise ValueError("Max text length must be positive")
    
    async def _setup(self) -> None:
        """设置工具"""
        try:
            # 初始化jieba
            import jieba
            
            # 设置自定义词典
            if self.config.custom_dict_path:
                jieba.load_userdict(self.config.custom_dict_path)
                self.logger.info(f"Loaded custom dictionary: {self.config.custom_dict_path}")
            
            # 加载停用词
            if self.config.stop_words_path:
                await self._load_stop_words(self.config.stop_words_path)
            
            # 初始化PaddlePaddle（如果启用）
            if self.config.enable_paddle:
                await self._init_paddle()
            
            self._jieba_initialized = True
            self.logger.info("TextProcessor setup completed")
            
        except ImportError as e:
            raise ImportError(f"Required package not found: {e}")
        except Exception as e:
            raise RuntimeError(f"TextProcessor setup failed: {e}")
    
    async def _load_stop_words(self, file_path: str) -> None:
        """加载停用词"""
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                self._stop_words = {line.strip() for line in f if line.strip()}
            self.logger.info(f"Loaded {len(self._stop_words)} stop words")
        except Exception as e:
            self.logger.warning(f"Failed to load stop words: {e}")
    
    async def _init_paddle(self) -> None:
        """初始化PaddlePaddle"""
        try:
            import paddle
            from paddlenlp import Taskflow
            
            # 初始化分词任务
            self._paddle_seg = Taskflow("word_segmentation")
            self._paddle_pos = Taskflow("pos_tagging")
            self._paddle_ner = Taskflow("ner")
            
            self._paddle_initialized = True
            self.logger.info("PaddlePaddle initialized successfully")
            
        except ImportError:
            self.logger.warning("PaddlePaddle not available, using jieba only")
        except Exception as e:
            self.logger.warning(f"PaddlePaddle initialization failed: {e}")
    
    async def _tool_health_check(self) -> bool:
        """工具健康检查"""
        try:
            # 检查jieba是否可用
            if not self._jieba_initialized:
                return False
            
            # 简单测试
            test_result = await self.segment("测试文本")
            return len(test_result) > 0
            
        except Exception:
            return False
    
    def _get_parameter_schema(self) -> Dict[str, Any]:
        """获取参数模式"""
        return {
            "type": "object",
            "properties": {
                "text": {
                    "type": "string",
                    "description": "要处理的文本",
                    "maxLength": self.config.max_text_length
                },
                "method": {
                    "type": "string",
                    "enum": ["segment", "pos_tag", "extract_keywords", "extract_entities", "clean"],
                    "description": "处理方法"
                },
                "options": {
                    "type": "object",
                    "description": "处理选项"
                }
            },
            "required": ["text", "method"]
        }
    
    async def validate_parameters(self, **kwargs) -> bool:
        """验证参数"""
        text = kwargs.get('text', '')
        method = kwargs.get('method', '')
        
        # 检查文本长度
        if len(text) > self.config.max_text_length:
            self.logger.error(f"Text too long: {len(text)} > {self.config.max_text_length}")
            return False
        
        # 检查方法
        valid_methods = ["segment", "pos_tag", "extract_keywords", "extract_entities", "clean"]
        if method not in valid_methods:
            self.logger.error(f"Invalid method: {method}")
            return False
        
        return True
    
    async def execute(self, **kwargs) -> Any:
        """执行文本处理
        
        Args:
            text: 要处理的文本
            method: 处理方法 (segment, pos_tag, extract_keywords, extract_entities, clean)
            options: 处理选项
            
        Returns:
            处理结果
        """
        text = kwargs.get('text', '')
        method = kwargs.get('method', 'segment')
        options = kwargs.get('options', {})
        
        if method == "segment":
            return await self.segment(text, **options)
        elif method == "pos_tag":
            return await self.pos_tag(text, **options)
        elif method == "extract_keywords":
            return await self.extract_keywords(text, **options)
        elif method == "extract_entities":
            return await self.extract_entities(text, **options)
        elif method == "clean":
            return await self.clean_text(text, **options)
        else:
            raise ValueError(f"Unknown method: {method}")
    
    async def segment(self, text: str, use_paddle: bool = None, cut_all: bool = False) -> List[str]:
        """分词
        
        Args:
            text: 输入文本
            use_paddle: 是否使用PaddlePaddle
            cut_all: 是否全模式分词
            
        Returns:
            分词结果列表
        """
        if use_paddle is None:
            use_paddle = self.config.enable_paddle and self._paddle_initialized
        
        if use_paddle and self._paddle_initialized:
            try:
                result = self._paddle_seg(text)
                return result[0] if isinstance(result, list) and result else []
            except Exception as e:
                self.logger.warning(f"PaddlePaddle segmentation failed, fallback to jieba: {e}")
        
        # 使用jieba分词
        import jieba
        words = list(jieba.cut(text, cut_all=cut_all))
        
        # 过滤停用词
        if self._stop_words:
            words = [word for word in words if word not in self._stop_words]
        
        return words
    
    async def pos_tag(self, text: str, use_paddle: bool = None) -> List[tuple]:
        """词性标注
        
        Args:
            text: 输入文本
            use_paddle: 是否使用PaddlePaddle
            
        Returns:
            (词, 词性) 元组列表
        """
        if use_paddle is None:
            use_paddle = self.config.enable_paddle and self._paddle_initialized
        
        if use_paddle and self._paddle_initialized:
            try:
                result = self._paddle_pos(text)
                if isinstance(result, list) and result:
                    return [(item['word'], item['pos']) for item in result[0]]
            except Exception as e:
                self.logger.warning(f"PaddlePaddle POS tagging failed, fallback to jieba: {e}")
        
        # 使用jieba词性标注
        import jieba.posseg as pseg
        return [(word, flag) for word, flag in pseg.cut(text)]
    
    async def extract_keywords(self, text: str, topk: int = 10, method: str = "tfidf") -> List[tuple]:
        """关键词提取
        
        Args:
            text: 输入文本
            topk: 返回关键词数量
            method: 提取方法 (tfidf, textrank)
            
        Returns:
            (关键词, 权重) 元组列表
        """
        import jieba.analyse
        
        if method == "tfidf":
            keywords = jieba.analyse.extract_tags(text, topK=topk, withWeight=True)
        elif method == "textrank":
            keywords = jieba.analyse.textrank(text, topK=topk, withWeight=True)
        else:
            raise ValueError(f"Unknown keyword extraction method: {method}")
        
        return keywords
    
    async def extract_entities(self, text: str, use_paddle: bool = None) -> List[Dict[str, Any]]:
        """实体识别
        
        Args:
            text: 输入文本
            use_paddle: 是否使用PaddlePaddle
            
        Returns:
            实体信息列表
        """
        if use_paddle is None:
            use_paddle = self.config.enable_paddle and self._paddle_initialized
        
        if use_paddle and self._paddle_initialized:
            try:
                result = self._paddle_ner(text)
                if isinstance(result, list) and result:
                    return result[0]
            except Exception as e:
                self.logger.warning(f"PaddlePaddle NER failed: {e}")
        
        # 简单的正则表达式实体识别
        entities = []
        
        # 提取邮箱
        for match in self._patterns['email'].finditer(text):
            entities.append({
                'word': match.group(),
                'label': 'EMAIL',
                'start': match.start(),
                'end': match.end()
            })
        
        # 提取URL
        for match in self._patterns['url'].finditer(text):
            entities.append({
                'word': match.group(),
                'label': 'URL',
                'start': match.start(),
                'end': match.end()
            })
        
        # 提取手机号
        for match in self._patterns['phone'].finditer(text):
            entities.append({
                'word': match.group(),
                'label': 'PHONE',
                'start': match.start(),
                'end': match.end()
            })
        
        return entities
    
    async def clean_text(self, text: str, remove_patterns: List[str] = None) -> str:
        """文本清理
        
        Args:
            text: 输入文本
            remove_patterns: 要移除的模式列表
            
        Returns:
            清理后的文本
        """
        cleaned_text = text
        
        # 默认清理模式
        default_patterns = ['email', 'url'] if remove_patterns is None else remove_patterns
        
        for pattern_name in default_patterns:
            if pattern_name in self._patterns:
                cleaned_text = self._patterns[pattern_name].sub('', cleaned_text)
        
        # 移除多余空白
        cleaned_text = re.sub(r'\s+', ' ', cleaned_text).strip()
        
        return cleaned_text
    
    async def _cleanup_resources(self) -> None:
        """清理资源"""
        self._stop_words.clear()
        self._custom_words.clear()
        self._jieba_initialized = False
        self._paddle_initialized = False
        
        # 清理PaddlePaddle资源
        if hasattr(self, '_paddle_seg'):
            del self._paddle_seg
        if hasattr(self, '_paddle_pos'):
            del self._paddle_pos
        if hasattr(self, '_paddle_ner'):
            del self._paddle_ner