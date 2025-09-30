#!/usr/bin/env python3
"""
性能测试演示
测试 MultiAgent-Flow 框架的性能表现，包括响应时间、并发处理能力、内存使用等
"""

import asyncio
import time
import statistics
import psutil
import gc
import sys
from pathlib import Path
from typing import Dict, List, Any, Optional
from concurrent.futures import ThreadPoolExecutor, as_completed
import threading
from datetime import datetime

# 添加项目根目录到 Python 路径
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

from multiagent.agents.chinese_agent import ChineseAgent
from multiagent.agents.business_agent import BusinessAgent
from multiagent.agents.customer_service_agent import CustomerServiceAgent
from multiagent.agents.education_agent import EducationAgent
from multiagent.tools.http_client import HTTPClient
from multiagent.tools.knowledge_base import KnowledgeBase
from multiagent.tools.sentiment_analyzer import SentimentAnalyzer
from multiagent.tools.text_processor import TextProcessor
from multiagent.config.settings import Settings
from multiagent.utils.logger import get_logger
from multiagent.utils.performance import PerformanceMonitor

logger = get_logger(__name__)


class PerformanceTestSuite:
    """性能测试套件"""
    
    def __init__(self):
        """初始化测试套件"""
        self.settings = Settings()
        self.agents = {}
        self.tools = {}
        self.performance_monitor = PerformanceMonitor()
        self.test_results = {}
        self.process = psutil.Process()
        
    async def initialize(self):
        """初始化测试环境"""
        try:
            logger.info("初始化性能测试环境...")
            
            # 初始化各种智能体
            await self._initialize_agents()
            
            # 初始化工具
            await self._initialize_tools()
            
            logger.info("性能测试环境初始化完成")
            
        except Exception as e:
            logger.error(f"测试环境初始化失败: {e}")
            raise
    
    async def _initialize_agents(self):
        """初始化智能体"""
        # 中文智能体
        self.agents['chinese'] = ChineseAgent(
            name="性能测试中文智能体",
            description="用于性能测试的中文智能体",
            config=self.settings.get_agent_config("chinese_agent")
        )
        
        # 商业智能体
        self.agents['business'] = BusinessAgent(
            name="性能测试商业智能体",
            description="用于性能测试的商业智能体",
            config=self.settings.get_agent_config("business_agent")
        )
        
        # 客服智能体
        self.agents['customer_service'] = CustomerServiceAgent(
            name="性能测试客服智能体",
            description="用于性能测试的客服智能体",
            config=self.settings.get_agent_config("customer_service")
        )
        
        # 教育智能体
        self.agents['education'] = EducationAgent(
            name="性能测试教育智能体",
            description="用于性能测试的教育智能体",
            config=self.settings.get_agent_config("education_agent")
        )
    
    async def _initialize_tools(self):
        """初始化工具"""
        # HTTP 客户端
        self.tools['http_client'] = HttpClient(
            config=self.settings.get_tool_config("http_client")
        )
        
        # 知识库
        self.tools['knowledge_base'] = KnowledgeBase(
            config=self.settings.get_tool_config("knowledge_base")
        )
        
        # 情感分析器
        self.tools['sentiment_analyzer'] = SentimentAnalyzer(
            config=self.settings.get_tool_config("sentiment_analyzer")
        )
        
        # 文本处理器
        self.tools['text_processor'] = TextProcessor(
            config=self.settings.get_tool_config("text_processor")
        )
        
        # 为智能体注册工具
        for agent in self.agents.values():
            for tool_name, tool in self.tools.items():
                agent.register_tool(tool_name, tool)
    
    def get_system_metrics(self) -> Dict[str, Any]:
        """获取系统指标"""
        return {
            "cpu_percent": psutil.cpu_percent(interval=1),
            "memory_percent": psutil.virtual_memory().percent,
            "memory_used_mb": psutil.virtual_memory().used / 1024 / 1024,
            "memory_available_mb": psutil.virtual_memory().available / 1024 / 1024,
            "process_memory_mb": self.process.memory_info().rss / 1024 / 1024,
            "process_cpu_percent": self.process.cpu_percent(),
            "thread_count": threading.active_count(),
            "timestamp": datetime.now().isoformat()
        }
    
    async def test_response_time(self, agent_type: str = "chinese", iterations: int = 10) -> Dict[str, Any]:
        """测试响应时间"""
        logger.info(f"开始响应时间测试 - 智能体: {agent_type}, 迭代次数: {iterations}")
        
        agent = self.agents[agent_type]
        test_messages = [
            "你好，请介绍一下自己",
            "今天天气怎么样？",
            "请帮我分析一下市场趋势",
            "如何提高工作效率？",
            "推荐一些学习资源"
        ]
        
        response_times = []
        start_metrics = self.get_system_metrics()
        
        for i in range(iterations):
            message = test_messages[i % len(test_messages)]
            
            start_time = time.time()
            try:
                with self.performance_monitor.measure(f"response_time_test_{i}"):
                    response = await agent.process_message(message)
                end_time = time.time()
                
                response_time = end_time - start_time
                response_times.append(response_time)
                
                logger.debug(f"迭代 {i+1}: {response_time:.3f}s")
                
            except Exception as e:
                logger.error(f"响应时间测试迭代 {i+1} 失败: {e}")
                continue
        
        end_metrics = self.get_system_metrics()
        
        if response_times:
            result = {
                "test_type": "response_time",
                "agent_type": agent_type,
                "iterations": len(response_times),
                "avg_response_time": statistics.mean(response_times),
                "min_response_time": min(response_times),
                "max_response_time": max(response_times),
                "median_response_time": statistics.median(response_times),
                "std_deviation": statistics.stdev(response_times) if len(response_times) > 1 else 0,
                "response_times": response_times,
                "start_metrics": start_metrics,
                "end_metrics": end_metrics,
                "timestamp": datetime.now().isoformat()
            }
        else:
            result = {
                "test_type": "response_time",
                "agent_type": agent_type,
                "error": "所有测试迭代都失败了",
                "timestamp": datetime.now().isoformat()
            }
        
        self.test_results[f"response_time_{agent_type}"] = result
        return result
    
    async def test_concurrent_processing(self, agent_type: str = "chinese", concurrent_requests: int = 5, requests_per_thread: int = 3) -> Dict[str, Any]:
        """测试并发处理能力"""
        logger.info(f"开始并发处理测试 - 智能体: {agent_type}, 并发数: {concurrent_requests}, 每线程请求数: {requests_per_thread}")
        
        agent = self.agents[agent_type]
        test_message = "请简单介绍一下人工智能的发展历程"
        
        start_metrics = self.get_system_metrics()
        start_time = time.time()
        
        async def process_requests(thread_id: int) -> List[float]:
            """处理单个线程的请求"""
            thread_times = []
            for i in range(requests_per_thread):
                request_start = time.time()
                try:
                    response = await agent.process_message(f"{test_message} (线程{thread_id}-请求{i+1})")
                    request_end = time.time()
                    thread_times.append(request_end - request_start)
                except Exception as e:
                    logger.error(f"并发测试线程{thread_id}请求{i+1}失败: {e}")
            return thread_times
        
        # 创建并发任务
        tasks = []
        for i in range(concurrent_requests):
            task = asyncio.create_task(process_requests(i))
            tasks.append(task)
        
        # 等待所有任务完成
        all_response_times = []
        completed_tasks = 0
        failed_tasks = 0
        
        try:
            results = await asyncio.gather(*tasks, return_exceptions=True)
            for result in results:
                if isinstance(result, Exception):
                    failed_tasks += 1
                    logger.error(f"并发任务失败: {result}")
                else:
                    completed_tasks += 1
                    all_response_times.extend(result)
        except Exception as e:
            logger.error(f"并发测试执行失败: {e}")
        
        end_time = time.time()
        end_metrics = self.get_system_metrics()
        
        total_time = end_time - start_time
        total_requests = concurrent_requests * requests_per_thread
        successful_requests = len(all_response_times)
        
        result = {
            "test_type": "concurrent_processing",
            "agent_type": agent_type,
            "concurrent_requests": concurrent_requests,
            "requests_per_thread": requests_per_thread,
            "total_requests": total_requests,
            "successful_requests": successful_requests,
            "failed_requests": total_requests - successful_requests,
            "success_rate": successful_requests / total_requests if total_requests > 0 else 0,
            "total_time": total_time,
            "requests_per_second": successful_requests / total_time if total_time > 0 else 0,
            "avg_response_time": statistics.mean(all_response_times) if all_response_times else 0,
            "min_response_time": min(all_response_times) if all_response_times else 0,
            "max_response_time": max(all_response_times) if all_response_times else 0,
            "completed_tasks": completed_tasks,
            "failed_tasks": failed_tasks,
            "start_metrics": start_metrics,
            "end_metrics": end_metrics,
            "timestamp": datetime.now().isoformat()
        }
        
        self.test_results[f"concurrent_{agent_type}"] = result
        return result
    
    async def test_memory_usage(self, agent_type: str = "chinese", iterations: int = 20) -> Dict[str, Any]:
        """测试内存使用情况"""
        logger.info(f"开始内存使用测试 - 智能体: {agent_type}, 迭代次数: {iterations}")
        
        agent = self.agents[agent_type]
        test_message = "请详细分析一下当前的经济形势和未来发展趋势，包括各个行业的机会和挑战。"
        
        memory_snapshots = []
        initial_memory = self.process.memory_info().rss / 1024 / 1024
        
        # 强制垃圾回收
        gc.collect()
        baseline_memory = self.process.memory_info().rss / 1024 / 1024
        
        for i in range(iterations):
            try:
                # 记录处理前内存
                pre_memory = self.process.memory_info().rss / 1024 / 1024
                
                # 处理消息
                response = await agent.process_message(f"{test_message} (迭代{i+1})")
                
                # 记录处理后内存
                post_memory = self.process.memory_info().rss / 1024 / 1024
                
                memory_snapshots.append({
                    "iteration": i + 1,
                    "pre_memory_mb": pre_memory,
                    "post_memory_mb": post_memory,
                    "memory_diff_mb": post_memory - pre_memory,
                    "total_memory_mb": post_memory,
                    "memory_growth_mb": post_memory - baseline_memory
                })
                
                # 每5次迭代强制垃圾回收一次
                if (i + 1) % 5 == 0:
                    gc.collect()
                
            except Exception as e:
                logger.error(f"内存测试迭代 {i+1} 失败: {e}")
                continue
        
        # 最终垃圾回收
        gc.collect()
        final_memory = self.process.memory_info().rss / 1024 / 1024
        
        if memory_snapshots:
            memory_diffs = [s["memory_diff_mb"] for s in memory_snapshots]
            total_memories = [s["total_memory_mb"] for s in memory_snapshots]
            
            result = {
                "test_type": "memory_usage",
                "agent_type": agent_type,
                "iterations": len(memory_snapshots),
                "initial_memory_mb": initial_memory,
                "baseline_memory_mb": baseline_memory,
                "final_memory_mb": final_memory,
                "total_memory_growth_mb": final_memory - baseline_memory,
                "avg_memory_per_request_mb": statistics.mean(memory_diffs),
                "max_memory_per_request_mb": max(memory_diffs),
                "min_memory_per_request_mb": min(memory_diffs),
                "peak_memory_mb": max(total_memories),
                "memory_snapshots": memory_snapshots,
                "timestamp": datetime.now().isoformat()
            }
        else:
            result = {
                "test_type": "memory_usage",
                "agent_type": agent_type,
                "error": "所有内存测试迭代都失败了",
                "timestamp": datetime.now().isoformat()
            }
        
        self.test_results[f"memory_{agent_type}"] = result
        return result
    
    async def test_tool_performance(self, tool_name: str = "sentiment_analyzer", iterations: int = 15) -> Dict[str, Any]:
        """测试工具性能"""
        logger.info(f"开始工具性能测试 - 工具: {tool_name}, 迭代次数: {iterations}")
        
        tool = self.tools[tool_name]
        
        # 根据工具类型准备测试数据
        test_data = self._get_tool_test_data(tool_name)
        
        response_times = []
        start_metrics = self.get_system_metrics()
        
        for i in range(iterations):
            data = test_data[i % len(test_data)]
            
            start_time = time.time()
            try:
                if tool_name == "sentiment_analyzer":
                    result = await tool.analyze(data)
                elif tool_name == "text_processor":
                    result = await tool.clean_text(data)
                elif tool_name == "knowledge_base":
                    result = await tool.search(data, top_k=3)
                elif tool_name == "http_client":
                    result = await tool.get("https://httpbin.org/get", params={"test": data})
                
                end_time = time.time()
                response_times.append(end_time - start_time)
                
            except Exception as e:
                logger.error(f"工具性能测试迭代 {i+1} 失败: {e}")
                continue
        
        end_metrics = self.get_system_metrics()
        
        if response_times:
            result = {
                "test_type": "tool_performance",
                "tool_name": tool_name,
                "iterations": len(response_times),
                "avg_response_time": statistics.mean(response_times),
                "min_response_time": min(response_times),
                "max_response_time": max(response_times),
                "median_response_time": statistics.median(response_times),
                "std_deviation": statistics.stdev(response_times) if len(response_times) > 1 else 0,
                "throughput_per_second": len(response_times) / sum(response_times) if sum(response_times) > 0 else 0,
                "start_metrics": start_metrics,
                "end_metrics": end_metrics,
                "timestamp": datetime.now().isoformat()
            }
        else:
            result = {
                "test_type": "tool_performance",
                "tool_name": tool_name,
                "error": "所有工具测试迭代都失败了",
                "timestamp": datetime.now().isoformat()
            }
        
        self.test_results[f"tool_{tool_name}"] = result
        return result
    
    def _get_tool_test_data(self, tool_name: str) -> List[str]:
        """获取工具测试数据"""
        if tool_name == "sentiment_analyzer":
            return [
                "这个产品真的很棒，我非常满意！",
                "服务态度太差了，完全不推荐。",
                "还可以吧，没有特别的感觉。",
                "质量不错，价格也合理。",
                "客服响应很快，解决了我的问题。"
            ]
        elif tool_name == "text_processor":
            return [
                "这是一段需要处理的中文文本，包含各种标点符号！！！",
                "English text mixed with 中文内容 for processing.",
                "   多余的空格   和换行符\n\n需要清理   ",
                "特殊字符@#$%^&*()需要处理",
                "长文本内容用于测试文本处理工具的性能表现和处理能力"
            ]
        elif tool_name == "knowledge_base":
            return [
                "人工智能",
                "机器学习算法",
                "深度学习",
                "自然语言处理",
                "计算机视觉"
            ]
        elif tool_name == "http_client":
            return [
                "test1",
                "test2", 
                "test3",
                "test4",
                "test5"
            ]
        else:
            return ["default_test_data"]
    
    async def run_comprehensive_test(self) -> Dict[str, Any]:
        """运行综合性能测试"""
        logger.info("开始综合性能测试...")
        
        comprehensive_results = {
            "test_suite": "comprehensive_performance",
            "start_time": datetime.now().isoformat(),
            "tests": {}
        }
        
        # 测试所有智能体的响应时间
        for agent_type in self.agents.keys():
            try:
                result = await self.test_response_time(agent_type, iterations=5)
                comprehensive_results["tests"][f"response_time_{agent_type}"] = result
            except Exception as e:
                logger.error(f"智能体 {agent_type} 响应时间测试失败: {e}")
        
        # 测试并发处理能力
        for agent_type in ["chinese", "business"]:  # 选择部分智能体进行并发测试
            try:
                result = await self.test_concurrent_processing(agent_type, concurrent_requests=3, requests_per_thread=2)
                comprehensive_results["tests"][f"concurrent_{agent_type}"] = result
            except Exception as e:
                logger.error(f"智能体 {agent_type} 并发测试失败: {e}")
        
        # 测试内存使用
        try:
            result = await self.test_memory_usage("chinese", iterations=10)
            comprehensive_results["tests"]["memory_usage"] = result
        except Exception as e:
            logger.error(f"内存使用测试失败: {e}")
        
        # 测试工具性能
        for tool_name in ["sentiment_analyzer", "text_processor"]:
            try:
                result = await self.test_tool_performance(tool_name, iterations=8)
                comprehensive_results["tests"][f"tool_{tool_name}"] = result
            except Exception as e:
                logger.error(f"工具 {tool_name} 性能测试失败: {e}")
        
        comprehensive_results["end_time"] = datetime.now().isoformat()
        comprehensive_results["total_tests"] = len(comprehensive_results["tests"])
        comprehensive_results["system_info"] = {
            "cpu_count": psutil.cpu_count(),
            "memory_total_gb": psutil.virtual_memory().total / 1024 / 1024 / 1024,
            "python_version": sys.version
        }
        
        self.test_results["comprehensive"] = comprehensive_results
        return comprehensive_results
    
    def generate_performance_report(self) -> str:
        """生成性能测试报告"""
        if not self.test_results:
            return "没有可用的测试结果"
        
        report = []
        report.append("=" * 60)
        report.append("MultiAgent-Flow 性能测试报告")
        report.append("=" * 60)
        report.append(f"测试时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        report.append(f"测试项目数量: {len(self.test_results)}")
        report.append("")
        
        # 响应时间测试结果
        response_time_tests = {k: v for k, v in self.test_results.items() if k.startswith("response_time")}
        if response_time_tests:
            report.append("📊 响应时间测试结果:")
            report.append("-" * 40)
            for test_name, result in response_time_tests.items():
                if "error" not in result:
                    agent_type = result["agent_type"]
                    avg_time = result["avg_response_time"]
                    min_time = result["min_response_time"]
                    max_time = result["max_response_time"]
                    report.append(f"  {agent_type.upper()} 智能体:")
                    report.append(f"    平均响应时间: {avg_time:.3f}s")
                    report.append(f"    最快响应时间: {min_time:.3f}s")
                    report.append(f"    最慢响应时间: {max_time:.3f}s")
                    report.append("")
        
        # 并发测试结果
        concurrent_tests = {k: v for k, v in self.test_results.items() if k.startswith("concurrent")}
        if concurrent_tests:
            report.append("🚀 并发处理测试结果:")
            report.append("-" * 40)
            for test_name, result in concurrent_tests.items():
                if "error" not in result:
                    agent_type = result["agent_type"]
                    success_rate = result["success_rate"]
                    rps = result["requests_per_second"]
                    report.append(f"  {agent_type.upper()} 智能体:")
                    report.append(f"    成功率: {success_rate:.2%}")
                    report.append(f"    每秒请求数: {rps:.2f}")
                    report.append("")
        
        # 内存使用测试结果
        memory_tests = {k: v for k, v in self.test_results.items() if k.startswith("memory")}
        if memory_tests:
            report.append("💾 内存使用测试结果:")
            report.append("-" * 40)
            for test_name, result in memory_tests.items():
                if "error" not in result:
                    growth = result["total_memory_growth_mb"]
                    avg_per_request = result["avg_memory_per_request_mb"]
                    peak = result["peak_memory_mb"]
                    report.append(f"  总内存增长: {growth:.2f} MB")
                    report.append(f"  平均每请求内存: {avg_per_request:.2f} MB")
                    report.append(f"  峰值内存使用: {peak:.2f} MB")
                    report.append("")
        
        # 工具性能测试结果
        tool_tests = {k: v for k, v in self.test_results.items() if k.startswith("tool")}
        if tool_tests:
            report.append("🔧 工具性能测试结果:")
            report.append("-" * 40)
            for test_name, result in tool_tests.items():
                if "error" not in result:
                    tool_name = result["tool_name"]
                    avg_time = result["avg_response_time"]
                    throughput = result["throughput_per_second"]
                    report.append(f"  {tool_name.upper()} 工具:")
                    report.append(f"    平均处理时间: {avg_time:.3f}s")
                    report.append(f"    吞吐量: {throughput:.2f} 次/秒")
                    report.append("")
        
        # 性能监控指标
        if hasattr(self, 'performance_monitor'):
            metrics = self.performance_monitor.get_metrics()
            if metrics:
                report.append("📈 性能监控指标:")
                report.append("-" * 40)
                for metric_name, metric_data in metrics.items():
                    if isinstance(metric_data, dict) and "avg_duration" in metric_data:
                        report.append(f"  {metric_name}: {metric_data['avg_duration']:.3f}s (平均)")
                report.append("")
        
        report.append("=" * 60)
        report.append("测试完成")
        report.append("=" * 60)
        
        return "\n".join(report)
    
    async def interactive_performance_test(self):
        """交互式性能测试"""
        print("欢迎使用 MultiAgent-Flow 性能测试工具！")
        print("可用测试命令：")
        print("1. response - 响应时间测试")
        print("2. concurrent - 并发处理测试")
        print("3. memory - 内存使用测试")
        print("4. tool - 工具性能测试")
        print("5. comprehensive - 综合性能测试")
        print("6. report - 生成测试报告")
        print("7. results - 查看测试结果")
        print("8. help - 显示帮助")
        print("9. quit - 退出测试")
        
        while True:
            try:
                command = input("\n请输入测试命令: ").strip().lower()
                
                if command == "quit":
                    break
                elif command == "response":
                    await self._interactive_response_test()
                elif command == "concurrent":
                    await self._interactive_concurrent_test()
                elif command == "memory":
                    await self._interactive_memory_test()
                elif command == "tool":
                    await self._interactive_tool_test()
                elif command == "comprehensive":
                    await self._interactive_comprehensive_test()
                elif command == "report":
                    print(self.generate_performance_report())
                elif command == "results":
                    self._show_test_results()
                elif command == "help":
                    print("请参考上面的命令列表")
                else:
                    print("未知命令，请输入 'help' 查看可用命令")
                    
            except KeyboardInterrupt:
                break
            except Exception as e:
                logger.error(f"交互式测试错误: {e}")
                print(f"发生错误: {e}")
    
    async def _interactive_response_test(self):
        """交互式响应时间测试"""
        print("\n=== 响应时间测试 ===")
        print("可用智能体:", list(self.agents.keys()))
        
        agent_type = input("选择智能体类型 (默认: chinese): ").strip() or "chinese"
        if agent_type not in self.agents:
            print("无效的智能体类型")
            return
        
        iterations = int(input("测试迭代次数 (默认: 10): ").strip() or "10")
        
        print(f"开始测试 {agent_type} 智能体的响应时间...")
        result = await self.test_response_time(agent_type, iterations)
        
        if "error" not in result:
            print(f"测试完成！平均响应时间: {result['avg_response_time']:.3f}s")
        else:
            print(f"测试失败: {result['error']}")
    
    async def _interactive_concurrent_test(self):
        """交互式并发测试"""
        print("\n=== 并发处理测试 ===")
        print("可用智能体:", list(self.agents.keys()))
        
        agent_type = input("选择智能体类型 (默认: chinese): ").strip() or "chinese"
        if agent_type not in self.agents:
            print("无效的智能体类型")
            return
        
        concurrent = int(input("并发请求数 (默认: 5): ").strip() or "5")
        per_thread = int(input("每线程请求数 (默认: 3): ").strip() or "3")
        
        print(f"开始测试 {agent_type} 智能体的并发处理能力...")
        result = await self.test_concurrent_processing(agent_type, concurrent, per_thread)
        
        if "error" not in result:
            print(f"测试完成！成功率: {result['success_rate']:.2%}, RPS: {result['requests_per_second']:.2f}")
        else:
            print(f"测试失败: {result.get('error', '未知错误')}")
    
    async def _interactive_memory_test(self):
        """交互式内存测试"""
        print("\n=== 内存使用测试 ===")
        print("可用智能体:", list(self.agents.keys()))
        
        agent_type = input("选择智能体类型 (默认: chinese): ").strip() or "chinese"
        if agent_type not in self.agents:
            print("无效的智能体类型")
            return
        
        iterations = int(input("测试迭代次数 (默认: 20): ").strip() or "20")
        
        print(f"开始测试 {agent_type} 智能体的内存使用...")
        result = await self.test_memory_usage(agent_type, iterations)
        
        if "error" not in result:
            print(f"测试完成！内存增长: {result['total_memory_growth_mb']:.2f} MB")
        else:
            print(f"测试失败: {result['error']}")
    
    async def _interactive_tool_test(self):
        """交互式工具测试"""
        print("\n=== 工具性能测试 ===")
        print("可用工具:", list(self.tools.keys()))
        
        tool_name = input("选择工具 (默认: sentiment_analyzer): ").strip() or "sentiment_analyzer"
        if tool_name not in self.tools:
            print("无效的工具名称")
            return
        
        iterations = int(input("测试迭代次数 (默认: 15): ").strip() or "15")
        
        print(f"开始测试 {tool_name} 工具的性能...")
        result = await self.test_tool_performance(tool_name, iterations)
        
        if "error" not in result:
            print(f"测试完成！平均处理时间: {result['avg_response_time']:.3f}s")
        else:
            print(f"测试失败: {result['error']}")
    
    async def _interactive_comprehensive_test(self):
        """交互式综合测试"""
        print("\n=== 综合性能测试 ===")
        print("这将运行所有性能测试，可能需要较长时间...")
        
        confirm = input("确认开始综合测试？(y/N): ").strip().lower()
        if confirm != 'y':
            print("已取消测试")
            return
        
        print("开始综合性能测试...")
        result = await self.run_comprehensive_test()
        
        print(f"综合测试完成！共运行 {result['total_tests']} 个测试项目")
        print("使用 'report' 命令查看详细报告")
    
    def _show_test_results(self):
        """显示测试结果"""
        if not self.test_results:
            print("没有可用的测试结果")
            return
        
        print(f"\n=== 测试结果概览 ({len(self.test_results)} 项) ===")
        for test_name, result in self.test_results.items():
            if isinstance(result, dict):
                test_type = result.get("test_type", "unknown")
                timestamp = result.get("timestamp", "unknown")
                if "error" in result:
                    status = "❌ 失败"
                else:
                    status = "✅ 成功"
                print(f"{test_name}: {test_type} - {status} ({timestamp})")


async def main():
    """主函数"""
    # 加载环境变量
    from dotenv import load_dotenv
    load_dotenv()
    
    test_suite = PerformanceTestSuite()
    
    try:
        await test_suite.initialize()
        await test_suite.interactive_performance_test()
        
    except KeyboardInterrupt:
        print("\n性能测试被用户中断")
    except Exception as e:
        logger.error(f"性能测试失败: {e}")
        sys.exit(1)


if __name__ == "__main__":
    asyncio.run(main())