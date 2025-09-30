"""Business Agent implementation for business analysis and consulting."""

import asyncio
from typing import Dict, List, Any, Optional
from datetime import datetime

from .chinese_agent import ChineseAgent
from ..tools.knowledge_base import KnowledgeBase
from ..tools.sentiment_analyzer import SentimentAnalyzer
from ..utils.logger import get_logger
from ..utils.trace import TraceRecorder

logger = get_logger(__name__)


class BusinessAgent(ChineseAgent):
    """
    商业分析Agent
    
    专门用于商业分析、市场研究、财务分析等商业场景的智能体。
    继承自ChineseAgent，具备中文优化能力。
    """
    
    def __init__(self, config: Dict[str, Any]):
        """
        初始化商业分析Agent
        
        Args:
            config: Agent配置字典
        """
        super().__init__(config)
        self.agent_type = "business"
        
        # 商业分析专用工具
        self.knowledge_base = None
        self.sentiment_analyzer = None
        
        # 商业分析配置
        self.business_config = config.get("business_analysis", {})
        self.analysis_types = self.business_config.get("analysis_types", [
            "市场分析", "竞争分析", "财务分析", "风险评估", "商业计划"
        ])
        
        # 数据源配置
        self.data_sources = self.business_config.get("data_sources", {})
        
        logger.info(f"BusinessAgent initialized with config: {self.business_config}")
    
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
            
            # 初始化知识库
            if self.business_config.get("knowledge_base", {}).get("enabled", True):
                kb_config = self.business_config.get("knowledge_base", {})
                self.knowledge_base = KnowledgeBase(kb_config)
                await self.knowledge_base.initialize()
                logger.info("Knowledge base initialized for business analysis")
            
            # 初始化情感分析器
            if self.business_config.get("sentiment_analysis", {}).get("enabled", True):
                sa_config = self.business_config.get("sentiment_analysis", {})
                self.sentiment_analyzer = SentimentAnalyzer(sa_config)
                await self.sentiment_analyzer.initialize()
                logger.info("Sentiment analyzer initialized for business analysis")
            
            self.is_initialized = True
            logger.info("BusinessAgent initialization completed successfully")
            return True
            
        except Exception as e:
            logger.error(f"Failed to initialize BusinessAgent: {str(e)}")
            return False
    
    async def run(self, query: str, context: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """
        执行商业分析任务
        
        Args:
            query: 用户查询
            context: 上下文信息
            
        Returns:
            Dict[str, Any]: 分析结果
        """
        if not self.is_initialized:
            raise RuntimeError("BusinessAgent not initialized")
        
        trace = TraceRecorder(f"business_analysis_{datetime.now().isoformat()}")
        trace.start()
        
        try:
            # 记录输入
            trace.add_input("query", query)
            trace.add_input("context", context or {})
            
            # 预处理查询
            processed_query = await self._preprocess_business_query(query, context)
            trace.add_step("query_preprocessing", processed_query)
            
            # 分析查询类型
            analysis_type = await self._identify_analysis_type(processed_query)
            trace.add_step("analysis_type_identification", analysis_type)
            
            # 收集相关数据
            relevant_data = await self._collect_business_data(processed_query, analysis_type, context)
            trace.add_step("data_collection", relevant_data)
            
            # 执行商业分析
            analysis_result = await self._perform_business_analysis(
                processed_query, analysis_type, relevant_data, context
            )
            trace.add_step("business_analysis", analysis_result)
            
            # 生成商业建议
            recommendations = await self._generate_business_recommendations(
                analysis_result, analysis_type, context
            )
            trace.add_step("recommendation_generation", recommendations)
            
            # 构建最终响应
            response = await self._build_business_response(
                processed_query, analysis_result, recommendations, context
            )
            
            trace.add_output("response", response)
            trace.end()
            
            # 记录执行轨迹
            self.execution_history.append(trace.to_dict())
            
            logger.info(f"Business analysis completed for query: {query[:100]}...")
            return response
            
        except Exception as e:
            trace.add_error(str(e))
            trace.end()
            logger.error(f"Error in business analysis: {str(e)}")
            raise
    
    async def _preprocess_business_query(self, query: str, context: Optional[Dict[str, Any]]) -> Dict[str, Any]:
        """
        预处理商业查询
        
        Args:
            query: 用户查询
            context: 上下文信息
            
        Returns:
            Dict[str, Any]: 预处理结果
        """
        # 提取商业关键词
        business_keywords = await self._extract_business_keywords(query)
        
        # 提取时间范围
        time_range = await self._extract_time_range(query)
        
        # 提取地理范围
        geographic_scope = await self._extract_geographic_scope(query)
        
        # 提取数值信息
        numerical_data = await self._extract_numerical_data(query)
        
        # 识别查询意图
        query_intent = await self._identify_query_intent(query)
        
        return {
            "original_query": query,
            "processed_text": query.strip().lower(),
            "business_keywords": business_keywords,
            "time_range": time_range,
            "geographic_scope": geographic_scope,
            "numerical_data": numerical_data,
            "query_intent": query_intent,
            "context": context or {}
        }
    
    async def _extract_numerical_data(self, text: str) -> Dict[str, Any]:
        """提取数值信息"""
        import re
        
        numerical_patterns = {
            "percentages": r"(\d+(?:\.\d+)?)[%％]",
            "currency": r"[¥$€£](\d+(?:,\d{3})*(?:\.\d{2})?)",
            "numbers": r"\b(\d+(?:,\d{3})*(?:\.\d+)?)\b",
            "ratios": r"(\d+(?:\.\d+)?):(\d+(?:\.\d+)?)"
        }
        
        extracted_data = {}
        for pattern_name, pattern in numerical_patterns.items():
            matches = re.findall(pattern, text)
            if matches:
                extracted_data[pattern_name] = matches
        
        return extracted_data
    
    async def _identify_query_intent(self, query: str) -> str:
        """识别查询意图"""
        intent_keywords = {
            "analysis": ["分析", "研究", "评估", "调研"],
            "comparison": ["比较", "对比", "差异", "优劣"],
            "prediction": ["预测", "趋势", "未来", "展望"],
            "recommendation": ["建议", "推荐", "方案", "策略"],
            "explanation": ["解释", "说明", "原因", "为什么"]
        }
        
        for intent, keywords in intent_keywords.items():
            if any(keyword in query for keyword in keywords):
                return intent
        
        return "general"
    
    async def _identify_analysis_type(self, processed_query: Dict[str, Any]) -> str:
        """
        识别分析类型
        
        Args:
            processed_query: 预处理后的查询
            
        Returns:
            str: 分析类型
        """
        text = processed_query["processed_text"]
        keywords = processed_query["business_keywords"]
        
        # 分析类型关键词映射
        type_keywords = {
            "市场分析": ["市场", "需求", "客户", "用户", "消费者", "市场份额", "市场规模"],
            "竞争分析": ["竞争", "对手", "竞品", "比较", "优势", "劣势", "差异化"],
            "财务分析": ["财务", "收入", "成本", "利润", "现金流", "投资", "ROI", "财报"],
            "风险评估": ["风险", "威胁", "挑战", "不确定性", "风险评估", "风险管理"],
            "商业计划": ["计划", "策略", "战略", "规划", "目标", "方案", "建议"],
            "行业分析": ["行业", "产业", "趋势", "发展", "前景", "机会"],
            "产品分析": ["产品", "功能", "特性", "用户体验", "产品定位"]
        }
        
        # 计算每种类型的匹配分数
        type_scores = {}
        for analysis_type, type_keywords_list in type_keywords.items():
            score = 0
            for keyword in type_keywords_list:
                if keyword in text:
                    score += 2
                if keyword in keywords:
                    score += 3
            type_scores[analysis_type] = score
        
        # 返回得分最高的分析类型
        if type_scores:
            best_type = max(type_scores, key=type_scores.get)
            if type_scores[best_type] > 0:
                return best_type
        
        return "综合分析"  # 默认类型
    
    async def _collect_business_data(self, processed_query: Dict[str, Any], 
                                   analysis_type: str, context: Optional[Dict[str, Any]]) -> Dict[str, Any]:
        """
        收集商业数据
        
        Args:
            processed_query: 预处理后的查询
            analysis_type: 分析类型
            context: 上下文
            
        Returns:
            Dict[str, Any]: 收集到的数据
        """
        data = {
            "knowledge_base_results": [],
            "market_data": {},
            "financial_data": {},
            "industry_data": {},
            "competitor_data": {}
        }
        
        try:
            # 从知识库搜索相关信息
            if self.knowledge_base:
                kb_query = processed_query["processed_text"]
                kb_results = await self.knowledge_base.search(
                    query=kb_query,
                    top_k=10,
                    filters={"category": analysis_type}
                )
                data["knowledge_base_results"] = kb_results
            
            # 根据分析类型收集特定数据
            if analysis_type == "市场分析":
                data["market_data"] = await self._collect_market_data(processed_query)
            elif analysis_type == "财务分析":
                data["financial_data"] = await self._collect_financial_data(processed_query)
            elif analysis_type == "竞争分析":
                data["competitor_data"] = await self._collect_competitor_data(processed_query)
            elif analysis_type == "行业分析":
                data["industry_data"] = await self._collect_industry_data(processed_query)
            
            return data
            
        except Exception as e:
            logger.error(f"Error collecting business data: {str(e)}")
            return data
    
    async def _perform_business_analysis(self, processed_query: Dict[str, Any], 
                                       analysis_type: str, relevant_data: Dict[str, Any],
                                       context: Optional[Dict[str, Any]]) -> Dict[str, Any]:
        """
        执行商业分析
        
        Args:
            processed_query: 预处理后的查询
            analysis_type: 分析类型
            relevant_data: 相关数据
            context: 上下文
            
        Returns:
            Dict[str, Any]: 分析结果
        """
        # 构建分析提示词
        analysis_prompt = await self._build_analysis_prompt(
            processed_query, analysis_type, relevant_data, context
        )
        
        # 调用模型进行分析
        analysis_result = await self._call_model(analysis_prompt)
        
        # 结构化分析结果
        structured_result = await self._structure_analysis_result(
            analysis_result, analysis_type
        )
        
        return structured_result
    
    async def _generate_business_recommendations(self, analysis_result: Dict[str, Any], 
                                               analysis_type: str, 
                                               context: Optional[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        生成商业建议
        
        Args:
            analysis_result: 分析结果
            analysis_type: 分析类型
            context: 上下文
            
        Returns:
            List[Dict[str, Any]]: 建议列表
        """
        recommendations = []
        
        # 根据分析类型生成特定建议
        if analysis_type == "市场分析":
            recommendations.extend(await self._generate_market_recommendations(analysis_result))
        elif analysis_type == "财务分析":
            recommendations.extend(await self._generate_financial_recommendations(analysis_result))
        elif analysis_type == "竞争分析":
            recommendations.extend(await self._generate_competitive_recommendations(analysis_result))
        elif analysis_type == "风险评估":
            recommendations.extend(await self._generate_risk_recommendations(analysis_result))
        
        # 添加通用商业建议
        recommendations.extend(await self._generate_general_recommendations(analysis_result))
        
        # 按优先级排序
        recommendations.sort(key=lambda x: x.get("priority", 0), reverse=True)
        
        return recommendations[:10]  # 返回前10个建议
    
    async def _build_business_response(self, processed_query: Dict[str, Any], 
                                     analysis_result: Dict[str, Any],
                                     recommendations: List[Dict[str, Any]], 
                                     context: Optional[Dict[str, Any]]) -> Dict[str, Any]:
        """
        构建商业分析响应
        
        Args:
            processed_query: 预处理后的查询
            analysis_result: 分析结果
            recommendations: 建议列表
            context: 上下文
            
        Returns:
            Dict[str, Any]: 最终响应
        """
        return {
            "query": processed_query["original_query"],
            "analysis_type": analysis_result.get("analysis_type", "综合分析"),
            "summary": analysis_result.get("summary", ""),
            "key_findings": analysis_result.get("key_findings", []),
            "analysis_details": analysis_result.get("details", {}),
            "recommendations": recommendations,
            "confidence_score": analysis_result.get("confidence", 0.8),
            "data_sources": analysis_result.get("data_sources", []),
            "timestamp": datetime.now().isoformat(),
            "agent_type": self.agent_type
        }
    
    # 辅助方法
    async def _extract_business_keywords(self, text: str) -> List[str]:
        """提取商业关键词"""
        # 使用中文分词和关键词提取
        keywords = await self._extract_chinese_keywords(text)
        
        # 过滤商业相关关键词
        business_keywords = []
        business_terms = self.business_config.get("business_vocabulary", [])
        
        for keyword in keywords:
            if any(term in keyword for term in business_terms):
                business_keywords.append(keyword)
        
        return business_keywords
    
    async def _extract_time_range(self, text: str) -> Dict[str, Any]:
        """提取时间范围"""
        import re
        
        time_patterns = {
            "年": r"(\d{4})年",
            "季度": r"(\d{4})年?第?([一二三四1234])季度",
            "月": r"(\d{4})年?(\d{1,2})月",
            "近期": r"(近|最近)([一二三四五六七八九十\d]+)(年|月|季度|天)"
        }
        
        time_info = {}
        for pattern_name, pattern in time_patterns.items():
            matches = re.findall(pattern, text)
            if matches:
                time_info[pattern_name] = matches
        
        return time_info
    
    async def _extract_geographic_scope(self, text: str) -> List[str]:
        """提取地理范围"""
        geo_keywords = ["中国", "美国", "欧洲", "亚洲", "全球", "国内", "海外", "北京", "上海", "深圳"]
        found_locations = []
        
        for location in geo_keywords:
            if location in text:
                found_locations.append(location)
        
        return found_locations
    
    async def _collect_market_data(self, processed_query: Dict[str, Any]) -> Dict[str, Any]:
        """收集市场数据"""
        market_data = {
            "market_size": {},
            "growth_rate": {},
            "key_players": [],
            "trends": [],
            "segments": {},
            "consumer_behavior": {}
        }
        
        try:
            # 从知识库搜索市场相关信息
            if self.knowledge_base:
                market_query = f"市场 {' '.join(processed_query['business_keywords'])}"
                kb_results = await self.knowledge_base.search(
                    query=market_query,
                    top_k=10,
                    filters={"category": "market"}
                )
                
                # 解析知识库结果
                for result in kb_results:
                    content = result.get("content", "")
                    if "市场规模" in content or "市场份额" in content:
                        market_data["market_size"]["description"] = content[:200]
                    elif "增长" in content or "趋势" in content:
                        market_data["trends"].append(content[:150])
            
            # 添加默认市场分析框架
            market_data["analysis_framework"] = {
                "porter_five_forces": ["供应商议价能力", "买方议价能力", "新进入者威胁", "替代品威胁", "行业竞争程度"],
                "pestel_factors": ["政治因素", "经济因素", "社会因素", "技术因素", "环境因素", "法律因素"]
            }
            
        except Exception as e:
            logger.error(f"Error collecting market data: {e}")
        
        return market_data
    
    async def _collect_financial_data(self, processed_query: Dict[str, Any]) -> Dict[str, Any]:
        """收集财务数据"""
        financial_data = {
            "revenue_metrics": {},
            "profitability_ratios": {},
            "liquidity_ratios": {},
            "efficiency_ratios": {},
            "leverage_ratios": {},
            "market_ratios": {},
            "cash_flow_analysis": {}
        }
        
        try:
            # 从知识库搜索财务相关信息
            if self.knowledge_base:
                financial_query = f"财务 {' '.join(processed_query['business_keywords'])}"
                kb_results = await self.knowledge_base.search(
                    query=financial_query,
                    top_k=10,
                    filters={"category": "financial"}
                )
                
                # 解析财务指标
                for result in kb_results:
                    content = result.get("content", "")
                    if "收入" in content or "营收" in content:
                        financial_data["revenue_metrics"]["description"] = content[:200]
                    elif "利润" in content or "盈利" in content:
                        financial_data["profitability_ratios"]["description"] = content[:200]
            
            # 添加财务分析框架
            financial_data["analysis_framework"] = {
                "dupont_analysis": ["净资产收益率", "资产周转率", "权益乘数", "销售净利率"],
                "financial_health_indicators": ["流动比率", "速动比率", "资产负债率", "利息保障倍数"]
            }
            
        except Exception as e:
            logger.error(f"Error collecting financial data: {e}")
        
        return financial_data
    
    async def _collect_competitor_data(self, processed_query: Dict[str, Any]) -> Dict[str, Any]:
        """收集竞争对手数据"""
        competitor_data = {
            "main_competitors": [],
            "market_share": {},
            "competitive_advantages": [],
            "weaknesses": [],
            "pricing_strategy": {},
            "product_comparison": {},
            "swot_analysis": {}
        }
        
        try:
            # 从知识库搜索竞争相关信息
            if self.knowledge_base:
                competitor_query = f"竞争 对手 {' '.join(processed_query['business_keywords'])}"
                kb_results = await self.knowledge_base.search(
                    query=competitor_query,
                    top_k=10,
                    filters={"category": "competitor"}
                )
                
                # 解析竞争信息
                for result in kb_results:
                    content = result.get("content", "")
                    if "竞争对手" in content or "主要玩家" in content:
                        competitor_data["main_competitors"].append(content[:150])
                    elif "优势" in content:
                        competitor_data["competitive_advantages"].append(content[:150])
            
            # 添加竞争分析框架
            competitor_data["analysis_framework"] = {
                "competitive_forces": ["直接竞争者", "间接竞争者", "潜在进入者", "替代产品"],
                "comparison_dimensions": ["产品质量", "价格策略", "品牌影响力", "渠道覆盖", "技术实力"]
            }
            
        except Exception as e:
            logger.error(f"Error collecting competitor data: {e}")
        
        return competitor_data
    
    async def _collect_industry_data(self, processed_query: Dict[str, Any]) -> Dict[str, Any]:
        """收集行业数据"""
        industry_data = {
            "industry_overview": {},
            "growth_trends": [],
            "key_drivers": [],
            "challenges": [],
            "regulatory_environment": {},
            "technology_trends": [],
            "value_chain_analysis": {}
        }
        
        try:
            # 从知识库搜索行业相关信息
            if self.knowledge_base:
                industry_query = f"行业 {' '.join(processed_query['business_keywords'])}"
                kb_results = await self.knowledge_base.search(
                    query=industry_query,
                    top_k=10,
                    filters={"category": "industry"}
                )
                
                # 解析行业信息
                for result in kb_results:
                    content = result.get("content", "")
                    if "趋势" in content or "发展" in content:
                        industry_data["growth_trends"].append(content[:150])
                    elif "挑战" in content or "问题" in content:
                        industry_data["challenges"].append(content[:150])
            
            # 添加行业分析框架
            industry_data["analysis_framework"] = {
                "industry_lifecycle": ["新兴期", "成长期", "成熟期", "衰退期"],
                "success_factors": ["技术创新", "成本控制", "品牌建设", "渠道管理", "人才储备"]
            }
            
        except Exception as e:
            logger.error(f"Error collecting industry data: {e}")
        
        return industry_data

    async def _build_analysis_prompt(self, processed_query: Dict[str, Any], 
                                   analysis_type: str, relevant_data: Dict[str, Any],
                                   context: Optional[Dict[str, Any]]) -> str:
        """构建分析提示词"""
        prompt = f"""
作为专业的商业分析师，请对以下问题进行{analysis_type}：

问题：{processed_query['original_query']}

相关数据：
{self._format_data_for_prompt(relevant_data)}

请提供：
1. 核心发现和洞察
2. 详细分析过程
3. 数据支撑的结论
4. 潜在风险和机会
5. 可行性建议

请用专业、客观的语言进行分析，并确保结论有数据支撑。
"""
        return prompt
    
    def _format_data_for_prompt(self, data: Dict[str, Any]) -> str:
        """格式化数据用于提示词"""
        formatted_parts = []
        
        if data.get("knowledge_base_results"):
            formatted_parts.append("知识库信息：")
            for result in data["knowledge_base_results"][:5]:
                formatted_parts.append(f"- {result.get('content', '')[:200]}...")
        
        for key, value in data.items():
            if key != "knowledge_base_results" and value:
                formatted_parts.append(f"{key}: {str(value)[:300]}...")
        
        return "\n".join(formatted_parts)
    
    async def _structure_analysis_result(self, analysis_result: str, analysis_type: str) -> Dict[str, Any]:
        """结构化分析结果"""
        return {
            "analysis_type": analysis_type,
            "summary": analysis_result[:500] + "..." if len(analysis_result) > 500 else analysis_result,
            "key_findings": [],  # 需要从结果中提取
            "details": {"raw_analysis": analysis_result},
            "confidence": 0.8,
            "data_sources": ["knowledge_base", "internal_analysis"]
        }
    
    async def _generate_market_recommendations(self, analysis_result: Dict[str, Any]) -> List[Dict[str, Any]]:
        """生成市场建议"""
        return [
            {
                "title": "市场机会识别",
                "description": "基于市场分析结果，识别潜在的市场机会",
                "priority": 9,
                "category": "market_opportunity"
            }
        ]
    
    async def _generate_financial_recommendations(self, analysis_result: Dict[str, Any]) -> List[Dict[str, Any]]:
        """生成财务建议"""
        return [
            {
                "title": "财务优化建议",
                "description": "基于财务分析，提供成本控制和收入优化建议",
                "priority": 8,
                "category": "financial_optimization"
            }
        ]
    
    async def _generate_competitive_recommendations(self, analysis_result: Dict[str, Any]) -> List[Dict[str, Any]]:
        """生成竞争建议"""
        return [
            {
                "title": "竞争策略建议",
                "description": "基于竞争分析，制定差异化竞争策略",
                "priority": 8,
                "category": "competitive_strategy"
            }
        ]
    
    async def _generate_risk_recommendations(self, analysis_result: Dict[str, Any]) -> List[Dict[str, Any]]:
        """生成风险建议"""
        return [
            {
                "title": "风险缓解措施",
                "description": "基于风险评估，提供风险控制和缓解建议",
                "priority": 9,
                "category": "risk_management"
            }
        ]
    
    async def _generate_general_recommendations(self, analysis_result: Dict[str, Any]) -> List[Dict[str, Any]]:
        """生成通用建议"""
        return [
            {
                "title": "持续监控建议",
                "description": "建议建立持续的监控机制，跟踪关键指标变化",
                "priority": 6,
                "category": "monitoring"
            }
        ]
    
    async def cleanup(self):
        """清理资源"""
        try:
            if self.knowledge_base:
                await self.knowledge_base.cleanup()
            if self.sentiment_analyzer:
                await self.sentiment_analyzer.cleanup()
            await super().cleanup()
            logger.info("BusinessAgent cleanup completed")
        except Exception as e:
            logger.error(f"Error during BusinessAgent cleanup: {str(e)}")