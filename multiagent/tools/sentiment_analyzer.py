"""Sentiment analysis tool for MultiAgent-Flow."""

import asyncio
import re
from typing import Any, Dict, List, Optional, Tuple
import logging
from dataclasses import dataclass
from enum import Enum

from .base import BaseTool


class SentimentLabel(Enum):
    """Sentiment labels."""
    POSITIVE = "positive"
    NEGATIVE = "negative"
    NEUTRAL = "neutral"


@dataclass
class SentimentResult:
    """Sentiment analysis result."""
    label: SentimentLabel
    score: float
    confidence: float
    details: Dict[str, Any]


class SentimentAnalyzer(BaseTool):
    """Sentiment analysis tool for Chinese text."""
    
    def __init__(self, config: Dict[str, Any] = None):
        """Initialize sentiment analyzer.
        
        Args:
            config: Sentiment analyzer configuration
        """
        super().__init__(config)
        
        # Configuration
        self.threshold_positive = self.config.get('threshold_positive', 0.1)
        self.threshold_negative = self.config.get('threshold_negative', -0.1)
        self.use_intensity_modifiers = self.config.get('use_intensity_modifiers', True)
        self.use_negation_detection = self.config.get('use_negation_detection', True)
        
        # Sentiment lexicons
        self.positive_words = {
            '好', '棒', '优秀', '满意', '喜欢', '赞', '不错', '完美', '出色', '杰出',
            '高兴', '开心', '快乐', '愉快', '舒服', '舒适', '方便', '简单', '容易',
            '成功', '顺利', '有效', '有用', '帮助', '支持', '感谢', '谢谢', '赞美',
            '推荐', '值得', '超值', '划算', '便宜', '实惠', '质量好', '服务好',
            '漂亮', '美丽', '精彩', '惊艳', '震撼', '感动', '温暖', '贴心', '周到',
            '专业', '可靠', '稳定', '安全', '放心', '信任', '满足', '惊喜', '兴奋'
        }
        
        self.negative_words = {
            '差', '糟糕', '失望', '不满', '讨厌', '烂', '问题', '错误', '故障', '投诉',
            '生气', '愤怒', '恼火', '烦躁', '不爽', '郁闷', '沮丧', '难过', '痛苦',
            '困难', '复杂', '麻烦', '不便', '不好', '不行', '失败', '无效', '没用',
            '贵', '昂贵', '不值', '浪费', '质量差', '服务差', '态度差', '慢', '延迟',
            '丑陋', '恶心', '恐怖', '可怕', '危险', '不安全', '不可靠', '欺骗', '虚假'
        }
        
        # Intensity modifiers
        self.intensity_modifiers = {
            '非常': 1.5, '很': 1.3, '特别': 1.4, '极其': 1.6, '超级': 1.5,
            '相当': 1.2, '十分': 1.4, '格外': 1.3, '异常': 1.5, '极度': 1.6,
            '有点': 0.7, '稍微': 0.6, '略微': 0.6, '还算': 0.8, '比较': 0.9,
            '稍': 0.6, '略': 0.6, '些许': 0.5, '一点': 0.7, '一些': 0.8
        }
        
        # Negation words
        self.negation_words = {'不', '没', '无', '非', '未', '别', '勿', '莫', '否'}
        
        # Emotional expressions
        self.emotional_patterns = {
            r'[哈]{2,}': 0.5,  # 哈哈哈
            r'[呵]{2,}': 0.3,  # 呵呵呵
            r'[嘿]{2,}': 0.4,  # 嘿嘿嘿
            r'[嘻]{2,}': 0.5,  # 嘻嘻嘻
            r'[唉]{1,}': -0.4, # 唉
            r'[呜]{2,}': -0.6, # 呜呜呜
            r'[555]{1,}': -0.7, # 555
            r'[T_T|TT|QQ]': -0.5, # 哭脸表情
            r'[:：][)）]': 0.3,  # 笑脸
            r'[:：][(（]': -0.3, # 哭脸
        }
        
        # Punctuation sentiment
        self.punctuation_sentiment = {
            '!': 0.1, '！': 0.1,  # 感叹号增加情感强度
            '?': 0.0, '？': 0.0,  # 问号中性
            '...': -0.1, '…': -0.1,  # 省略号略微消极
        }
    
    async def initialize(self) -> None:
        """Initialize the sentiment analyzer."""
        if self._initialized:
            return
            
        self.logger.info("初始化情感分析器")
        
        # Load custom lexicons if configured
        custom_lexicons = self.config.get('custom_lexicons', {})
        if 'positive' in custom_lexicons:
            self.positive_words.update(custom_lexicons['positive'])
        if 'negative' in custom_lexicons:
            self.negative_words.update(custom_lexicons['negative'])
        
        self._initialized = True
        self.logger.info(f"情感分析器初始化完成，正面词汇: {len(self.positive_words)}, 负面词汇: {len(self.negative_words)}")
    
    async def cleanup(self) -> None:
        """Clean up sentiment analyzer resources."""
        self.logger.info("清理情感分析器资源")
        self._initialized = False
    
    async def execute(self, action: str, **kwargs) -> Dict[str, Any]:
        """Execute sentiment analysis operations.
        
        Args:
            action: Action to perform (analyze, batch_analyze)
            **kwargs: Action-specific parameters
            
        Returns:
            Analysis result
        """
        await self.initialize()
        
        if action == "analyze":
            text = kwargs.get('text', '')
            return await self.analyze_sentiment(text)
            
        elif action == "batch_analyze":
            texts = kwargs.get('texts', [])
            return await self.batch_analyze_sentiment(texts)
            
        elif action == "analyze_emotion":
            text = kwargs.get('text', '')
            return await self.analyze_emotion(text)
            
        else:
            raise ValueError(f"不支持的操作: {action}")
    
    async def analyze_sentiment(self, text: str) -> Dict[str, Any]:
        """Analyze sentiment of text.
        
        Args:
            text: Text to analyze
            
        Returns:
            Sentiment analysis result
        """
        if not text.strip():
            return {
                "label": SentimentLabel.NEUTRAL.value,
                "score": 0.0,
                "confidence": 0.0,
                "details": {"reason": "空文本"}
            }
        
        # Preprocess text
        processed_text = await self._preprocess_text(text)
        
        # Calculate sentiment score
        sentiment_score = await self._calculate_sentiment_score(processed_text, text)
        
        # Determine label
        if sentiment_score > self.threshold_positive:
            label = SentimentLabel.POSITIVE
        elif sentiment_score < self.threshold_negative:
            label = SentimentLabel.NEGATIVE
        else:
            label = SentimentLabel.NEUTRAL
        
        # Calculate confidence
        confidence = await self._calculate_confidence(sentiment_score)
        
        # Get analysis details
        details = await self._get_analysis_details(processed_text, text, sentiment_score)
        
        result = {
            "label": label.value,
            "score": sentiment_score,
            "confidence": confidence,
            "details": details
        }
        
        self.logger.debug(f"情感分析结果: {text[:50]}... -> {label.value} ({sentiment_score:.3f})")
        return result
    
    async def batch_analyze_sentiment(self, texts: List[str]) -> Dict[str, Any]:
        """Analyze sentiment of multiple texts.
        
        Args:
            texts: List of texts to analyze
            
        Returns:
            Batch analysis results
        """
        results = []
        
        for i, text in enumerate(texts):
            try:
                result = await self.analyze_sentiment(text)
                result['index'] = i
                results.append(result)
            except Exception as e:
                self.logger.error(f"批量分析第 {i} 项失败: {e}")
                results.append({
                    "index": i,
                    "label": SentimentLabel.NEUTRAL.value,
                    "score": 0.0,
                    "confidence": 0.0,
                    "details": {"error": str(e)}
                })
        
        # Calculate summary statistics
        positive_count = sum(1 for r in results if r['label'] == SentimentLabel.POSITIVE.value)
        negative_count = sum(1 for r in results if r['label'] == SentimentLabel.NEGATIVE.value)
        neutral_count = sum(1 for r in results if r['label'] == SentimentLabel.NEUTRAL.value)
        
        avg_score = sum(r['score'] for r in results) / len(results) if results else 0.0
        
        return {
            "results": results,
            "summary": {
                "total": len(results),
                "positive": positive_count,
                "negative": negative_count,
                "neutral": neutral_count,
                "average_score": avg_score
            }
        }
    
    async def analyze_emotion(self, text: str) -> Dict[str, Any]:
        """Analyze emotional expressions in text.
        
        Args:
            text: Text to analyze
            
        Returns:
            Emotion analysis result
        """
        emotions = {
            "joy": 0.0,      # 喜悦
            "anger": 0.0,    # 愤怒
            "sadness": 0.0,  # 悲伤
            "fear": 0.0,     # 恐惧
            "surprise": 0.0, # 惊讶
            "disgust": 0.0   # 厌恶
        }
        
        # Joy indicators
        joy_words = {'高兴', '开心', '快乐', '愉快', '兴奋', '惊喜', '满足', '幸福'}
        for word in joy_words:
            if word in text:
                emotions["joy"] += 0.3
        
        # Anger indicators
        anger_words = {'生气', '愤怒', '恼火', '烦躁', '不爽', '气愤', '暴怒'}
        for word in anger_words:
            if word in text:
                emotions["anger"] += 0.3
        
        # Sadness indicators
        sadness_words = {'难过', '伤心', '沮丧', '郁闷', '失落', '痛苦', '悲伤'}
        for word in sadness_words:
            if word in text:
                emotions["sadness"] += 0.3
        
        # Fear indicators
        fear_words = {'害怕', '恐惧', '担心', '忧虑', '紧张', '不安', '焦虑'}
        for word in fear_words:
            if word in text:
                emotions["fear"] += 0.3
        
        # Surprise indicators
        surprise_words = {'惊讶', '震惊', '意外', '没想到', '想不到', '竟然'}
        for word in surprise_words:
            if word in text:
                emotions["surprise"] += 0.3
        
        # Disgust indicators
        disgust_words = {'恶心', '厌恶', '讨厌', '反感', '恶心', '呕吐'}
        for word in disgust_words:
            if word in text:
                emotions["disgust"] += 0.3
        
        # Normalize scores
        max_score = max(emotions.values()) if any(emotions.values()) else 1.0
        if max_score > 1.0:
            emotions = {k: v / max_score for k, v in emotions.items()}
        
        # Find dominant emotion
        dominant_emotion = max(emotions.items(), key=lambda x: x[1])
        
        return {
            "emotions": emotions,
            "dominant_emotion": dominant_emotion[0],
            "dominant_score": dominant_emotion[1]
        }
    
    async def _preprocess_text(self, text: str) -> str:
        """Preprocess text for analysis.
        
        Args:
            text: Raw text
            
        Returns:
            Processed text
        """
        # Remove extra whitespace
        text = re.sub(r'\s+', ' ', text.strip())
        
        # Normalize punctuation
        text = text.replace('！', '!').replace('？', '?').replace('，', ',')
        
        return text
    
    async def _calculate_sentiment_score(self, processed_text: str, original_text: str) -> float:
        """Calculate sentiment score for text.
        
        Args:
            processed_text: Preprocessed text
            original_text: Original text
            
        Returns:
            Sentiment score
        """
        score = 0.0
        words = list(processed_text)
        
        i = 0
        while i < len(words):
            word = words[i]
            
            # Check for sentiment words
            word_score = 0.0
            if word in self.positive_words:
                word_score = 1.0
            elif word in self.negative_words:
                word_score = -1.0
            
            if word_score != 0.0:
                # Apply intensity modifiers
                if self.use_intensity_modifiers and i > 0:
                    prev_word = words[i-1]
                    if prev_word in self.intensity_modifiers:
                        word_score *= self.intensity_modifiers[prev_word]
                
                # Apply negation
                if self.use_negation_detection:
                    negation_found = False
                    # Check previous 3 words for negation
                    for j in range(max(0, i-3), i):
                        if words[j] in self.negation_words:
                            negation_found = True
                            break
                    
                    if negation_found:
                        word_score *= -0.8  # Reverse and reduce intensity
                
                score += word_score
            
            i += 1
        
        # Add emotional expression scores
        for pattern, pattern_score in self.emotional_patterns.items():
            matches = re.findall(pattern, original_text)
            score += len(matches) * pattern_score
        
        # Add punctuation sentiment
        for punct, punct_score in self.punctuation_sentiment.items():
            count = original_text.count(punct)
            score += count * punct_score
        
        # Normalize by text length (prevent very long texts from dominating)
        text_length = len(processed_text)
        if text_length > 0:
            score = score / (1 + text_length / 100)  # Soft normalization
        
        return score
    
    async def _calculate_confidence(self, sentiment_score: float) -> float:
        """Calculate confidence score.
        
        Args:
            sentiment_score: Sentiment score
            
        Returns:
            Confidence score (0-1)
        """
        # Confidence based on distance from neutral
        abs_score = abs(sentiment_score)
        
        if abs_score >= 1.0:
            return 0.9
        elif abs_score >= 0.5:
            return 0.7
        elif abs_score >= 0.2:
            return 0.5
        else:
            return 0.3
    
    async def _get_analysis_details(self, processed_text: str, original_text: str, 
                                  sentiment_score: float) -> Dict[str, Any]:
        """Get detailed analysis information.
        
        Args:
            processed_text: Processed text
            original_text: Original text
            sentiment_score: Calculated sentiment score
            
        Returns:
            Analysis details
        """
        details = {
            "text_length": len(original_text),
            "processed_length": len(processed_text),
            "positive_words_found": [],
            "negative_words_found": [],
            "intensity_modifiers_found": [],
            "negation_words_found": [],
            "emotional_expressions": [],
            "score_breakdown": {
                "word_sentiment": 0.0,
                "emotional_expressions": 0.0,
                "punctuation": 0.0
            }
        }
        
        # Find sentiment words
        words = list(processed_text)
        for word in words:
            if word in self.positive_words:
                details["positive_words_found"].append(word)
            elif word in self.negative_words:
                details["negative_words_found"].append(word)
            elif word in self.intensity_modifiers:
                details["intensity_modifiers_found"].append(word)
            elif word in self.negation_words:
                details["negation_words_found"].append(word)
        
        # Find emotional expressions
        for pattern in self.emotional_patterns:
            matches = re.findall(pattern, original_text)
            if matches:
                details["emotional_expressions"].extend(matches)
        
        return details