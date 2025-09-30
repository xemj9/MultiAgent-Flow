"""Education Agent implementation for educational tutoring and learning assistance."""

import asyncio
from typing import Dict, List, Any, Optional
from datetime import datetime

from .chinese_agent import ChineseAgent
from ..tools.knowledge_base import KnowledgeBase
from ..tools.sentiment_analyzer import SentimentAnalyzer
from ..utils.logger import get_logger
from ..utils.trace import TraceRecorder

logger = get_logger(__name__)


class EducationAgent(ChineseAgent):
    """
    教育Agent
    
    专门用于教育辅导、学习指导、知识问答等教育场景的智能体。
    继承自ChineseAgent，具备中文优化能力。
    """
    
    def __init__(self, config: Dict[str, Any]):
        """
        初始化教育Agent
        
        Args:
            config: Agent配置字典
        """
        super().__init__(config)
        self.agent_type = "education"
        
        # 教育专用工具
        self.knowledge_base = None
        self.sentiment_analyzer = None
        
        # 教育配置
        self.education_config = config.get("education", {})
        self.subject_areas = self.education_config.get("subject_areas", [
            "数学", "语文", "英语", "物理", "化学", "生物", "历史", "地理", "政治"
        ])
        self.grade_levels = self.education_config.get("grade_levels", [
            "小学", "初中", "高中", "大学", "研究生"
        ])
        
        # 教学风格配置
        self.teaching_style = self.education_config.get("teaching_style", {
            "approach": "interactive",  # interactive, explanatory, socratic
            "difficulty_adaptation": True,
            "encourage_thinking": True,
            "provide_examples": True
        })
        
        # 学习者画像
        self.learner_profiles = {}
        
        logger.info(f"EducationAgent initialized with config: {self.education_config}")
    
    async def initialize(self) -> bool:
        """
        初始化Agent和相关工具
        
        Returns:
            bool: 初始化是否成功
        """
        try:
            # 调用父类初始化
            if not await super().initialize():
                return False
            
            # 初始化教育知识库
            if self.education_config.get("knowledge_base", {}).get("enabled", True):
                kb_config = self.education_config.get("knowledge_base", {})
                self.knowledge_base = KnowledgeBase(kb_config)
                await self.knowledge_base.initialize()
                logger.info("Education knowledge base initialized")
            
            # 初始化情感分析器（用于了解学习者情绪）
            if self.education_config.get("sentiment_analysis", {}).get("enabled", True):
                sa_config = self.education_config.get("sentiment_analysis", {})
                self.sentiment_analyzer = SentimentAnalyzer(sa_config)
                await self.sentiment_analyzer.initialize()
                logger.info("Sentiment analyzer initialized for education")
            
            self.is_initialized = True
            logger.info("EducationAgent initialization completed successfully")
            return True
            
        except Exception as e:
            logger.error(f"Failed to initialize EducationAgent: {str(e)}")
            return False
    
    async def run(self, query: str, context: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """
        执行教育辅导任务
        
        Args:
            query: 学习者问题
            context: 上下文信息（包括学习者信息）
            
        Returns:
            Dict[str, Any]: 教学响应
        """
        if not self.is_initialized:
            raise RuntimeError("EducationAgent not initialized")
        
        trace = TraceRecorder(f"education_tutoring_{datetime.now().isoformat()}")
        trace.start()
        
        try:
            # 记录输入
            trace.add_input("query", query)
            trace.add_input("context", context or {})
            
            # 分析学习者情绪状态
            learner_sentiment = await self._analyze_learner_sentiment(query)
            trace.add_step("sentiment_analysis", learner_sentiment)
            
            # 预处理教育查询
            processed_query = await self._preprocess_education_query(query, context)
            trace.add_step("query_preprocessing", processed_query)
            
            # 识别学科和知识点
            subject_info = await self._identify_subject_and_topic(processed_query)
            trace.add_step("subject_identification", subject_info)
            
            # 评估问题难度
            difficulty_level = await self._assess_question_difficulty(processed_query, subject_info)
            trace.add_step("difficulty_assessment", difficulty_level)
            
            # 获取学习者画像
            learner_profile = await self._get_learner_profile(context)
            trace.add_step("learner_profiling", learner_profile)
            
            # 搜索相关教育资源
            educational_resources = await self._search_educational_resources(
                processed_query, subject_info, difficulty_level
            )
            trace.add_step("resource_search", educational_resources)
            
            # 生成个性化教学内容
            teaching_content = await self._generate_teaching_content(
                processed_query, subject_info, difficulty_level, 
                learner_profile, educational_resources, learner_sentiment
            )
            trace.add_step("content_generation", teaching_content)
            
            # 构建教育响应
            response = await self._build_education_response(
                processed_query, teaching_content, subject_info, 
                difficulty_level, learner_profile
            )
            
            trace.add_output("response", response)
            trace.end()
            
            # 更新学习者画像
            await self._update_learner_profile(context, processed_query, response)
            
            # 记录执行轨迹
            self.execution_history.append(trace.to_dict())
            
            logger.info(f"Education tutoring completed for query: {query[:100]}...")
            return response
            
        except Exception as e:
            trace.add_error(str(e))
            trace.end()
            logger.error(f"Error in education tutoring: {str(e)}")
            raise
    
    async def _analyze_learner_sentiment(self, query: str) -> Dict[str, Any]:
        """
        分析学习者情绪状态
        
        Args:
            query: 学习者问题
            
        Returns:
            Dict[str, Any]: 情绪分析结果
        """
        if not self.sentiment_analyzer:
            return {"sentiment": "neutral", "confidence": 0.5}
        
        try:
            sentiment_result = await self.sentiment_analyzer.analyze(query)
            
            # 教育场景特殊情绪识别
            education_emotions = await self._identify_learning_emotions(query)
            
            return {
                "sentiment": sentiment_result.get("label", "neutral"),
                "confidence": sentiment_result.get("confidence", 0.5),
                "score": sentiment_result.get("score", 0.0),
                "learning_emotions": education_emotions
            }
            
        except Exception as e:
            logger.error(f"Error analyzing learner sentiment: {str(e)}")
            return {"sentiment": "neutral", "confidence": 0.5}
    
    async def _preprocess_education_query(self, query: str, context: Optional[Dict[str, Any]]) -> Dict[str, Any]:
        """
        预处理教育查询
        
        Args:
            query: 原始查询
            context: 上下文
            
        Returns:
            Dict[str, Any]: 预处理结果
        """
        # 调用父类的中文预处理
        processed_text = await self._preprocess_chinese_text(query)
        
        # 教育术语标准化
        education_terms = self.education_config.get("education_terms", {})
        for term, standard in education_terms.items():
            processed_text = processed_text.replace(term, standard)
        
        # 识别问题类型
        question_type = await self._identify_question_type(processed_text)
        
        # 提取关键概念
        key_concepts = await self._extract_key_concepts(processed_text)
        
        # 识别学习目标
        learning_objectives = await self._identify_learning_objectives(processed_text)
        
        return {
            "original_query": query,
            "processed_text": processed_text,
            "question_type": question_type,
            "key_concepts": key_concepts,
            "learning_objectives": learning_objectives,
            "context": context or {}
        }
    
    async def _identify_subject_and_topic(self, processed_query: Dict[str, Any]) -> Dict[str, Any]:
        """
        识别学科和知识点
        
        Args:
            processed_query: 预处理后的查询
            
        Returns:
            Dict[str, Any]: 学科和主题信息
        """
        text = processed_query["processed_text"]
        key_concepts = processed_query["key_concepts"]
        
        # 学科关键词映射
        subject_keywords = {
            "数学": ["数学", "计算", "方程", "函数", "几何", "代数", "微积分", "统计", "概率"],
            "语文": ["语文", "文学", "作文", "阅读", "古诗", "文言文", "现代文", "语法"],
            "英语": ["英语", "单词", "语法", "阅读", "写作", "听力", "口语", "翻译"],
            "物理": ["物理", "力学", "电学", "光学", "热学", "原子", "分子", "能量"],
            "化学": ["化学", "元素", "化合物", "反应", "分子", "原子", "酸碱", "氧化"],
            "生物": ["生物", "细胞", "基因", "遗传", "进化", "生态", "植物", "动物"],
            "历史": ["历史", "朝代", "事件", "人物", "文化", "政治", "经济", "社会"],
            "地理": ["地理", "地形", "气候", "人口", "城市", "国家", "大陆", "海洋"],
            "政治": ["政治", "政府", "法律", "制度", "权力", "民主", "公民", "国家"]
        }
        
        # 计算每个学科的匹配分数
        subject_scores = {}
        for subject, keywords in subject_keywords.items():
            score = 0
            for keyword in keywords:
                if keyword in text:
                    score += 2
                if keyword in key_concepts:
                    score += 3
            subject_scores[subject] = score
        
        # 确定主要学科
        primary_subject = "通用" if not subject_scores else max(subject_scores, key=subject_scores.get)
        if subject_scores.get(primary_subject, 0) == 0:
            primary_subject = "通用"
        
        # 提取具体知识点
        topics = await self._extract_specific_topics(text, primary_subject)
        
        return {
            "primary_subject": primary_subject,
            "subject_scores": subject_scores,
            "topics": topics,
            "interdisciplinary": len([s for s in subject_scores.values() if s > 0]) > 1
        }
    
    async def _assess_question_difficulty(self, processed_query: Dict[str, Any], 
                                        subject_info: Dict[str, Any]) -> Dict[str, Any]:
        """
        评估问题难度
        
        Args:
            processed_query: 预处理后的查询
            subject_info: 学科信息
            
        Returns:
            Dict[str, Any]: 难度评估结果
        """
        text = processed_query["processed_text"]
        question_type = processed_query["question_type"]
        
        # 难度指标
        difficulty_indicators = {
            "vocabulary_complexity": await self._assess_vocabulary_complexity(text),
            "concept_complexity": await self._assess_concept_complexity(processed_query["key_concepts"]),
            "question_type_difficulty": await self._assess_question_type_difficulty(question_type),
            "subject_difficulty": await self._assess_subject_difficulty(subject_info["primary_subject"])
        }
        
        # 计算综合难度分数 (1-10)
        weights = {"vocabulary_complexity": 0.2, "concept_complexity": 0.4, 
                  "question_type_difficulty": 0.3, "subject_difficulty": 0.1}
        
        total_score = sum(difficulty_indicators[key] * weights[key] 
                         for key in difficulty_indicators)
        
        # 确定难度等级
        if total_score <= 3:
            level = "初级"
        elif total_score <= 6:
            level = "中级"
        elif total_score <= 8:
            level = "高级"
        else:
            level = "专家级"
        
        return {
            "level": level,
            "score": total_score,
            "indicators": difficulty_indicators,
            "recommended_grade": await self._recommend_grade_level(total_score, subject_info["primary_subject"])
        }
    
    async def _get_learner_profile(self, context: Optional[Dict[str, Any]]) -> Dict[str, Any]:
        """
        获取学习者画像
        
        Args:
            context: 上下文信息
            
        Returns:
            Dict[str, Any]: 学习者画像
        """
        if not context:
            return self._get_default_learner_profile()
        
        learner_id = context.get("learner_id", "anonymous")
        
        # 从缓存中获取学习者画像
        if learner_id in self.learner_profiles:
            profile = self.learner_profiles[learner_id]
        else:
            profile = self._get_default_learner_profile()
            profile.update(context.get("learner_info", {}))
            self.learner_profiles[learner_id] = profile
        
        return profile
    
    def _get_default_learner_profile(self) -> Dict[str, Any]:
        """获取默认学习者画像"""
        return {
            "grade_level": "中学",
            "learning_style": "visual",  # visual, auditory, kinesthetic
            "preferred_pace": "normal",  # slow, normal, fast
            "strengths": [],
            "weaknesses": [],
            "interests": [],
            "learning_history": [],
            "difficulty_preference": "适中"
        }
    
    async def _search_educational_resources(self, processed_query: Dict[str, Any], 
                                          subject_info: Dict[str, Any],
                                          difficulty_level: Dict[str, Any]) -> Dict[str, Any]:
        """
        搜索教育资源
        
        Args:
            processed_query: 预处理后的查询
            subject_info: 学科信息
            difficulty_level: 难度等级
            
        Returns:
            Dict[str, Any]: 教育资源
        """
        resources = {
            "knowledge_base_results": [],
            "examples": [],
            "exercises": [],
            "explanations": [],
            "multimedia_resources": []
        }
        
        try:
            # 从知识库搜索相关内容
            if self.knowledge_base:
                search_query = processed_query["processed_text"]
                kb_results = await self.knowledge_base.search(
                    query=search_query,
                    top_k=10,
                    filters={
                        "subject": subject_info["primary_subject"],
                        "difficulty": difficulty_level["level"]
                    }
                )
                resources["knowledge_base_results"] = kb_results
            
            # 搜索相关例题和练习
            resources["examples"] = await self._search_examples(
                subject_info["primary_subject"], 
                processed_query["key_concepts"],
                difficulty_level["level"]
            )
            
            resources["exercises"] = await self._search_exercises(
                subject_info["primary_subject"],
                processed_query["key_concepts"],
                difficulty_level["level"]
            )
            
            return resources
            
        except Exception as e:
            logger.error(f"Error searching educational resources: {str(e)}")
            return resources
    
    async def _generate_teaching_content(self, processed_query: Dict[str, Any],
                                       subject_info: Dict[str, Any],
                                       difficulty_level: Dict[str, Any],
                                       learner_profile: Dict[str, Any],
                                       educational_resources: Dict[str, Any],
                                       learner_sentiment: Dict[str, Any]) -> Dict[str, Any]:
        """
        生成个性化教学内容
        
        Args:
            processed_query: 预处理后的查询
            subject_info: 学科信息
            difficulty_level: 难度等级
            learner_profile: 学习者画像
            educational_resources: 教育资源
            learner_sentiment: 学习者情绪
            
        Returns:
            Dict[str, Any]: 教学内容
        """
        # 构建教学提示词
        teaching_prompt = await self._build_teaching_prompt(
            processed_query, subject_info, difficulty_level, 
            learner_profile, educational_resources, learner_sentiment
        )
        
        # 调用模型生成教学内容
        teaching_response = await self._call_model(teaching_prompt)
        
        # 结构化教学内容
        structured_content = await self._structure_teaching_content(
            teaching_response, processed_query, subject_info, difficulty_level
        )
        
        return structured_content
    
    async def _build_education_response(self, processed_query: Dict[str, Any],
                                      teaching_content: Dict[str, Any],
                                      subject_info: Dict[str, Any],
                                      difficulty_level: Dict[str, Any],
                                      learner_profile: Dict[str, Any]) -> Dict[str, Any]:
        """
        构建教育响应
        
        Args:
            processed_query: 预处理后的查询
            teaching_content: 教学内容
            subject_info: 学科信息
            difficulty_level: 难度等级
            learner_profile: 学习者画像
            
        Returns:
            Dict[str, Any]: 最终响应
        """
        return {
            "query": processed_query["original_query"],
            "subject": subject_info["primary_subject"],
            "topics": subject_info["topics"],
            "difficulty_level": difficulty_level["level"],
            "explanation": teaching_content.get("explanation", ""),
            "examples": teaching_content.get("examples", []),
            "step_by_step": teaching_content.get("step_by_step", []),
            "key_points": teaching_content.get("key_points", []),
            "practice_suggestions": teaching_content.get("practice_suggestions", []),
            "related_concepts": teaching_content.get("related_concepts", []),
            "encouragement": teaching_content.get("encouragement", ""),
            "next_steps": teaching_content.get("next_steps", []),
            "confidence_score": teaching_content.get("confidence", 0.8),
            "personalization_notes": teaching_content.get("personalization_notes", ""),
            "timestamp": datetime.now().isoformat(),
            "agent_type": self.agent_type
        }
    
    # 辅助方法
    async def _identify_learning_emotions(self, query: str) -> List[str]:
        """识别学习相关情绪"""
        emotion_keywords = {
            "困惑": ["不懂", "不明白", "困惑", "迷茫", "不清楚"],
            "焦虑": ["紧张", "担心", "害怕", "焦虑", "压力"],
            "挫败": ["难", "复杂", "不会", "失败", "放弃"],
            "好奇": ["为什么", "怎么", "原理", "好奇", "想知道"],
            "兴奋": ["有趣", "好玩", "喜欢", "兴奋", "激动"]
        }
        
        detected_emotions = []
        for emotion, keywords in emotion_keywords.items():
            if any(keyword in query for keyword in keywords):
                detected_emotions.append(emotion)
        
        return detected_emotions
    
    async def _identify_question_type(self, text: str) -> str:
        """识别问题类型"""
        question_patterns = {
            "概念解释": ["是什么", "什么是", "定义", "含义", "概念"],
            "方法询问": ["怎么", "如何", "方法", "步骤", "过程"],
            "原因分析": ["为什么", "原因", "因为", "导致", "影响"],
            "计算求解": ["计算", "求", "解", "答案", "结果"],
            "比较分析": ["区别", "不同", "比较", "对比", "差异"],
            "应用实例": ["例子", "实例", "应用", "举例", "案例"]
        }
        
        for question_type, patterns in question_patterns.items():
            if any(pattern in text for pattern in patterns):
                return question_type
        
        return "综合问答"
    
    async def _extract_key_concepts(self, text: str) -> List[str]:
        """提取关键概念"""
        # 使用中文关键词提取
        concepts = await self._extract_chinese_keywords(text)
        
        # 过滤教育相关概念
        education_concepts = []
        for concept in concepts:
            if len(concept) >= 2 and not concept.isdigit():
                education_concepts.append(concept)
        
        return education_concepts[:10]  # 返回前10个概念
    
    async def _identify_learning_objectives(self, text: str) -> List[str]:
        """识别学习目标"""
        objective_keywords = {
            "理解": ["理解", "明白", "掌握", "了解"],
            "应用": ["应用", "使用", "运用", "实践"],
            "分析": ["分析", "比较", "区分", "判断"],
            "综合": ["综合", "整合", "结合", "总结"],
            "评价": ["评价", "评估", "判断", "批评"]
        }
        
        objectives = []
        for objective, keywords in objective_keywords.items():
            if any(keyword in text for keyword in keywords):
                objectives.append(objective)
        
        return objectives if objectives else ["理解"]
    
    async def _extract_specific_topics(self, text: str, subject: str) -> List[str]:
        """提取具体知识点"""
        # 根据学科提取特定知识点
        subject_topics = {
            "数学": ["函数", "方程", "几何", "代数", "微积分", "统计", "概率"],
            "物理": ["力学", "电学", "光学", "热学", "原子物理", "量子力学"],
            "化学": ["有机化学", "无机化学", "物理化学", "分析化学"],
            # 可以继续扩展其他学科
        }
        
        topics = []
        if subject in subject_topics:
            for topic in subject_topics[subject]:
                if topic in text:
                    topics.append(topic)
        
        return topics
    
    async def _assess_vocabulary_complexity(self, text: str) -> float:
        """评估词汇复杂度"""
        # 简单的词汇复杂度评估
        complex_chars = sum(1 for char in text if ord(char) > 0x4e00 and ord(char) < 0x9fff)
        total_chars = len(text)
        
        if total_chars == 0:
            return 1.0
        
        complexity_ratio = complex_chars / total_chars
        return min(complexity_ratio * 10, 10.0)
    
    async def _assess_concept_complexity(self, concepts: List[str]) -> float:
        """评估概念复杂度"""
        if not concepts:
            return 1.0
        
        # 基于概念数量和长度评估复杂度
        avg_length = sum(len(concept) for concept in concepts) / len(concepts)
        concept_count = len(concepts)
        
        complexity = (avg_length * 0.5 + concept_count * 0.3) * 2
        return min(complexity, 10.0)
    
    async def _assess_question_type_difficulty(self, question_type: str) -> float:
        """评估问题类型难度"""
        difficulty_map = {
            "概念解释": 2.0,
            "方法询问": 4.0,
            "原因分析": 6.0,
            "计算求解": 5.0,
            "比较分析": 7.0,
            "应用实例": 6.0,
            "综合问答": 8.0
        }
        
        return difficulty_map.get(question_type, 5.0)
    
    async def _assess_subject_difficulty(self, subject: str) -> float:
        """评估学科难度"""
        subject_difficulty = {
            "数学": 7.0,
            "物理": 8.0,
            "化学": 7.0,
            "生物": 6.0,
            "语文": 5.0,
            "英语": 6.0,
            "历史": 4.0,
            "地理": 4.0,
            "政治": 5.0,
            "通用": 5.0
        }
        
        return subject_difficulty.get(subject, 5.0)
    
    async def _recommend_grade_level(self, difficulty_score: float, subject: str) -> str:
        """推荐年级水平"""
        if difficulty_score <= 3:
            return "小学"
        elif difficulty_score <= 5:
            return "初中"
        elif difficulty_score <= 7:
            return "高中"
        else:
            return "大学"
    
    async def _search_examples(self, subject: str, concepts: List[str], difficulty: str) -> List[Dict[str, Any]]:
        """搜索相关例题"""
        # 模拟例题搜索
        return [
            {
                "title": f"{subject}例题1",
                "content": "这是一个示例题目...",
                "difficulty": difficulty,
                "concepts": concepts[:3]
            }
        ]
    
    async def _search_exercises(self, subject: str, concepts: List[str], difficulty: str) -> List[Dict[str, Any]]:
        """搜索练习题"""
        # 模拟练习题搜索
        return [
            {
                "title": f"{subject}练习题1",
                "content": "这是一个练习题目...",
                "difficulty": difficulty,
                "concepts": concepts[:3]
            }
        ]
    
    async def _build_teaching_prompt(self, processed_query: Dict[str, Any],
                                   subject_info: Dict[str, Any],
                                   difficulty_level: Dict[str, Any],
                                   learner_profile: Dict[str, Any],
                                   educational_resources: Dict[str, Any],
                                   learner_sentiment: Dict[str, Any]) -> str:
        """构建教学提示词"""
        sentiment_note = ""
        if learner_sentiment["learning_emotions"]:
            emotions = ", ".join(learner_sentiment["learning_emotions"])
            sentiment_note = f"学习者当前情绪状态：{emotions}。请给予适当的鼓励和支持。"
        
        prompt = f"""
作为一名专业的{subject_info['primary_subject']}老师，请回答学生的问题：

学生问题：{processed_query['original_query']}

学生信息：
- 年级水平：{learner_profile['grade_level']}
- 学习风格：{learner_profile['learning_style']}
- 学习节奏：{learner_profile['preferred_pace']}

问题分析：
- 学科：{subject_info['primary_subject']}
- 难度等级：{difficulty_level['level']}
- 问题类型：{processed_query['question_type']}
- 关键概念：{', '.join(processed_query['key_concepts'][:5])}

{sentiment_note}

请提供：
1. 清晰易懂的解释
2. 具体的例子
3. 分步骤的解答过程
4. 重点知识点总结
5. 练习建议
6. 鼓励性的话语
7. 下一步学习建议

请用温和、耐心、鼓励的语调，确保解释适合学生的水平。
"""
        return prompt
    
    async def _structure_teaching_content(self, teaching_response: str,
                                        processed_query: Dict[str, Any],
                                        subject_info: Dict[str, Any],
                                        difficulty_level: Dict[str, Any]) -> Dict[str, Any]:
        """结构化教学内容"""
        return {
            "explanation": teaching_response[:800] + "..." if len(teaching_response) > 800 else teaching_response,
            "examples": [],  # 需要从响应中提取
            "step_by_step": [],  # 需要从响应中提取
            "key_points": processed_query["key_concepts"][:5],
            "practice_suggestions": ["多做练习", "复习相关概念", "寻求帮助"],
            "related_concepts": [],
            "encouragement": "继续努力，你一定可以掌握这个知识点！",
            "next_steps": ["巩固基础概念", "尝试相关练习题"],
            "confidence": 0.8,
            "personalization_notes": f"根据{difficulty_level['level']}难度定制"
        }
    
    async def _update_learner_profile(self, context: Optional[Dict[str, Any]], 
                                    processed_query: Dict[str, Any],
                                    response: Dict[str, Any]):
        """更新学习者画像"""
        if not context or "learner_id" not in context:
            return
        
        learner_id = context["learner_id"]
        if learner_id not in self.learner_profiles:
            return
        
        profile = self.learner_profiles[learner_id]
        
        # 更新学习历史
        if "learning_history" not in profile:
            profile["learning_history"] = []
        
        profile["learning_history"].append({
            "timestamp": datetime.now().isoformat(),
            "subject": response["subject"],
            "topics": response["topics"],
            "difficulty": response["difficulty_level"],
            "question_type": processed_query["question_type"]
        })
        
        # 保持历史记录在合理范围内
        if len(profile["learning_history"]) > 50:
            profile["learning_history"] = profile["learning_history"][-50:]
    
    async def cleanup(self):
        """清理资源"""
        try:
            if self.knowledge_base:
                await self.knowledge_base.cleanup()
            if self.sentiment_analyzer:
                await self.sentiment_analyzer.cleanup()
            await super().cleanup()
            logger.info("EducationAgent cleanup completed")
        except Exception as e:
            logger.error(f"Error during EducationAgent cleanup: {str(e)}")