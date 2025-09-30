"""Chinese text processing utilities for MultiAgent-Flow."""

import re
import unicodedata
from typing import Dict, List, Optional, Tuple, Set
import logging
from dataclasses import dataclass
from collections import Counter


@dataclass
class TextStats:
    """Text statistics."""
    char_count: int
    word_count: int
    sentence_count: int
    paragraph_count: int
    chinese_char_count: int
    english_word_count: int
    punctuation_count: int


class ChineseTextProcessor:
    """Chinese text processing utilities."""
    
    def __init__(self):
        """Initialize Chinese text processor."""
        self.logger = logging.getLogger(__name__)
        self._initialized = False
        
        # Chinese punctuation mapping
        self.punctuation_map = {
            '，': ',', '。': '.', '！': '!', '？': '?', '：': ':', '；': ';',
            '"': '"', '"': '"', ''': "'", ''': "'", '（': '(', '）': ')',
            '【': '[', '】': ']', '《': '<', '》': '>', '「': '"', '」': '"',
            '『': "'", '』': "'", '〈': '<', '〉': '>', '〔': '[', '〕': ']'
        }
        
        # Reverse mapping for Chinese formatting
        self.chinese_punctuation_map = {v: k for k, v in self.punctuation_map.items()}
        
        # Common Chinese stop words
        self.stop_words = {
            '的', '了', '在', '是', '我', '有', '和', '就', '不', '人', '都', '一',
            '一个', '上', '也', '很', '到', '说', '要', '去', '你', '会', '着',
            '没有', '看', '好', '自己', '这', '那', '里', '就是', '他', '时候',
            '可以', '下', '对', '来', '用', '过', '她', '只', '想', '实在',
            '年', '得', '之', '它', '最', '在', '以', '时', '地', '们', '出',
            '为', '子', '后', '所', '多', '个', '把', '你们', '对于', '由于'
        }
        
        # Chinese character ranges
        self.chinese_char_pattern = re.compile(r'[\u4e00-\u9fff]')
        self.english_word_pattern = re.compile(r'[a-zA-Z]+')
        self.number_pattern = re.compile(r'\d+')
        
        # Sentence delimiters
        self.sentence_delimiters = {'。', '！', '？', '.', '!', '?', '；', ';'}
        
        # Common Chinese surnames for name detection
        self.common_surnames = {
            '王', '李', '张', '刘', '陈', '杨', '赵', '黄', '周', '吴',
            '徐', '孙', '胡', '朱', '高', '林', '何', '郭', '马', '罗',
            '梁', '宋', '郑', '谢', '韩', '唐', '冯', '于', '董', '萧'
        }
    
    async def initialize(self) -> None:
        """Initialize the text processor."""
        if self._initialized:
            return
            
        self.logger.info("初始化中文文本处理器")
        self._initialized = True
    
    async def cleanup(self) -> None:
        """Clean up resources."""
        self.logger.info("清理中文文本处理器资源")
        self._initialized = False
    
    def normalize_text(self, text: str) -> str:
        """Normalize Chinese text.
        
        Args:
            text: Input text
            
        Returns:
            Normalized text
        """
        if not text:
            return ""
        
        # Unicode normalization
        text = unicodedata.normalize('NFKC', text)
        
        # Remove extra whitespace
        text = re.sub(r'\s+', ' ', text.strip())
        
        # Normalize punctuation
        for chinese_punct, english_punct in self.punctuation_map.items():
            text = text.replace(chinese_punct, english_punct)
        
        return text
    
    def to_chinese_punctuation(self, text: str) -> str:
        """Convert English punctuation to Chinese.
        
        Args:
            text: Input text
            
        Returns:
            Text with Chinese punctuation
        """
        if not text:
            return ""
        
        for english_punct, chinese_punct in self.chinese_punctuation_map.items():
            text = text.replace(english_punct, chinese_punct)
        
        return text
    
    def segment_sentences(self, text: str) -> List[str]:
        """Segment text into sentences.
        
        Args:
            text: Input text
            
        Returns:
            List of sentences
        """
        if not text:
            return []
        
        # Split by sentence delimiters
        sentences = []
        current_sentence = ""
        
        for char in text:
            current_sentence += char
            if char in self.sentence_delimiters:
                sentence = current_sentence.strip()
                if sentence:
                    sentences.append(sentence)
                current_sentence = ""
        
        # Add remaining text as last sentence
        if current_sentence.strip():
            sentences.append(current_sentence.strip())
        
        return sentences
    
    def segment_paragraphs(self, text: str) -> List[str]:
        """Segment text into paragraphs.
        
        Args:
            text: Input text
            
        Returns:
            List of paragraphs
        """
        if not text:
            return []
        
        # Split by double newlines or multiple spaces
        paragraphs = re.split(r'\n\s*\n|\n{2,}', text)
        
        # Clean up paragraphs
        cleaned_paragraphs = []
        for para in paragraphs:
            para = para.strip()
            if para:
                cleaned_paragraphs.append(para)
        
        return cleaned_paragraphs
    
    def simple_tokenize(self, text: str, remove_stop_words: bool = False) -> List[str]:
        """Simple Chinese tokenization.
        
        Args:
            text: Input text
            remove_stop_words: Whether to remove stop words
            
        Returns:
            List of tokens
        """
        if not text:
            return []
        
        # Simple character-based tokenization for Chinese
        tokens = []
        current_word = ""
        
        for char in text:
            if self.chinese_char_pattern.match(char):
                # Chinese character - treat as individual token
                if current_word:
                    tokens.append(current_word)
                    current_word = ""
                tokens.append(char)
            elif char.isalpha():
                # English letter - accumulate into word
                current_word += char
            elif char.isdigit():
                # Number - accumulate
                current_word += char
            else:
                # Punctuation or space
                if current_word:
                    tokens.append(current_word)
                    current_word = ""
                if not char.isspace():
                    tokens.append(char)
        
        # Add final word if exists
        if current_word:
            tokens.append(current_word)
        
        # Remove stop words if requested
        if remove_stop_words:
            tokens = [token for token in tokens if token not in self.stop_words]
        
        return tokens
    
    def extract_keywords(self, text: str, top_k: int = 10, min_length: int = 1) -> List[Tuple[str, int]]:
        """Extract keywords from text.
        
        Args:
            text: Input text
            top_k: Number of top keywords to return
            min_length: Minimum keyword length
            
        Returns:
            List of (keyword, frequency) tuples
        """
        if not text:
            return []
        
        # Tokenize text
        tokens = self.simple_tokenize(text, remove_stop_words=True)
        
        # Filter tokens
        filtered_tokens = []
        for token in tokens:
            if (len(token) >= min_length and 
                not token.isspace() and 
                not re.match(r'^[^\w\u4e00-\u9fff]+$', token)):
                filtered_tokens.append(token)
        
        # Count frequencies
        word_freq = Counter(filtered_tokens)
        
        # Return top keywords
        return word_freq.most_common(top_k)
    
    def detect_language_mix(self, text: str) -> Dict[str, float]:
        """Detect language composition in text.
        
        Args:
            text: Input text
            
        Returns:
            Dictionary with language percentages
        """
        if not text:
            return {"chinese": 0.0, "english": 0.0, "numbers": 0.0, "other": 0.0}
        
        total_chars = len(text)
        chinese_chars = len(self.chinese_char_pattern.findall(text))
        english_chars = len(self.english_word_pattern.findall(text))
        number_chars = len(self.number_pattern.findall(text))
        other_chars = total_chars - chinese_chars - english_chars - number_chars
        
        return {
            "chinese": chinese_chars / total_chars * 100,
            "english": english_chars / total_chars * 100,
            "numbers": number_chars / total_chars * 100,
            "other": other_chars / total_chars * 100
        }
    
    def get_text_stats(self, text: str) -> TextStats:
        """Get comprehensive text statistics.
        
        Args:
            text: Input text
            
        Returns:
            Text statistics
        """
        if not text:
            return TextStats(0, 0, 0, 0, 0, 0, 0)
        
        # Basic counts
        char_count = len(text)
        chinese_chars = self.chinese_char_pattern.findall(text)
        chinese_char_count = len(chinese_chars)
        english_words = self.english_word_pattern.findall(text)
        english_word_count = len(english_words)
        
        # Sentence and paragraph counts
        sentences = self.segment_sentences(text)
        sentence_count = len(sentences)
        paragraphs = self.segment_paragraphs(text)
        paragraph_count = len(paragraphs)
        
        # Word count (approximate for Chinese)
        tokens = self.simple_tokenize(text)
        word_count = len([t for t in tokens if not re.match(r'^[^\w\u4e00-\u9fff]+$', t)])
        
        # Punctuation count
        punctuation_count = len([c for c in text if not c.isalnum() and not c.isspace()])
        
        return TextStats(
            char_count=char_count,
            word_count=word_count,
            sentence_count=sentence_count,
            paragraph_count=paragraph_count,
            chinese_char_count=chinese_char_count,
            english_word_count=english_word_count,
            punctuation_count=punctuation_count
        )
    
    def clean_text(self, text: str, remove_extra_spaces: bool = True,
                   remove_special_chars: bool = False,
                   normalize_punctuation: bool = True) -> str:
        """Clean and normalize text.
        
        Args:
            text: Input text
            remove_extra_spaces: Remove extra whitespace
            remove_special_chars: Remove special characters
            normalize_punctuation: Normalize punctuation
            
        Returns:
            Cleaned text
        """
        if not text:
            return ""
        
        cleaned_text = text
        
        # Unicode normalization
        cleaned_text = unicodedata.normalize('NFKC', cleaned_text)
        
        # Remove extra spaces
        if remove_extra_spaces:
            cleaned_text = re.sub(r'\s+', ' ', cleaned_text.strip())
        
        # Remove special characters (keep Chinese, English, numbers, basic punctuation)
        if remove_special_chars:
            cleaned_text = re.sub(r'[^\w\u4e00-\u9fff\s.,!?;:()[\]{}""''（）【】《》]', '', cleaned_text)
        
        # Normalize punctuation
        if normalize_punctuation:
            for chinese_punct, english_punct in self.punctuation_map.items():
                cleaned_text = cleaned_text.replace(chinese_punct, english_punct)
        
        return cleaned_text
    
    def detect_names(self, text: str) -> List[str]:
        """Detect potential Chinese names in text.
        
        Args:
            text: Input text
            
        Returns:
            List of potential names
        """
        names = []
        
        # Simple pattern: surname + 1-2 characters
        for surname in self.common_surnames:
            pattern = f'{surname}[\\u4e00-\\u9fff]{{1,2}}'
            matches = re.findall(pattern, text)
            names.extend(matches)
        
        return list(set(names))  # Remove duplicates
    
    def calculate_similarity(self, text1: str, text2: str) -> float:
        """Calculate text similarity using simple character overlap.
        
        Args:
            text1: First text
            text2: Second text
            
        Returns:
            Similarity score (0-1)
        """
        if not text1 or not text2:
            return 0.0
        
        # Tokenize both texts
        tokens1 = set(self.simple_tokenize(text1.lower()))
        tokens2 = set(self.simple_tokenize(text2.lower()))
        
        if not tokens1 or not tokens2:
            return 0.0
        
        # Calculate Jaccard similarity
        intersection = len(tokens1 & tokens2)
        union = len(tokens1 | tokens2)
        
        return intersection / union if union > 0 else 0.0
    
    def extract_numbers(self, text: str) -> List[str]:
        """Extract numbers from text.
        
        Args:
            text: Input text
            
        Returns:
            List of numbers found
        """
        # Find both Arabic and Chinese numbers
        arabic_numbers = re.findall(r'\d+(?:\.\d+)?', text)
        chinese_numbers = re.findall(r'[零一二三四五六七八九十百千万亿]+', text)
        
        return arabic_numbers + chinese_numbers
    
    def format_text(self, text: str, line_length: int = 80) -> str:
        """Format text with proper line breaks.
        
        Args:
            text: Input text
            line_length: Maximum line length
            
        Returns:
            Formatted text
        """
        if not text:
            return ""
        
        sentences = self.segment_sentences(text)
        formatted_lines = []
        current_line = ""
        
        for sentence in sentences:
            if len(current_line + sentence) <= line_length:
                current_line += sentence
            else:
                if current_line:
                    formatted_lines.append(current_line.strip())
                current_line = sentence
        
        if current_line:
            formatted_lines.append(current_line.strip())
        
        return '\n'.join(formatted_lines)