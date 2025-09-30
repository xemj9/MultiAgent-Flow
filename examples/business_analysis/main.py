#!/usr/bin/env python3
"""
商业分析智能体示例
演示如何使用 MultiAgent-Flow 构建商业分析系统
"""

import asyncio
import json
import os
import sys
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Any, Optional

# 添加项目根目录到 Python 路径
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

from multiagent.agents.business_agent import BusinessAgent
from multiagent.tools.http_client import HTTPClient
from multiagent.tools.knowledge_base import KnowledgeBase
from multiagent.config.settings import Settings
from multiagent.utils.logger import get_logger
from multiagent.utils.performance import PerformanceMonitor

logger = get_logger(__name__)


class BusinessAnalysisSystem:
    """商业分析系统"""
    
    def __init__(self):
        """初始化系统"""
        self.settings = Settings()
        self.agent = None
        self.knowledge_base = None
        self.http_client = None
        self.performance_monitor = PerformanceMonitor()
        self.analysis_history = []
        
    async def initialize(self):
        """初始化系统组件"""
        try:
            # 初始化商业分析智能体
            agent_config = self.settings.get_agent_config("business_agent")
            self.agent = BusinessAgent(
                name="商业分析师",
                description="专业的商业数据分析和洞察生成智能体",
                config=agent_config
            )
            
            # 初始化工具
            await self._initialize_tools()
            
            # 加载商业知识库
            await self._load_business_knowledge()
            
            logger.info("商业分析系统初始化完成")
            
        except Exception as e:
            logger.error(f"系统初始化失败: {e}")
            raise
    
    async def _initialize_tools(self):
        """初始化分析工具"""
        # 知识库工具
        self.knowledge_base = KnowledgeBase(
            config=self.settings.get_tool_config("knowledge_base")
        )
        
        # HTTP 客户端（用于获取外部数据）
        self.http_client = HttpClient(
            config=self.settings.get_tool_config("http_client")
        )
        
        # 注册工具到智能体
        self.agent.register_tool("knowledge_base", self.knowledge_base)
        self.agent.register_tool("http_client", self.http_client)
    
    async def _load_business_knowledge(self):
        """加载商业分析知识库"""
        business_knowledge = [
            {
                "title": "SWOT分析方法",
                "content": "SWOT分析是一种战略规划工具，用于评估项目或企业的优势(Strengths)、劣势(Weaknesses)、机会(Opportunities)和威胁(Threats)。",
                "category": "analysis_method"
            },
            {
                "title": "财务比率分析",
                "content": "财务比率分析包括流动比率、速动比率、资产负债率、净资产收益率等关键指标，用于评估企业财务健康状况。",
                "category": "financial_analysis"
            },
            {
                "title": "市场趋势分析",
                "content": "市场趋势分析通过历史数据、行业报告、消费者行为等多维度数据，识别市场发展方向和商业机会。",
                "category": "market_analysis"
            },
            {
                "title": "竞争对手分析",
                "content": "竞争对手分析包括产品对比、价格策略、市场份额、营销策略等方面的深入研究。",
                "category": "competitor_analysis"
            }
        ]
        
        for knowledge in business_knowledge:
            await self.knowledge_base.add_knowledge(**knowledge)
    
    async def analyze_financial_data(self, financial_data: Dict[str, Any]) -> Dict[str, Any]:
        """分析财务数据"""
        try:
            with self.performance_monitor.measure("financial_analysis"):
                # 构建分析提示
                prompt = f"""
                请分析以下财务数据并提供专业洞察：
                
                财务数据：
                {json.dumps(financial_data, ensure_ascii=False, indent=2)}
                
                请从以下角度进行分析：
                1. 财务健康状况评估
                2. 盈利能力分析
                3. 现金流状况
                4. 风险评估
                5. 改进建议
                """
                
                analysis = await self.agent.process_message(prompt)
                
                result = {
                    "type": "financial_analysis",
                    "timestamp": datetime.now().isoformat(),
                    "data": financial_data,
                    "analysis": analysis,
                    "metrics": self._calculate_financial_metrics(financial_data)
                }
                
                self.analysis_history.append(result)
                return result
                
        except Exception as e:
            logger.error(f"财务数据分析失败: {e}")
            raise
    
    def _calculate_financial_metrics(self, data: Dict[str, Any]) -> Dict[str, float]:
        """计算财务指标"""
        metrics = {}
        
        try:
            # 基本财务比率计算
            if "revenue" in data and "cost" in data:
                metrics["gross_margin"] = (data["revenue"] - data["cost"]) / data["revenue"]
            
            if "current_assets" in data and "current_liabilities" in data:
                metrics["current_ratio"] = data["current_assets"] / data["current_liabilities"]
            
            if "total_debt" in data and "total_assets" in data:
                metrics["debt_ratio"] = data["total_debt"] / data["total_assets"]
            
            if "net_income" in data and "revenue" in data:
                metrics["net_margin"] = data["net_income"] / data["revenue"]
                
        except (KeyError, ZeroDivisionError) as e:
            logger.warning(f"财务指标计算警告: {e}")
        
        return metrics
    
    async def analyze_market_trends(self, market_data: Dict[str, Any]) -> Dict[str, Any]:
        """分析市场趋势"""
        try:
            with self.performance_monitor.measure("market_analysis"):
                prompt = f"""
                请分析以下市场数据并识别趋势：
                
                市场数据：
                {json.dumps(market_data, ensure_ascii=False, indent=2)}
                
                请提供：
                1. 市场趋势识别
                2. 增长机会分析
                3. 风险因素评估
                4. 战略建议
                5. 预测和展望
                """
                
                analysis = await self.agent.process_message(prompt)
                
                result = {
                    "type": "market_analysis",
                    "timestamp": datetime.now().isoformat(),
                    "data": market_data,
                    "analysis": analysis,
                    "trends": self._identify_trends(market_data)
                }
                
                self.analysis_history.append(result)
                return result
                
        except Exception as e:
            logger.error(f"市场趋势分析失败: {e}")
            raise
    
    def _identify_trends(self, data: Dict[str, Any]) -> List[str]:
        """识别数据趋势"""
        trends = []
        
        try:
            # 简单的趋势识别逻辑
            if "time_series" in data:
                series = data["time_series"]
                if len(series) >= 3:
                    recent_avg = sum(series[-3:]) / 3
                    earlier_avg = sum(series[:3]) / 3
                    
                    if recent_avg > earlier_avg * 1.1:
                        trends.append("上升趋势")
                    elif recent_avg < earlier_avg * 0.9:
                        trends.append("下降趋势")
                    else:
                        trends.append("稳定趋势")
            
            if "growth_rate" in data:
                rate = data["growth_rate"]
                if rate > 0.2:
                    trends.append("高速增长")
                elif rate > 0.05:
                    trends.append("稳定增长")
                elif rate < -0.05:
                    trends.append("负增长")
                    
        except Exception as e:
            logger.warning(f"趋势识别警告: {e}")
        
        return trends
    
    async def generate_swot_analysis(self, company_info: Dict[str, Any]) -> Dict[str, Any]:
        """生成SWOT分析"""
        try:
            with self.performance_monitor.measure("swot_analysis"):
                prompt = f"""
                请为以下公司信息生成详细的SWOT分析：
                
                公司信息：
                {json.dumps(company_info, ensure_ascii=False, indent=2)}
                
                请提供：
                1. 优势 (Strengths) - 内部积极因素
                2. 劣势 (Weaknesses) - 内部消极因素
                3. 机会 (Opportunities) - 外部积极因素
                4. 威胁 (Threats) - 外部消极因素
                5. 战略建议
                """
                
                analysis = await self.agent.process_message(prompt)
                
                result = {
                    "type": "swot_analysis",
                    "timestamp": datetime.now().isoformat(),
                    "company_info": company_info,
                    "analysis": analysis
                }
                
                self.analysis_history.append(result)
                return result
                
        except Exception as e:
            logger.error(f"SWOT分析失败: {e}")
            raise
    
    async def generate_business_report(self, 
                                     report_type: str = "comprehensive",
                                     time_period: str = "monthly") -> Dict[str, Any]:
        """生成商业报告"""
        try:
            with self.performance_monitor.measure("report_generation"):
                # 获取相关分析历史
                relevant_analyses = [
                    analysis for analysis in self.analysis_history
                    if self._is_relevant_analysis(analysis, time_period)
                ]
                
                prompt = f"""
                请基于以下分析数据生成{report_type}商业报告：
                
                分析数据：
                {json.dumps(relevant_analyses, ensure_ascii=False, indent=2)}
                
                报告要求：
                1. 执行摘要
                2. 关键发现
                3. 数据洞察
                4. 风险评估
                5. 行动建议
                6. 未来展望
                """
                
                report = await self.agent.process_message(prompt)
                
                result = {
                    "type": "business_report",
                    "report_type": report_type,
                    "time_period": time_period,
                    "timestamp": datetime.now().isoformat(),
                    "report": report,
                    "data_sources": len(relevant_analyses),
                    "performance_metrics": self.performance_monitor.get_metrics()
                }
                
                return result
                
        except Exception as e:
            logger.error(f"商业报告生成失败: {e}")
            raise
    
    def _is_relevant_analysis(self, analysis: Dict[str, Any], time_period: str) -> bool:
        """判断分析是否与时间周期相关"""
        try:
            analysis_time = datetime.fromisoformat(analysis["timestamp"])
            now = datetime.now()
            
            if time_period == "daily":
                return (now - analysis_time).days <= 1
            elif time_period == "weekly":
                return (now - analysis_time).days <= 7
            elif time_period == "monthly":
                return (now - analysis_time).days <= 30
            else:
                return True
                
        except Exception:
            return True
    
    async def interactive_analysis(self):
        """交互式分析模式"""
        print("欢迎使用商业分析系统！")
        print("可用命令：")
        print("1. financial - 财务数据分析")
        print("2. market - 市场趋势分析")
        print("3. swot - SWOT分析")
        print("4. report - 生成商业报告")
        print("5. history - 查看分析历史")
        print("6. help - 显示帮助")
        print("7. quit - 退出系统")
        
        while True:
            try:
                command = input("\n请输入命令: ").strip().lower()
                
                if command == "quit":
                    break
                elif command == "financial":
                    await self._interactive_financial_analysis()
                elif command == "market":
                    await self._interactive_market_analysis()
                elif command == "swot":
                    await self._interactive_swot_analysis()
                elif command == "report":
                    await self._interactive_report_generation()
                elif command == "history":
                    self._show_analysis_history()
                elif command == "help":
                    print("请参考上面的命令列表")
                else:
                    print("未知命令，请输入 'help' 查看可用命令")
                    
            except KeyboardInterrupt:
                break
            except Exception as e:
                logger.error(f"交互式分析错误: {e}")
                print(f"发生错误: {e}")
    
    async def _interactive_financial_analysis(self):
        """交互式财务分析"""
        print("\n=== 财务数据分析 ===")
        
        # 示例财务数据
        sample_data = {
            "revenue": 1000000,
            "cost": 600000,
            "current_assets": 500000,
            "current_liabilities": 200000,
            "total_debt": 300000,
            "total_assets": 800000,
            "net_income": 150000
        }
        
        print("使用示例数据进行分析...")
        result = await self.analyze_financial_data(sample_data)
        print(f"\n分析结果：\n{result['analysis']}")
        print(f"\n财务指标：{result['metrics']}")
    
    async def _interactive_market_analysis(self):
        """交互式市场分析"""
        print("\n=== 市场趋势分析 ===")
        
        # 示例市场数据
        sample_data = {
            "market_size": 5000000,
            "growth_rate": 0.15,
            "time_series": [100, 110, 125, 140, 160, 180],
            "competitors": 5,
            "market_share": 0.12
        }
        
        print("使用示例数据进行分析...")
        result = await self.analyze_market_trends(sample_data)
        print(f"\n分析结果：\n{result['analysis']}")
        print(f"\n识别趋势：{result['trends']}")
    
    async def _interactive_swot_analysis(self):
        """交互式SWOT分析"""
        print("\n=== SWOT分析 ===")
        
        # 示例公司信息
        sample_info = {
            "company_name": "示例科技公司",
            "industry": "人工智能",
            "employees": 150,
            "revenue": 10000000,
            "market_position": "中等",
            "key_products": ["AI助手", "数据分析平台"],
            "main_competitors": ["竞争对手A", "竞争对手B"]
        }
        
        print("使用示例数据进行分析...")
        result = await self.generate_swot_analysis(sample_info)
        print(f"\n分析结果：\n{result['analysis']}")
    
    async def _interactive_report_generation(self):
        """交互式报告生成"""
        print("\n=== 商业报告生成 ===")
        
        if not self.analysis_history:
            print("没有可用的分析数据，请先进行一些分析")
            return
        
        result = await self.generate_business_report()
        print(f"\n商业报告：\n{result['report']}")
        print(f"\n数据源数量：{result['data_sources']}")
    
    def _show_analysis_history(self):
        """显示分析历史"""
        print(f"\n=== 分析历史 ({len(self.analysis_history)} 条记录) ===")
        
        for i, analysis in enumerate(self.analysis_history, 1):
            print(f"{i}. {analysis['type']} - {analysis['timestamp']}")


async def main():
    """主函数"""
    # 加载环境变量
    from dotenv import load_dotenv
    load_dotenv()
    
    system = BusinessAnalysisSystem()
    
    try:
        await system.initialize()
        await system.interactive_analysis()
        
    except KeyboardInterrupt:
        print("\n系统被用户中断")
    except Exception as e:
        logger.error(f"系统运行失败: {e}")
        sys.exit(1)


if __name__ == "__main__":
    asyncio.run(main())