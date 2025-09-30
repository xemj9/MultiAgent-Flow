#!/usr/bin/env python3
"""
教育智能体测试用例
"""

import asyncio
import pytest
import sys
from pathlib import Path
from unittest.mock import Mock, AsyncMock

# 添加项目根目录到路径
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from multiagent.agents.education_agent import EducationAgent
from multiagent.tools.knowledge_base import KnowledgeBase
from multiagent.tools.sentiment_analyzer import SentimentAnalyzer


class TestEducationAgent:
    """教育智能体测试类"""
    
    @pytest.fixture
    async def education_agent(self):
        """创建教育智能体实例"""
        config = {
            "name": "测试教育智能体",
            "description": "用于测试的教育智能体",
            "model": {
                "provider": "openai",
                "model_name": "gpt-3.5-turbo",
                "api_key": "test_key"
            },
            "education": {
                "teaching_styles": ["interactive", "visual", "step_by_step"],
                "supported_subjects": ["数学", "语文", "英语", "物理", "化学"],
                "grade_levels": ["小学", "初中", "高中"]
            }
        }
        
        agent = EducationAgent(config)
        
        # Mock 外部依赖
        agent.knowledge_base = Mock(spec=KnowledgeBase)
        agent.sentiment_analyzer = Mock(spec=SentimentAnalyzer)
        
        return agent
    
    @pytest.mark.asyncio
    async def test_initialization(self, education_agent):
        """测试智能体初始化"""
        assert education_agent.name == "测试教育智能体"
        assert "数学" in education_agent.config["education"]["supported_subjects"]
        assert education_agent.learner_profiles == {}
    
    @pytest.mark.asyncio
    async def test_preprocess_education_query(self, education_agent):
        """测试教育查询预处理"""
        query = "我不懂二次方程怎么解"
        context = {"learner_id": "student_001", "grade": "初中"}
        
        result = await education_agent._preprocess_education_query(query, context)
        
        assert result["original_query"] == query
        assert result["processed_query"] == query
        assert "question_type" in result
        assert "key_concepts" in result
        assert "learning_objectives" in result
    
    @pytest.mark.asyncio
    async def test_identify_subject_and_topic(self, education_agent):
        """测试学科和主题识别"""
        processed_query = {
            "original_query": "如何解一元二次方程",
            "key_concepts": ["一元二次方程", "解方程"]
        }
        
        result = await education_agent._identify_subject_and_topic(processed_query)
        
        assert result["primary_subject"] == "数学"
        assert "代数" in result["topics"] or "方程" in result["topics"]
        assert result["confidence"] > 0.5
    
    @pytest.mark.asyncio
    async def test_assess_question_difficulty(self, education_agent):
        """测试问题难度评估"""
        processed_query = {
            "original_query": "解方程 x² + 2x - 3 = 0",
            "key_concepts": ["二次方程", "解方程"],
            "question_type": "解答题"
        }
        
        subject_info = {
            "primary_subject": "数学",
            "topics": ["代数", "方程"]
        }
        
        result = await education_agent._assess_question_difficulty(processed_query, subject_info)
        
        assert result["level"] in ["基础", "中级", "高级"]
        assert 0 <= result["score"] <= 1
        assert "factors" in result
    
    @pytest.mark.asyncio
    async def test_get_learner_profile(self, education_agent):
        """测试学习者画像获取"""
        # 测试新学习者
        context = {"learner_id": "new_student"}
        profile = await education_agent._get_learner_profile(context)
        
        assert profile["learner_id"] == "new_student"
        assert profile["grade_level"] == "初中"
        assert profile["learning_style"] == "visual"
        
        # 测试已存在的学习者
        education_agent.learner_profiles["existing_student"] = {
            "learner_id": "existing_student",
            "grade_level": "高中",
            "learning_style": "auditory"
        }
        
        context = {"learner_id": "existing_student"}
        profile = await education_agent._get_learner_profile(context)
        
        assert profile["grade_level"] == "高中"
        assert profile["learning_style"] == "auditory"
    
    @pytest.mark.asyncio
    async def test_search_educational_resources(self, education_agent):
        """测试教育资源搜索"""
        # Mock 知识库搜索结果
        education_agent.knowledge_base.search = AsyncMock(return_value=[
            {
                "title": "二次方程解法",
                "content": "二次方程的求根公式...",
                "category": "knowledge",
                "difficulty": "中级"
            }
        ])
        
        processed_query = {
            "key_concepts": ["二次方程"],
            "learning_objectives": ["学会解二次方程"]
        }
        
        subject_info = {"primary_subject": "数学"}
        difficulty_level = {"level": "中级"}
        
        result = await education_agent._search_educational_resources(
            processed_query, subject_info, difficulty_level
        )
        
        assert "knowledge" in result
        assert "examples" in result
        assert "exercises" in result
        assert len(result["knowledge"]) > 0
    
    @pytest.mark.asyncio
    async def test_analyze_learner_sentiment(self, education_agent):
        """测试学习者情感分析"""
        # Mock 情感分析器
        education_agent.sentiment_analyzer.analyze = AsyncMock(return_value={
            "sentiment": "negative",
            "confidence": 0.8,
            "emotions": ["frustrated", "confused"]
        })
        
        query = "我完全不懂这道题，太难了"
        result = await education_agent._analyze_learner_sentiment(query)
        
        assert result["sentiment"] == "negative"
        assert "frustrated" in result["learning_emotions"]
        assert result["needs_encouragement"] is True
    
    @pytest.mark.asyncio
    async def test_identify_learning_emotions(self, education_agent):
        """测试学习情绪识别"""
        # 测试积极情绪
        positive_query = "我很喜欢数学，想学更多"
        emotions = await education_agent._identify_learning_emotions(positive_query)
        assert "excited" in emotions or "motivated" in emotions
        
        # 测试消极情绪
        negative_query = "数学太难了，我学不会"
        emotions = await education_agent._identify_learning_emotions(negative_query)
        assert "frustrated" in emotions or "discouraged" in emotions
    
    @pytest.mark.asyncio
    async def test_extract_key_concepts(self, education_agent):
        """测试关键概念提取"""
        text = "我想学习一元二次方程的解法，特别是求根公式的应用"
        concepts = await education_agent._extract_key_concepts(text)
        
        assert "一元二次方程" in concepts
        assert "求根公式" in concepts or "解法" in concepts
    
    @pytest.mark.asyncio
    async def test_recommend_grade_level(self, education_agent):
        """测试年级推荐"""
        # 测试不同难度分数
        assert education_agent._recommend_grade_level(0.3, "数学") == "小学"
        assert education_agent._recommend_grade_level(0.6, "数学") == "初中"
        assert education_agent._recommend_grade_level(0.9, "数学") == "高中"
    
    @pytest.mark.asyncio
    async def test_update_learner_profile(self, education_agent):
        """测试学习者画像更新"""
        # 初始化学习者画像
        learner_id = "test_student"
        education_agent.learner_profiles[learner_id] = {
            "learner_id": learner_id,
            "learning_history": []
        }
        
        context = {"learner_id": learner_id}
        processed_query = {"question_type": "解答题"}
        response = {
            "subject": "数学",
            "topics": ["代数"],
            "difficulty_level": "中级"
        }
        
        await education_agent._update_learner_profile(context, processed_query, response)
        
        profile = education_agent.learner_profiles[learner_id]
        assert len(profile["learning_history"]) == 1
        assert profile["learning_history"][0]["subject"] == "数学"
    
    @pytest.mark.asyncio
    async def test_full_education_workflow(self, education_agent):
        """测试完整的教育流程"""
        # Mock 所有外部依赖
        education_agent.knowledge_base.search = AsyncMock(return_value=[])
        education_agent.sentiment_analyzer.analyze = AsyncMock(return_value={
            "sentiment": "neutral",
            "confidence": 0.7,
            "emotions": []
        })
        
        # Mock LLM 响应
        education_agent.llm_client = Mock()
        education_agent.llm_client.generate = AsyncMock(return_value={
            "content": "这是一个关于二次方程的详细解答...",
            "usage": {"total_tokens": 100}
        })
        
        query = "请教我如何解一元二次方程"
        context = {"learner_id": "test_student", "grade": "初中"}
        
        result = await education_agent.run(query, context)
        
        assert result["success"] is True
        assert "response" in result
        assert "subject" in result
        assert "difficulty_level" in result
        assert "personalization" in result


if __name__ == "__main__":
    pytest.main([__file__])