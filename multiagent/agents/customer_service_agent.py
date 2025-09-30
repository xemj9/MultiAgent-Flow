"""Customer Service Agent implementation."""

from typing import Any, Dict, List, Optional, Union
import asyncio
from datetime import datetime

from .chinese_agent import ChineseAgent
from ..config.agent_config import AgentConfig
from ..utils.trace import TraceRecorder
from ..tools.knowledge_base import KnowledgeBase
from ..tools.sentiment_analyzer import SentimentAnalyzer

class CustomerServiceAgent(ChineseAgent):
    """Intelligent customer service agent with Chinese optimization."""
    
    def __init__(
        self,
        name: str,
        config: AgentConfig,
        **kwargs
    ):
        """Initialize Customer Service Agent.
        
        Args:
            name: Agent name
            config: Agent configuration
            **kwargs: Additional parameters
        """
        super().__init__(name, config, **kwargs)
        self.knowledge_base = None
        self.sentiment_analyzer = None
        self.conversation_history = []
        
    async def build(self) -> None:
        """Build customer service agent."""
        if self._built:
            return
            
        await super().build()
        
        self.logger.info(f"构建客服Agent: {self.name}")
        
        # Initialize knowledge base
        kb_config = getattr(self.config, 'knowledge_base', {})
        self.knowledge_base = KnowledgeBase(config=kb_config)
        await self.knowledge_base.initialize()
        
        # Initialize sentiment analyzer
        sentiment_config = getattr(self.config, 'sentiment_analysis', {})
        self.sentiment_analyzer = SentimentAnalyzer(config=sentiment_config)
        await self.sentiment_analyzer.initialize()
        
        self._built = True
        self.logger.info(f"客服Agent {self.name} 构建完成")
    
    async def run(
        self,
        input_data: Union[str, Dict[str, Any]],
        trace_id: Optional[str] = None,
        **kwargs
    ) -> TraceRecorder:
        """Handle customer service request.
        
        Args:
            input_data: Customer query or structured request
            trace_id: Optional trace ID
            **kwargs: Additional parameters
            
        Returns:
            TraceRecorder: Service response and trace
        """
        trace = TraceRecorder(agent_name=self.name, trace_id=trace_id)
        
        try:
            # Extract customer query
            if isinstance(input_data, str):
                customer_query = input_data
                customer_info = kwargs.get('customer_info', {})
            else:
                customer_query = input_data.get('query', '')
                customer_info = input_data.get('customer_info', {})
            
            trace.log_input({
                "query": customer_query,
                "customer_info": customer_info
            })
            
            # Preprocess query
            processed_query = await self._preprocess_chinese_text(customer_query)
            
            # Analyze customer sentiment
            sentiment = await self.sentiment_analyzer.analyze(processed_query)
            trace.log_step("sentiment_analysis", sentiment)
            
            # Search knowledge base
            knowledge_results = await self.knowledge_base.search(processed_query)
            trace.log_step("knowledge_search", knowledge_results)
            
            # Generate response based on sentiment and knowledge
            response = await self._generate_service_response(
                query=processed_query,
                sentiment=sentiment,
                knowledge=knowledge_results,
                customer_info=customer_info
            )
            
            # Update conversation history
            self._update_conversation_history(customer_query, response)
            
            final_result = {
                "response": response,
                "sentiment": sentiment,
                "confidence": knowledge_results.get('confidence', 0.0),
                "suggested_actions": self._get_suggested_actions(sentiment, knowledge_results),
                "timestamp": datetime.now().isoformat()
            }
            
            trace.log_output(final_result)
            trace.set_success(True)
            
            return trace
            
        except Exception as e:
            self.logger.error(f"客服Agent执行错误: {str(e)}")
            trace.log_error(str(e))
            trace.set_success(False)
            return trace
    
    async def _generate_service_response(
        self,
        query: str,
        sentiment: Dict[str, Any],
        knowledge: Dict[str, Any],
        customer_info: Dict[str, Any]
    ) -> str:
        """Generate customer service response.
        
        Args:
            query: Customer query
            sentiment: Sentiment analysis result
            knowledge: Knowledge base search result
            customer_info: Customer information
            
        Returns:
            Generated response
        """
        # Handle different sentiment scenarios
        sentiment_score = sentiment.get('score', 0.0)
        sentiment_label = sentiment.get('label', 'neutral')
        
        # Get customer name for personalization
        customer_name = customer_info.get('name', '客户')
        
        if sentiment_label == 'negative' or sentiment_score < -0.3:
            # Handle negative sentiment with empathy
            response_prefix = f"非常抱歉给您带来了不便，{customer_name}。我理解您的困扰，"
        elif sentiment_label == 'positive' or sentiment_score > 0.3:
            # Handle positive sentiment
            response_prefix = f"感谢您的反馈，{customer_name}！"
        else:
            # Neutral sentiment
            response_prefix = f"您好{customer_name}，"
        
        # Generate main response based on knowledge
        if knowledge.get('found', False):
            main_response = knowledge.get('answer', '')
            confidence = knowledge.get('confidence', 0.0)
            
            if confidence > 0.8:
                response_body = f"根据我们的资料，{main_response}"
            elif confidence > 0.5:
                response_body = f"根据相关信息，{main_response}。如果这不能完全解决您的问题，请告诉我更多详情。"
            else:
                response_body = f"关于您的问题，{main_response}。不过我建议您联系我们的专业客服人员获取更准确的帮助。"
        else:
            # No knowledge found
            response_body = "关于您提到的问题，我需要为您转接到专业的客服人员。请稍等片刻，或者您可以详细描述一下具体情况，我会尽力帮助您。"
        
        # Add closing
        response_suffix = "还有其他我可以帮助您的吗？"
        
        return f"{response_prefix}{response_body} {response_suffix}"

    async def handle_escalation(self, query: str, reason: str, customer_info: Dict[str, Any]) -> Dict[str, Any]:
        """Handle escalation to human agent.
        
        Args:
            query: Customer query
            reason: Escalation reason
            customer_info: Customer information
            
        Returns:
            Escalation result
        """
        escalation_data = {
            "timestamp": datetime.now().isoformat(),
            "customer_query": query,
            "escalation_reason": reason,
            "customer_info": customer_info,
            "conversation_history": self.conversation_history[-5:],  # Last 5 interactions
            "priority": self._determine_priority(reason, customer_info),
            "suggested_department": self._suggest_department(query, reason)
        }
        
        self.logger.info(f"升级客服请求: {reason}")
        
        # Here you would integrate with actual ticketing system
        # For now, we'll just log and return the escalation data
        
        return {
            "escalated": True,
            "ticket_id": f"CS-{datetime.now().strftime('%Y%m%d%H%M%S')}",
            "message": "您的问题已转接给专业客服人员，我们会在30分钟内与您联系。",
            "escalation_data": escalation_data
        }
    
    def _determine_priority(self, reason: str, customer_info: Dict[str, Any]) -> str:
        """Determine escalation priority.
        
        Args:
            reason: Escalation reason
            customer_info: Customer information
            
        Returns:
            Priority level
        """
        high_priority_reasons = ["投诉", "退款", "法律", "赔偿", "紧急"]
        vip_customer = customer_info.get('vip_level', 0) > 2
        
        if any(keyword in reason for keyword in high_priority_reasons) or vip_customer:
            return "high"
        elif "技术支持" in reason or "产品问题" in reason:
            return "medium"
        else:
            return "low"
    
    def _suggest_department(self, query: str, reason: str) -> str:
        """Suggest appropriate department for escalation.
        
        Args:
            query: Customer query
            reason: Escalation reason
            
        Returns:
            Suggested department
        """
        if "技术" in query or "故障" in query:
            return "技术支持部"
        elif "退款" in query or "退货" in query:
            return "售后服务部"
        elif "投诉" in query or "不满" in query:
            return "客户关系部"
        elif "产品" in query or "功能" in query:
            return "产品咨询部"
        else:
            return "综合客服部"
    
    async def analyze_customer_intent(self, query: str) -> Dict[str, Any]:
        """Analyze customer intent from query.
        
        Args:
            query: Customer query
            
        Returns:
            Intent analysis result
        """
        # Intent categories
        intent_patterns = {
            "产品咨询": ["产品", "功能", "特性", "介绍", "了解"],
            "技术支持": ["问题", "故障", "错误", "不能", "无法", "帮助"],
            "订单查询": ["订单", "购买", "支付", "配送", "物流"],
            "售后服务": ["退货", "退款", "换货", "保修", "维修"],
            "投诉建议": ["投诉", "不满", "建议", "意见", "改进"],
            "账户问题": ["账户", "登录", "密码", "注册", "绑定"]
        }
        
        # Calculate intent scores
        intent_scores = {}
        for intent, keywords in intent_patterns.items():
            score = sum(1 for keyword in keywords if keyword in query)
            if score > 0:
                intent_scores[intent] = score / len(keywords)
        
        # Determine primary intent
        if intent_scores:
            primary_intent = max(intent_scores, key=intent_scores.get)
            confidence = intent_scores[primary_intent]
        else:
            primary_intent = "其他咨询"
            confidence = 0.0
        
        return {
            "primary_intent": primary_intent,
            "confidence": confidence,
            "all_intents": intent_scores
        }
    
    async def generate_satisfaction_survey(self, conversation_summary: str) -> Dict[str, Any]:
        """Generate satisfaction survey based on conversation.
        
        Args:
            conversation_summary: Summary of the conversation
            
        Returns:
            Satisfaction survey
        """
        survey = {
            "survey_id": f"SAT-{datetime.now().strftime('%Y%m%d%H%M%S')}",
            "timestamp": datetime.now().isoformat(),
            "conversation_summary": conversation_summary,
            "questions": [
                {
                    "id": "q1",
                    "type": "rating",
                    "question": "本次服务是否解决了您的问题？",
                    "scale": "1-5",
                    "labels": ["完全没有", "部分解决", "基本解决", "很好解决", "完美解决"]
                },
                {
                    "id": "q2",
                    "type": "rating",
                    "question": "您对客服人员的专业程度满意吗？",
                    "scale": "1-5",
                    "labels": ["很不满意", "不满意", "一般", "满意", "非常满意"]
                },
                {
                    "id": "q3",
                    "type": "text",
                    "question": "您还有什么建议或意见吗？",
                    "optional": True
                }
            ]
        }
        
        return survey
    
    def _get_suggested_actions(
        self, 
        sentiment: Dict[str, Any], 
        knowledge: Dict[str, Any]
    ) -> List[str]:
        """Get suggested follow-up actions.
        
        Args:
            sentiment: Sentiment analysis result
            knowledge: Knowledge search result
            
        Returns:
            List of suggested actions
        """
        actions = []
        
        sentiment_label = sentiment.get('label', 'neutral')
        confidence = knowledge.get('confidence', 0.0)
        
        if sentiment_label == 'negative':
            actions.extend([
                "escalate_to_human",
                "follow_up_call",
                "satisfaction_survey"
            ])
        
        if confidence < 0.5:
            actions.append("transfer_to_specialist")
        
        if sentiment_label == 'positive':
            actions.append("upsell_opportunity")
        
        actions.append("log_interaction")
        
        return actions
    
    def _update_conversation_history(self, query: str, response: str) -> None:
        """Update conversation history.
        
        Args:
            query: Customer query
            response: Agent response
        """
        self.conversation_history.append({
            "timestamp": datetime.now().isoformat(),
            "customer": query,
            "agent": response
        })
        
        # Keep only last 10 interactions
        if len(self.conversation_history) > 10:
            self.conversation_history = self.conversation_history[-10:]
    
    async def cleanup(self) -> None:
        """Clean up customer service agent resources."""
        await super().cleanup()
        
        if self.knowledge_base:
            await self.knowledge_base.cleanup()
        
        if self.sentiment_analyzer:
            await self.sentiment_analyzer.cleanup()
    
    def get_capabilities(self) -> List[str]:
        """Get customer service agent capabilities.
        
        Returns:
            List of capabilities
        """
        base_capabilities = super().get_capabilities()
        cs_capabilities = [
            "sentiment_analysis",
            "knowledge_base_search",
            "conversation_history",
            "escalation_handling",
            "customer_personalization"
        ]
        return base_capabilities + cs_capabilities