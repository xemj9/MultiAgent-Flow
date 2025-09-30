#!/usr/bin/env python3
"""
教育智能体示例
演示如何使用 MultiAgent-Flow 构建智能教育系统
"""

import asyncio
import json
import os
import sys
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Any, Optional

# 添加项目根目录到 Python 路径
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

from multiagent.agents.education_agent import EducationAgent
from multiagent.tools.knowledge_base import KnowledgeBase
from multiagent.tools.text_processor import TextProcessor
from multiagent.config.settings import Settings
from multiagent.utils.logger import get_logger
from multiagent.utils.performance import PerformanceMonitor

logger = get_logger(__name__)


class EducationSystem:
    """智能教育系统"""
    
    def __init__(self):
        """初始化系统"""
        self.settings = Settings()
        self.agent = None
        self.knowledge_base = None
        self.text_processor = None
        self.performance_monitor = PerformanceMonitor()
        self.student_profiles = {}
        self.learning_sessions = []
        
    async def initialize(self):
        """初始化系统组件"""
        try:
            # 初始化教育智能体
            agent_config = self.settings.get_agent_config("education_agent")
            self.agent = EducationAgent(
                name="智能教师",
                description="专业的个性化教育和学习指导智能体",
                config=agent_config
            )
            
            # 初始化工具
            await self._initialize_tools()
            
            # 加载教育知识库
            await self._load_education_knowledge()
            
            logger.info("智能教育系统初始化完成")
            
        except Exception as e:
            logger.error(f"系统初始化失败: {e}")
            raise
    
    async def _initialize_tools(self):
        """初始化教育工具"""
        # 知识库工具
        self.knowledge_base = KnowledgeBase(
            config=self.settings.get_tool_config("knowledge_base")
        )
        
        # 文本处理工具
        self.text_processor = TextProcessor(
            config=self.settings.get_tool_config("text_processor")
        )
        
        # 注册工具到智能体
        self.agent.register_tool("knowledge_base", self.knowledge_base)
        self.agent.register_tool("text_processor", self.text_processor)
    
    async def _load_education_knowledge(self):
        """加载教育知识库"""
        education_knowledge = [
            {
                "title": "学习理论基础",
                "content": "包括行为主义、认知主义、建构主义等主要学习理论，以及它们在教育实践中的应用。",
                "category": "learning_theory",
                "subject": "教育学",
                "level": "基础"
            },
            {
                "title": "个性化学习方法",
                "content": "根据学生的学习风格、能力水平和兴趣特点，制定个性化的学习计划和教学策略。",
                "category": "teaching_method",
                "subject": "教育学",
                "level": "进阶"
            },
            {
                "title": "数学基础概念",
                "content": "包括数与运算、代数、几何、统计与概率等数学基础概念和原理。",
                "category": "subject_knowledge",
                "subject": "数学",
                "level": "基础"
            },
            {
                "title": "语文阅读理解",
                "content": "培养学生的阅读理解能力，包括文本分析、主题提取、推理判断等技能。",
                "category": "subject_knowledge",
                "subject": "语文",
                "level": "基础"
            },
            {
                "title": "英语语法规则",
                "content": "英语语法的基本规则，包括时态、语态、句型结构等核心语法知识。",
                "category": "subject_knowledge",
                "subject": "英语",
                "level": "基础"
            },
            {
                "title": "科学实验方法",
                "content": "科学实验的设计原则、实施步骤和结果分析方法，培养学生的科学思维。",
                "category": "subject_knowledge",
                "subject": "科学",
                "level": "进阶"
            }
        ]
        
        for knowledge in education_knowledge:
            await self.knowledge_base.add_knowledge(**knowledge)
    
    async def create_student_profile(self, student_id: str, student_info: Dict[str, Any]) -> Dict[str, Any]:
        """创建学生档案"""
        try:
            profile = {
                "student_id": student_id,
                "name": student_info.get("name", ""),
                "age": student_info.get("age", 0),
                "grade": student_info.get("grade", ""),
                "subjects": student_info.get("subjects", []),
                "learning_style": student_info.get("learning_style", "visual"),
                "strengths": student_info.get("strengths", []),
                "weaknesses": student_info.get("weaknesses", []),
                "interests": student_info.get("interests", []),
                "goals": student_info.get("goals", []),
                "created_at": datetime.now().isoformat(),
                "learning_progress": {},
                "assessment_history": []
            }
            
            self.student_profiles[student_id] = profile
            logger.info(f"已创建学生档案: {student_id}")
            
            return profile
            
        except Exception as e:
            logger.error(f"创建学生档案失败: {e}")
            raise
    
    async def assess_student_level(self, student_id: str, subject: str, questions: List[Dict[str, Any]]) -> Dict[str, Any]:
        """评估学生水平"""
        try:
            with self.performance_monitor.measure("student_assessment"):
                if student_id not in self.student_profiles:
                    raise ValueError(f"学生档案不存在: {student_id}")
                
                # 构建评估提示
                prompt = f"""
                请根据以下问题和答案评估学生在{subject}科目的水平：
                
                问题和答案：
                {json.dumps(questions, ensure_ascii=False, indent=2)}
                
                请提供：
                1. 总体水平评估（初级/中级/高级）
                2. 具体能力分析
                3. 知识点掌握情况
                4. 学习建议
                5. 推荐学习资源
                """
                
                assessment = await self.agent.process_message(prompt)
                
                # 计算分数
                correct_answers = sum(1 for q in questions if q.get("is_correct", False))
                total_questions = len(questions)
                score = (correct_answers / total_questions) * 100 if total_questions > 0 else 0
                
                result = {
                    "student_id": student_id,
                    "subject": subject,
                    "timestamp": datetime.now().isoformat(),
                    "score": score,
                    "correct_answers": correct_answers,
                    "total_questions": total_questions,
                    "assessment": assessment,
                    "level": self._determine_level(score)
                }
                
                # 更新学生档案
                self.student_profiles[student_id]["assessment_history"].append(result)
                self.student_profiles[student_id]["learning_progress"][subject] = {
                    "current_level": result["level"],
                    "last_score": score,
                    "last_assessment": datetime.now().isoformat()
                }
                
                return result
                
        except Exception as e:
            logger.error(f"学生水平评估失败: {e}")
            raise
    
    def _determine_level(self, score: float) -> str:
        """根据分数确定水平等级"""
        if score >= 80:
            return "高级"
        elif score >= 60:
            return "中级"
        else:
            return "初级"
    
    async def generate_learning_plan(self, student_id: str, subject: str, duration_weeks: int = 4) -> Dict[str, Any]:
        """生成个性化学习计划"""
        try:
            with self.performance_monitor.measure("learning_plan_generation"):
                if student_id not in self.student_profiles:
                    raise ValueError(f"学生档案不存在: {student_id}")
                
                profile = self.student_profiles[student_id]
                
                # 获取相关知识
                knowledge_results = await self.knowledge_base.search(
                    query=f"{subject} 学习方法",
                    top_k=5
                )
                
                prompt = f"""
                请为以下学生制定{duration_weeks}周的{subject}学习计划：
                
                学生信息：
                {json.dumps(profile, ensure_ascii=False, indent=2)}
                
                相关知识：
                {json.dumps(knowledge_results, ensure_ascii=False, indent=2)}
                
                请提供：
                1. 学习目标设定
                2. 周次学习安排
                3. 每日学习任务
                4. 练习题推荐
                5. 评估节点设置
                6. 学习资源推荐
                """
                
                plan = await self.agent.process_message(prompt)
                
                result = {
                    "student_id": student_id,
                    "subject": subject,
                    "duration_weeks": duration_weeks,
                    "timestamp": datetime.now().isoformat(),
                    "plan": plan,
                    "status": "active"
                }
                
                return result
                
        except Exception as e:
            logger.error(f"学习计划生成失败: {e}")
            raise
    
    async def provide_tutoring(self, student_id: str, question: str, context: Optional[str] = None) -> Dict[str, Any]:
        """提供个性化辅导"""
        try:
            with self.performance_monitor.measure("tutoring_session"):
                if student_id not in self.student_profiles:
                    raise ValueError(f"学生档案不存在: {student_id}")
                
                profile = self.student_profiles[student_id]
                
                # 搜索相关知识
                knowledge_results = await self.knowledge_base.search(
                    query=question,
                    top_k=3
                )
                
                # 构建个性化辅导提示
                prompt = f"""
                作为智能教师，请为以下学生提供个性化辅导：
                
                学生档案：
                - 姓名：{profile['name']}
                - 年级：{profile['grade']}
                - 学习风格：{profile['learning_style']}
                - 优势：{profile['strengths']}
                - 薄弱点：{profile['weaknesses']}
                
                学生问题：{question}
                
                上下文信息：{context or '无'}
                
                相关知识：
                {json.dumps(knowledge_results, ensure_ascii=False, indent=2)}
                
                请提供：
                1. 问题解答
                2. 概念解释
                3. 学习方法建议
                4. 相关练习推荐
                5. 鼓励和指导
                
                请根据学生的学习风格和水平调整解释方式。
                """
                
                response = await self.agent.process_message(prompt)
                
                # 记录辅导会话
                session = {
                    "student_id": student_id,
                    "timestamp": datetime.now().isoformat(),
                    "question": question,
                    "context": context,
                    "response": response,
                    "knowledge_used": len(knowledge_results)
                }
                
                self.learning_sessions.append(session)
                
                return session
                
        except Exception as e:
            logger.error(f"个性化辅导失败: {e}")
            raise
    
    async def generate_practice_questions(self, student_id: str, subject: str, topic: str, difficulty: str = "medium", count: int = 5) -> Dict[str, Any]:
        """生成练习题"""
        try:
            with self.performance_monitor.measure("question_generation"):
                if student_id not in self.student_profiles:
                    raise ValueError(f"学生档案不存在: {student_id}")
                
                profile = self.student_profiles[student_id]
                
                prompt = f"""
                请为以下学生生成{count}道{subject}科目{topic}主题的练习题：
                
                学生信息：
                - 年级：{profile['grade']}
                - 当前水平：{profile['learning_progress'].get(subject, {}).get('current_level', '中级')}
                
                要求：
                - 难度：{difficulty}
                - 题目数量：{count}
                - 包含选择题、填空题、解答题等多种题型
                - 每题提供标准答案和解析
                - 适合学生当前水平
                
                请以JSON格式返回，包含题目、选项（如适用）、答案和解析。
                """
                
                questions_text = await self.agent.process_message(prompt)
                
                result = {
                    "student_id": student_id,
                    "subject": subject,
                    "topic": topic,
                    "difficulty": difficulty,
                    "count": count,
                    "timestamp": datetime.now().isoformat(),
                    "questions": questions_text
                }
                
                return result
                
        except Exception as e:
            logger.error(f"练习题生成失败: {e}")
            raise
    
    async def analyze_learning_progress(self, student_id: str) -> Dict[str, Any]:
        """分析学习进度"""
        try:
            if student_id not in self.student_profiles:
                raise ValueError(f"学生档案不存在: {student_id}")
            
            profile = self.student_profiles[student_id]
            
            # 获取学生的学习会话
            student_sessions = [
                session for session in self.learning_sessions
                if session["student_id"] == student_id
            ]
            
            prompt = f"""
            请分析以下学生的学习进度：
            
            学生档案：
            {json.dumps(profile, ensure_ascii=False, indent=2)}
            
            学习会话记录：
            {json.dumps(student_sessions[-10:], ensure_ascii=False, indent=2)}
            
            请提供：
            1. 学习进度总结
            2. 各科目表现分析
            3. 学习习惯评估
            4. 改进建议
            5. 下阶段学习重点
            """
            
            analysis = await self.agent.process_message(prompt)
            
            result = {
                "student_id": student_id,
                "timestamp": datetime.now().isoformat(),
                "analysis": analysis,
                "session_count": len(student_sessions),
                "subjects_studied": list(profile["learning_progress"].keys())
            }
            
            return result
            
        except Exception as e:
            logger.error(f"学习进度分析失败: {e}")
            raise
    
    async def interactive_teaching(self):
        """交互式教学模式"""
        print("欢迎使用智能教育系统！")
        print("可用命令：")
        print("1. create_student - 创建学生档案")
        print("2. assess - 评估学生水平")
        print("3. plan - 生成学习计划")
        print("4. tutor - 个性化辅导")
        print("5. practice - 生成练习题")
        print("6. progress - 分析学习进度")
        print("7. list_students - 查看学生列表")
        print("8. help - 显示帮助")
        print("9. quit - 退出系统")
        
        while True:
            try:
                command = input("\n请输入命令: ").strip().lower()
                
                if command == "quit":
                    break
                elif command == "create_student":
                    await self._interactive_create_student()
                elif command == "assess":
                    await self._interactive_assess_student()
                elif command == "plan":
                    await self._interactive_generate_plan()
                elif command == "tutor":
                    await self._interactive_tutoring()
                elif command == "practice":
                    await self._interactive_generate_practice()
                elif command == "progress":
                    await self._interactive_analyze_progress()
                elif command == "list_students":
                    self._list_students()
                elif command == "help":
                    print("请参考上面的命令列表")
                else:
                    print("未知命令，请输入 'help' 查看可用命令")
                    
            except KeyboardInterrupt:
                break
            except Exception as e:
                logger.error(f"交互式教学错误: {e}")
                print(f"发生错误: {e}")
    
    async def _interactive_create_student(self):
        """交互式创建学生档案"""
        print("\n=== 创建学生档案 ===")
        
        student_id = input("学生ID: ").strip()
        if student_id in self.student_profiles:
            print("学生档案已存在")
            return
        
        student_info = {
            "name": input("姓名: ").strip(),
            "age": int(input("年龄: ").strip() or "12"),
            "grade": input("年级: ").strip(),
            "subjects": input("学习科目（用逗号分隔）: ").strip().split(","),
            "learning_style": input("学习风格（visual/auditory/kinesthetic）: ").strip() or "visual",
            "strengths": input("优势（用逗号分隔）: ").strip().split(","),
            "weaknesses": input("薄弱点（用逗号分隔）: ").strip().split(","),
            "interests": input("兴趣爱好（用逗号分隔）: ").strip().split(","),
            "goals": input("学习目标（用逗号分隔）: ").strip().split(",")
        }
        
        profile = await self.create_student_profile(student_id, student_info)
        print(f"学生档案创建成功：{profile['name']}")
    
    async def _interactive_assess_student(self):
        """交互式学生评估"""
        print("\n=== 学生水平评估 ===")
        
        if not self.student_profiles:
            print("没有学生档案，请先创建")
            return
        
        student_id = input("学生ID: ").strip()
        if student_id not in self.student_profiles:
            print("学生档案不存在")
            return
        
        subject = input("评估科目: ").strip()
        
        # 示例评估问题
        questions = [
            {"question": "2 + 3 = ?", "answer": "5", "is_correct": True},
            {"question": "5 × 4 = ?", "answer": "20", "is_correct": True},
            {"question": "10 ÷ 2 = ?", "answer": "5", "is_correct": True}
        ]
        
        print("使用示例题目进行评估...")
        result = await self.assess_student_level(student_id, subject, questions)
        print(f"评估完成，得分：{result['score']:.1f}分，水平：{result['level']}")
    
    async def _interactive_generate_plan(self):
        """交互式生成学习计划"""
        print("\n=== 生成学习计划 ===")
        
        if not self.student_profiles:
            print("没有学生档案，请先创建")
            return
        
        student_id = input("学生ID: ").strip()
        if student_id not in self.student_profiles:
            print("学生档案不存在")
            return
        
        subject = input("学习科目: ").strip()
        duration = int(input("计划周数（默认4周）: ").strip() or "4")
        
        result = await self.generate_learning_plan(student_id, subject, duration)
        print(f"\n学习计划：\n{result['plan']}")
    
    async def _interactive_tutoring(self):
        """交互式辅导"""
        print("\n=== 个性化辅导 ===")
        
        if not self.student_profiles:
            print("没有学生档案，请先创建")
            return
        
        student_id = input("学生ID: ").strip()
        if student_id not in self.student_profiles:
            print("学生档案不存在")
            return
        
        question = input("学生问题: ").strip()
        context = input("上下文（可选）: ").strip() or None
        
        result = await self.provide_tutoring(student_id, question, context)
        print(f"\n辅导回答：\n{result['response']}")
    
    async def _interactive_generate_practice(self):
        """交互式生成练习题"""
        print("\n=== 生成练习题 ===")
        
        if not self.student_profiles:
            print("没有学生档案，请先创建")
            return
        
        student_id = input("学生ID: ").strip()
        if student_id not in self.student_profiles:
            print("学生档案不存在")
            return
        
        subject = input("科目: ").strip()
        topic = input("主题: ").strip()
        difficulty = input("难度（easy/medium/hard）: ").strip() or "medium"
        count = int(input("题目数量（默认5）: ").strip() or "5")
        
        result = await self.generate_practice_questions(student_id, subject, topic, difficulty, count)
        print(f"\n练习题：\n{result['questions']}")
    
    async def _interactive_analyze_progress(self):
        """交互式分析进度"""
        print("\n=== 学习进度分析 ===")
        
        if not self.student_profiles:
            print("没有学生档案，请先创建")
            return
        
        student_id = input("学生ID: ").strip()
        if student_id not in self.student_profiles:
            print("学生档案不存在")
            return
        
        result = await self.analyze_learning_progress(student_id)
        print(f"\n进度分析：\n{result['analysis']}")
    
    def _list_students(self):
        """列出所有学生"""
        print(f"\n=== 学生列表 ({len(self.student_profiles)} 名学生) ===")
        
        for student_id, profile in self.student_profiles.items():
            print(f"ID: {student_id}, 姓名: {profile['name']}, 年级: {profile['grade']}")


async def main():
    """主函数"""
    # 加载环境变量
    from dotenv import load_dotenv
    load_dotenv()
    
    system = EducationSystem()
    
    try:
        await system.initialize()
        await system.interactive_teaching()
        
    except KeyboardInterrupt:
        print("\n系统被用户中断")
    except Exception as e:
        logger.error(f"系统运行失败: {e}")
        sys.exit(1)


if __name__ == "__main__":
    asyncio.run(main())