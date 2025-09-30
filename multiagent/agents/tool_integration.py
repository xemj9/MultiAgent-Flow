"""Agent工具集成模块"""

import asyncio
from typing import Any, Dict, List, Optional, Union, Callable
from dataclasses import dataclass, field
import json
import re

from .base_agent import BaseAgent
from ..tools.executor import ToolExecutor, ToolExecutionRequest, ToolExecutionResult, get_tool_executor
from ..tools.base import BaseTool
from ..tools.decorators import get_tool_registry, get_tool_manager
from ..utils.logging_config import get_logger


@dataclass
class ToolCall:
    """工具调用信息"""
    name: str
    method: str = "execute"
    parameters: Dict[str, Any] = field(default_factory=dict)
    description: Optional[str] = None
    required: bool = False
    timeout: Optional[float] = None


@dataclass
class ToolCallResult:
    """工具调用结果"""
    tool_call: ToolCall
    success: bool
    result: Any = None
    error: Optional[str] = None
    execution_time: float = 0.0


class ToolIntegratedAgent(BaseAgent):
    """集成工具系统的Agent基类"""
    
    def __init__(self, name: str, config, **kwargs):
        """初始化工具集成Agent
        
        Args:
            name: Agent名称
            config: Agent配置
            **kwargs: 其他参数
        """
        super().__init__(name, config, **kwargs)
        
        # 工具系统组件
        self.tool_executor: ToolExecutor = get_tool_executor()
        self.tool_registry = get_tool_registry()
        self.tool_manager = get_tool_manager()
        
        # 工具配置
        self.available_tools: Dict[str, BaseTool] = {}
        self.tool_schemas: Dict[str, Dict[str, Any]] = {}
        self.tool_call_patterns: List[re.Pattern] = []
        
        # 执行状态
        self.tool_execution_history: List[ToolCallResult] = []
        self.max_tool_calls_per_request = kwargs.get('max_tool_calls_per_request', 10)
        self.enable_parallel_tool_execution = kwargs.get('enable_parallel_tool_execution', True)
        
        self.logger = get_logger(f"{self.__class__.__name__}({name})")
    
    async def _setup(self) -> None:
        """设置Agent"""
        await super()._setup()
        
        # 初始化工具执行器
        if not self.tool_executor._initialized:
            await self.tool_executor.initialize()
        
        # 加载可用工具
        await self._load_available_tools()
        
        # 构建工具调用模式
        self._build_tool_call_patterns()
        
        self.logger.info(f"工具集成Agent初始化完成，可用工具: {list(self.available_tools.keys())}")
    
    async def _load_available_tools(self) -> None:
        """加载可用工具"""
        try:
            # 从配置加载工具列表
            tool_names = getattr(self.config, 'tools', [])
            if not tool_names:
                # 如果没有配置，加载所有注册的工具
                tool_names = list(self.tool_registry.list_tools().keys())
            
            for tool_name in tool_names:
                try:
                    # 获取工具实例
                    tool = self.tool_registry.get_tool(tool_name)
                    if not tool:
                        # 尝试创建工具实例
                        tool_class = self.tool_registry.get_tool_class(tool_name)
                        if tool_class:
                            from ..config import load_tool_config
                            config = await load_tool_config(tool_name)
                            tool = tool_class(config=config)
                            await tool.initialize()
                            self.tool_registry.register_tool(tool)
                    
                    if tool:
                        self.available_tools[tool_name] = tool
                        
                        # 获取工具模式
                        if hasattr(tool, 'get_schema'):
                            schema = tool.get_schema()
                            self.tool_schemas[tool_name] = schema
                        
                        self.logger.debug(f"加载工具: {tool_name}")
                
                except Exception as e:
                    self.logger.warning(f"加载工具 {tool_name} 失败: {e}")
            
            self.logger.info(f"成功加载 {len(self.available_tools)} 个工具")
            
        except Exception as e:
            self.logger.error(f"加载工具失败: {e}")
    
    def _build_tool_call_patterns(self) -> None:
        """构建工具调用模式"""
        # 构建工具调用的正则表达式模式
        patterns = [
            # 函数调用格式: tool_name(param1=value1, param2=value2)
            re.compile(r'(\w+)\s*\(\s*([^)]*)\s*\)'),
            
            # JSON格式: {"tool": "tool_name", "parameters": {...}}
            re.compile(r'\{\s*"tool"\s*:\s*"([^"]+)"\s*,\s*"parameters"\s*:\s*(\{[^}]*\})\s*\}'),
            
            # 标记格式: <tool:tool_name param1="value1" param2="value2"/>
            re.compile(r'<tool:(\w+)\s+([^/>]*)/?>'),
        ]
        
        self.tool_call_patterns = patterns
    
    async def execute_tool_calls(
        self,
        text: str,
        context: Optional[Dict[str, Any]] = None
    ) -> List[ToolCallResult]:
        """从文本中解析并执行工具调用
        
        Args:
            text: 包含工具调用的文本
            context: 执行上下文
            
        Returns:
            工具调用结果列表
        """
        # 解析工具调用
        tool_calls = self._parse_tool_calls(text)
        
        if not tool_calls:
            return []
        
        self.logger.info(f"解析到 {len(tool_calls)} 个工具调用")
        
        # 限制工具调用数量
        if len(tool_calls) > self.max_tool_calls_per_request:
            self.logger.warning(f"工具调用数量超限，限制为 {self.max_tool_calls_per_request} 个")
            tool_calls = tool_calls[:self.max_tool_calls_per_request]
        
        # 执行工具调用
        if self.enable_parallel_tool_execution and len(tool_calls) > 1:
            results = await self._execute_tool_calls_parallel(tool_calls, context)
        else:
            results = await self._execute_tool_calls_sequential(tool_calls, context)
        
        # 添加到历史记录
        self.tool_execution_history.extend(results)
        
        return results
    
    def _parse_tool_calls(self, text: str) -> List[ToolCall]:
        """解析文本中的工具调用"""
        tool_calls = []
        
        for pattern in self.tool_call_patterns:
            matches = pattern.findall(text)
            
            for match in matches:
                try:
                    if len(match) == 2:
                        tool_name, params_str = match
                        
                        # 解析参数
                        parameters = self._parse_parameters(params_str)
                        
                        # 验证工具是否可用
                        if tool_name in self.available_tools:
                            tool_call = ToolCall(
                                name=tool_name,
                                parameters=parameters
                            )
                            tool_calls.append(tool_call)
                        else:
                            self.logger.warning(f"未知工具: {tool_name}")
                
                except Exception as e:
                    self.logger.warning(f"解析工具调用失败: {e}")
        
        return tool_calls
    
    def _parse_parameters(self, params_str: str) -> Dict[str, Any]:
        """解析参数字符串"""
        parameters = {}
        
        try:
            # 尝试JSON解析
            if params_str.strip().startswith('{'):
                parameters = json.loads(params_str)
            else:
                # 解析键值对格式
                # 简单的键值对解析，支持: key=value, key="value", key='value'
                pairs = re.findall(r'(\w+)\s*=\s*(["\']?)([^,"\']*)(["\']?)', params_str)
                for key, quote1, value, quote2 in pairs:
                    # 尝试转换数据类型
                    if value.lower() == 'true':
                        parameters[key] = True
                    elif value.lower() == 'false':
                        parameters[key] = False
                    elif value.isdigit():
                        parameters[key] = int(value)
                    elif re.match(r'^\d+\.\d+$', value):
                        parameters[key] = float(value)
                    else:
                        parameters[key] = value
        
        except Exception as e:
            self.logger.warning(f"解析参数失败: {e}")
        
        return parameters
    
    async def _execute_tool_calls_parallel(
        self,
        tool_calls: List[ToolCall],
        context: Optional[Dict[str, Any]] = None
    ) -> List[ToolCallResult]:
        """并行执行工具调用"""
        # 创建执行请求
        requests = []
        for tool_call in tool_calls:
            request = ToolExecutionRequest(
                tool_name=tool_call.name,
                method=tool_call.method,
                parameters=tool_call.parameters,
                timeout=tool_call.timeout,
                context=context or {}
            )
            requests.append(request)
        
        # 并行执行
        execution_results = await self.tool_executor.execute_tools_parallel(requests)
        
        # 转换结果格式
        results = []
        for i, exec_result in enumerate(execution_results):
            tool_result = ToolCallResult(
                tool_call=tool_calls[i],
                success=exec_result.success,
                result=exec_result.result,
                error=exec_result.error,
                execution_time=exec_result.execution_time
            )
            results.append(tool_result)
        
        return results
    
    async def _execute_tool_calls_sequential(
        self,
        tool_calls: List[ToolCall],
        context: Optional[Dict[str, Any]] = None
    ) -> List[ToolCallResult]:
        """顺序执行工具调用"""
        results = []
        
        for tool_call in tool_calls:
            try:
                # 执行工具
                exec_result = await self.tool_executor.execute_tool(
                    tool_name=tool_call.name,
                    method=tool_call.method,
                    parameters=tool_call.parameters,
                    timeout=tool_call.timeout
                )
                
                # 转换结果格式
                tool_result = ToolCallResult(
                    tool_call=tool_call,
                    success=exec_result.success,
                    result=exec_result.result,
                    error=exec_result.error,
                    execution_time=exec_result.execution_time
                )
                
                results.append(tool_result)
                
                # 如果执行失败且设置了必需，则停止后续执行
                if not exec_result.success and tool_call.required:
                    self.logger.error(f"必需工具 {tool_call.name} 执行失败，停止后续执行")
                    break
            
            except Exception as e:
                self.logger.error(f"执行工具 {tool_call.name} 时出错: {e}")
                
                tool_result = ToolCallResult(
                    tool_call=tool_call,
                    success=False,
                    error=str(e),
                    execution_time=0.0
                )
                results.append(tool_result)
                
                if tool_call.required:
                    break
        
        return results
    
    def get_available_tools_info(self) -> Dict[str, Dict[str, Any]]:
        """获取可用工具信息"""
        tools_info = {}
        
        for tool_name, tool in self.available_tools.items():
            info = {
                "name": tool_name,
                "description": getattr(tool, 'description', ''),
                "version": getattr(tool, 'version', '1.0.0'),
                "category": getattr(tool, 'category', 'general'),
                "schema": self.tool_schemas.get(tool_name, {}),
                "health_status": "unknown"
            }
            
            # 获取健康状态
            try:
                if hasattr(tool, 'get_health_status'):
                    health = tool.get_health_status()
                    info["health_status"] = health.get('status', 'unknown')
            except Exception:
                pass
            
            tools_info[tool_name] = info
        
        return tools_info
    
    def format_tool_results_for_response(
        self,
        results: List[ToolCallResult]
    ) -> str:
        """格式化工具执行结果用于响应"""
        if not results:
            return ""
        
        formatted_parts = []
        
        for result in results:
            if result.success:
                formatted_parts.append(
                    f"✅ {result.tool_call.name}: {result.result}"
                )
            else:
                formatted_parts.append(
                    f"❌ {result.tool_call.name}: {result.error}"
                )
        
        return "\n".join(formatted_parts)
    
    async def cleanup(self) -> None:
        """清理资源"""
        await super().cleanup()
        
        # 清理工具执行历史
        self.tool_execution_history.clear()
        
        # 清理工具引用
        self.available_tools.clear()
        self.tool_schemas.clear()