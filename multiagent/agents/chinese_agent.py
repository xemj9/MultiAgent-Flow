"""Chinese-optimized Agent implementation."""

import asyncio
from typing import Any, Dict, List, Optional, Union
import re

from .base_agent import BaseAgent
from .tool_integration import ToolIntegratedAgent, ToolCallResult
from ..config.agent_config import AgentConfig
from ..config.model_config import ModelConfig, ModelProvider
from ..models.factory import ModelFactory
from ..models.base_client import BaseModelClient
from ..utils.chinese_utils import ChineseTextProcessor
from ..utils.trace import TraceRecorder


class ChineseAgent(ToolIntegratedAgent):
    """Agent optimized for Chinese language processing with tool integration."""
    
    def __init__(
        self,
        name: str,
        config: AgentConfig,
        **kwargs
    ):
        """Initialize Chinese Agent.
        
        Args:
            name: Agent name
            config: Agent configuration
            **kwargs: Additional parameters
        """
        super().__init__(name, config, **kwargs)
        self.text_processor = ChineseTextProcessor()
        self.chinese_prompt_templates = self._load_chinese_templates()
        self.model_client: Optional[BaseModelClient] = None

    async def build(self) -> None:
        """Build and initialize the Chinese agent."""
        if self._built:
            return
            
        self.logger.info(f"构建中文Agent: {self.name}")
        
        # Initialize Chinese-specific components
        await self.text_processor.initialize()
        
        # Initialize model client
        await self._initialize_model_client()
        
        # Load Chinese language models if specified
        if hasattr(self.config, 'chinese_model'):
            await self._load_chinese_model()
        
        # Initialize tool integration
        await self._setup()
            
        self._built = True
        self.logger.info(f"中文Agent {self.name} 构建完成")

    async def _initialize_model_client(self) -> None:
        """Initialize the model client based on configuration."""
        try:
            # Create model configuration from agent configuration
            model_config = ModelConfig(
                provider=ModelProvider(self.config.model_provider),
                model_name=self.config.model_name,
                temperature=self.config.temperature,
                max_tokens=self.config.max_tokens,
                timeout=self.config.timeout,
                max_retries=self.config.max_retries,
                retry_delay=self.config.retry_delay,
                enable_cache=self.config.enable_cache,
                cache_ttl=self.config.cache_ttl
            )
            
            # Create model client using factory
            self.model_client = ModelFactory.create_client(model_config)
            self.logger.info(f"成功初始化模型客户端: {self.config.model_provider}")
            
        except Exception as e:
            self.logger.error(f"初始化模型客户端失败: {e}")
            raise

    async def run(
        self,
        input_data: Union[str, Dict[str, Any]],
        trace_id: Optional[str] = None,
        **kwargs
    ) -> TraceRecorder:
        """Execute the Chinese agent with tool integration.
        
        Args:
            input_data: Chinese input text or structured data
            trace_id: Optional trace ID
            **kwargs: Additional parameters
            
        Returns:
            TraceRecorder: Execution results
        """
        trace = TraceRecorder(agent_name=self.name, trace_id=trace_id)
        
        try:
            # Validate and preprocess Chinese input
            if isinstance(input_data, str):
                processed_input = await self._preprocess_chinese_text(input_data)
            else:
                processed_input = input_data
            
            trace.log_input(processed_input)
            
            # Check for tool calls in input
            tool_results = []
            if isinstance(processed_input, str):
                tool_results = await self.execute_tool_calls(
                    processed_input, 
                    context=kwargs.get('context', {})
                )
            
            # Execute Chinese-specific processing with tool results
            result = await self._process_chinese_request(
                processed_input, 
                tool_results=tool_results,
                **kwargs
            )
            
            # Post-process Chinese output
            final_result = await self._postprocess_chinese_output(result)
            
            trace.log_output(final_result)
            trace.set_success(True)
            
            return trace
            
        except Exception as e:
            self.logger.error(f"中文Agent执行错误: {str(e)}")
            trace.log_error(str(e))
            trace.set_success(False)
            return trace

    async def cleanup(self) -> None:
        """Clean up Chinese agent resources."""
        self.logger.info(f"清理中文Agent资源: {self.name}")
        
        # Clean up tool integration
        await super().cleanup()
        
        # Clean up model client
        if self.model_client:
            try:
                await self.model_client.close()
                self.logger.debug("模型客户端已关闭")
            except Exception as e:
                self.logger.warning(f"关闭模型客户端时出错: {e}")
        
        # Clean up text processor
        if hasattr(self.text_processor, 'cleanup'):
            await self.text_processor.cleanup()

    async def _preprocess_chinese_text(self, text: str) -> str:
        """Preprocess Chinese text input.
        
        Args:
            text: Raw Chinese text
            
        Returns:
            Preprocessed text
        """
        # Remove extra whitespace
        text = re.sub(r'\s+', ' ', text.strip())
        
        # Normalize Chinese punctuation
        text = self.text_processor.normalize_punctuation(text)
        
        # Handle traditional/simplified conversion if needed
        if getattr(self.config, 'convert_to_simplified', False):
            text = self.text_processor.to_simplified(text)
        
        return text

    async def _process_chinese_request(
        self, 
        input_data: Union[str, Dict[str, Any]], 
        tool_results: Optional[List[ToolCallResult]] = None,
        **kwargs
    ) -> Dict[str, Any]:
        """Process Chinese request with AI model integration and tool results.
        
        Args:
            input_data: Preprocessed input data
            tool_results: Tool execution results
            **kwargs: Additional parameters
            
        Returns:
            Processing results
        """
        if not self.model_client:
            raise RuntimeError("模型客户端未初始化")
        
        try:
            # Prepare messages for the model
            if isinstance(input_data, str):
                user_message = input_data
                context = kwargs.get('context', {})
            else:
                user_message = input_data.get('message', str(input_data))
                context = input_data.get('context', {})
            
            # Add tool results to context if available
            if tool_results:
                tool_context = self._format_tool_results_for_context(tool_results)
                context['tool_results'] = tool_context
            
            # Build system prompt with Chinese optimization and tool information
            system_prompt = self._build_chinese_system_prompt(context)
            
            # Prepare messages
            messages = [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_message}
            ]
            
            # Add conversation history if available
            if context.get('history'):
                history_messages = self._format_conversation_history(context['history'])
                messages = [messages[0]] + history_messages + [messages[1]]
            
            # Call the model
            self.logger.debug(f"调用模型: {self.config.model_name}")
            response = await self.model_client.chat(
                messages=messages,
                **self._get_generation_params(**kwargs)
            )
            
            # Process the response
            result = {
                "response": response.content,
                "model": response.model,
                "provider": response.provider,
                "tokens_used": {
                    "prompt_tokens": response.prompt_tokens,
                    "completion_tokens": response.completion_tokens,
                    "total_tokens": response.total_tokens
                },
                "request_id": response.request_id,
                "finish_reason": response.finish_reason,
                "language": "zh-CN",
                "processed_at": asyncio.get_event_loop().time(),
                "tool_results": tool_results or []
            }
            
            self.logger.info(f"模型调用成功，使用 {response.total_tokens} tokens")
            return result
            
        except Exception as e:
            self.logger.error(f"模型调用失败: {e}")
            # Return fallback response
            return {
                "response": f"抱歉，处理您的请求时遇到了问题: {str(e)}",
                "error": str(e),
                "language": "zh-CN",
                "processed_at": asyncio.get_event_loop().time(),
                "tool_results": tool_results or []
            }

    def _format_tool_results_for_context(self, tool_results: List[ToolCallResult]) -> str:
        """Format tool results for model context."""
        if not tool_results:
            return ""
        
        formatted_results = []
        for result in tool_results:
            if result.success:
                formatted_results.append(
                    f"工具 {result.tool_call.name} 执行成功: {result.result}"
                )
            else:
                formatted_results.append(
                    f"工具 {result.tool_call.name} 执行失败: {result.error}"
                )
        
        return "\n".join(formatted_results)

    def _build_chinese_system_prompt(self, context: Dict[str, Any]) -> str:
        """Build Chinese-optimized system prompt with tool information.
        
        Args:
            context: Request context
            
        Returns:
            System prompt string
        """
        base_prompt = self.config.system_prompt
        
        # Add Chinese-specific instructions
        chinese_instructions = """
你是一个专门为中文用户优化的AI助手。请遵循以下原则：
1. 使用自然、流畅的中文回答
2. 理解中文的语言习惯和文化背景
3. 对于专业术语，提供中文解释
4. 保持礼貌和专业的语调
5. 如果不确定，请诚实地说明
"""
        
        # Add tool information if tools are available
        if self.available_tools:
            tool_info = self._build_tool_information()
            chinese_instructions += f"\n\n可用工具:\n{tool_info}"
        
        # Add tool results if available
        if context.get('tool_results'):
            chinese_instructions += f"\n\n工具执行结果:\n{context['tool_results']}"
        
        # Combine prompts
        if base_prompt and base_prompt.strip():
            system_prompt = f"{base_prompt}\n\n{chinese_instructions}"
        else:
            system_prompt = chinese_instructions
        
        # Add context-specific instructions
        if context.get('domain'):
            domain_instruction = f"\n当前对话领域: {context['domain']}"
            system_prompt += domain_instruction
        
        if context.get('user_preferences'):
            prefs = context['user_preferences']
            if prefs.get('formality'):
                formality_instruction = f"\n请使用{prefs['formality']}的语调"
                system_prompt += formality_instruction
        
        return system_prompt

    def _build_tool_information(self) -> str:
        """Build tool information for system prompt."""
        tool_info_parts = []
        
        for tool_name, tool in self.available_tools.items():
            description = getattr(tool, 'description', f'{tool_name}工具')
            tool_info_parts.append(f"- {tool_name}: {description}")
        
        return "\n".join(tool_info_parts)

    def _format_conversation_history(self, history: List[Dict[str, str]]) -> List[Dict[str, str]]:
        """Format conversation history for the model.
        
        Args:
            history: List of conversation turns
            
        Returns:
            Formatted messages
        """
        formatted_messages = []
        
        for turn in history[-10:]:  # Keep last 10 turns to avoid context overflow
            if 'role' in turn and 'content' in turn:
                formatted_messages.append({
                    "role": turn['role'],
                    "content": turn['content']
                })
        
        return formatted_messages

    def _get_generation_params(self, **kwargs) -> Dict[str, Any]:
        """Get generation parameters for the model call.
        
        Args:
            **kwargs: Override parameters
            
        Returns:
            Generation parameters
        """
        params = {
            "temperature": kwargs.get('temperature', self.config.temperature),
            "max_tokens": kwargs.get('max_tokens', self.config.max_tokens),
        }
        
        # Add other parameters if supported by the model
        if hasattr(self.config, 'top_p'):
            params["top_p"] = kwargs.get('top_p', getattr(self.config, 'top_p', 1.0))
        
        if hasattr(self.config, 'frequency_penalty'):
            params["frequency_penalty"] = kwargs.get('frequency_penalty', getattr(self.config, 'frequency_penalty', 0.0))
        
        if hasattr(self.config, 'presence_penalty'):
            params["presence_penalty"] = kwargs.get('presence_penalty', getattr(self.config, 'presence_penalty', 0.0))
        
        return params

    async def _postprocess_chinese_output(self, result: Dict[str, Any]) -> Dict[str, Any]:
        """Post-process Chinese output.
        
        Args:
            result: Raw processing result
            
        Returns:
            Post-processed result
        """
        # Add Chinese-specific formatting
        if 'response' in result and isinstance(result['response'], str):
            # Ensure proper Chinese punctuation
            result['response'] = self.text_processor.format_chinese_text(result['response'])
        
        # Add metadata
        result['agent_type'] = 'chinese_optimized_with_tools'
        result['language_support'] = ['zh-CN', 'zh-TW']
        result['available_tools'] = list(self.available_tools.keys())
        
        return result

    def _load_chinese_templates(self) -> Dict[str, str]:
        """Load Chinese prompt templates.
        
        Returns:
            Dictionary of Chinese prompt templates
        """
        return {
            "greeting": "您好！我是{agent_name}，很高兴为您服务。",
            "error": "抱歉，处理您的请求时出现了错误：{error}",
            "success": "已成功处理您的请求。",
            "clarification": "请您进一步说明您的需求，以便我更好地为您服务。",
            "tool_usage": "我将使用 {tool_name} 工具来帮助您处理这个请求。"
        }

    async def _load_chinese_model(self) -> None:
        """Load Chinese language model if specified."""
        model_name = getattr(self.config, 'chinese_model', None)
        if model_name:
            self.logger.info(f"加载中文模型: {model_name}")
            # Model loading logic would go here
            pass

    def get_capabilities(self) -> List[str]:
        """Get Chinese agent capabilities.
        
        Returns:
            List of capabilities
        """
        base_capabilities = super().get_capabilities()
        chinese_capabilities = [
            "chinese_text_processing",
            "simplified_traditional_conversion", 
            "chinese_punctuation_normalization",
            "chinese_prompt_optimization",
            "ai_model_integration",
            "conversation_memory",
            "context_awareness",
            "tool_integration",
            "parallel_tool_execution",
            "tool_result_processing"
        ]
        return base_capabilities + chinese_capabilities

    async def _cleanup_agent_resources(self) -> None:
        """Clean up Chinese agent specific resources."""
        await self.cleanup()
    
    async def process(
        self, 
        message: str, 
        context: Optional[Dict[str, Any]] = None, 
        config: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """Process a message and return response (Web API compatible).
        
        Args:
            message: User message
            context: Optional context information
            config: Optional configuration overrides
            
        Returns:
            Response dictionary with 'response' and 'metadata' keys
        """
        try:
            # Prepare input data
            input_data = {
                "message": message,
                "context": context or {},
                "config": config or {}
            }
            
            # Execute the agent
            trace_result = await self.run(input_data)
            
            if trace_result.success and trace_result.output_data:
                output = trace_result.output_data
                return {
                    "response": output.get("response", "处理完成"),
                    "metadata": {
                        "model": output.get("model"),
                        "provider": output.get("provider"),
                        "tokens_used": output.get("tokens_used", {}),
                        "language": output.get("language", "zh-CN"),
                        "agent_type": output.get("agent_type", "chinese_optimized_with_tools"),
                        "processed_at": output.get("processed_at"),
                        "request_id": output.get("request_id"),
                        "tool_results": output.get("tool_results", []),
                        "available_tools": output.get("available_tools", [])
                    }
                }
            else:
                error_msg = "; ".join(trace_result.errors) if trace_result.errors else "未知错误"
                return {
                    "response": f"处理请求时出现错误: {error_msg}",
                    "metadata": {
                        "error": True,
                        "language": "zh-CN",
                        "agent_type": "chinese_optimized_with_tools"
                    }
                }
                
        except Exception as e:
            self.logger.error(f"处理消息失败: {e}")
            return {
                "response": f"抱歉，处理您的请求时遇到了问题: {str(e)}",
                "metadata": {
                    "error": True,
                    "language": "zh-CN",
                    "agent_type": "chinese_optimized_with_tools"
                }
            }