#!/usr/bin/env python3
"""
批量处理演示
演示如何使用 MultiAgent-Flow 进行大规模批量数据处理
"""

import asyncio
import json
import os
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Any, Optional

# 添加项目根目录到 Python 路径
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

from multiagent.agents.chinese_agent import ChineseAgent
from multiagent.tools.text_processor import TextProcessor
from multiagent.tools.sentiment_analyzer import SentimentAnalyzer
from multiagent.config.settings import Settings
from multiagent.utils.logger import get_logger
from multiagent.utils.performance import PerformanceMonitor

logger = get_logger(__name__)


class BatchProcessor:
    """批量处理器"""
    
    def __init__(self, max_workers: int = 4):
        """初始化批量处理器"""
        self.settings = Settings()
        self.max_workers = max_workers
        self.agents = []
        self.text_processor = None
        self.sentiment_analyzer = None
        self.performance_monitor = PerformanceMonitor()
        self.results = []
        
    async def initialize(self):
        """初始化处理器组件"""
        try:
            # 初始化工具
            self.text_processor = TextProcessor(
                config=self.settings.get_tool_config("text_processor")
            )
            
            self.sentiment_analyzer = SentimentAnalyzer(
                config=self.settings.get_tool_config("sentiment_analyzer")
            )
            
            # 创建多个智能体实例用于并行处理
            for i in range(self.max_workers):
                agent = ChineseAgent(
                    name=f"批处理智能体-{i+1}",
                    description=f"用于批量处理的智能体实例 {i+1}",
                    config=self.settings.get_agent_config("chinese_agent")
                )
                
                # 注册工具
                agent.register_tool("text_processor", self.text_processor)
                agent.register_tool("sentiment_analyzer", self.sentiment_analyzer)
                
                self.agents.append(agent)
            
            logger.info(f"批量处理器初始化完成，创建了 {len(self.agents)} 个智能体实例")
            
        except Exception as e:
            logger.error(f"批量处理器初始化失败: {e}")
            raise
    
    async def process_text_batch(self, texts: List[str], task_type: str = "summary") -> List[Dict[str, Any]]:
        """批量处理文本数据"""
        try:
            with self.performance_monitor.measure("batch_text_processing"):
                logger.info(f"开始批量处理 {len(texts)} 条文本，任务类型: {task_type}")
                
                # 创建任务列表
                tasks = []
                for i, text in enumerate(texts):
                    agent = self.agents[i % len(self.agents)]  # 轮询分配智能体
                    task = self._process_single_text(agent, text, task_type, i)
                    tasks.append(task)
                
                # 并发执行任务
                results = await asyncio.gather(*tasks, return_exceptions=True)
                
                # 处理结果
                processed_results = []
                for i, result in enumerate(results):
                    if isinstance(result, Exception):
                        logger.error(f"处理第 {i+1} 条文本时出错: {result}")
                        processed_results.append({
                            "index": i,
                            "text": texts[i][:100] + "..." if len(texts[i]) > 100 else texts[i],
                            "task_type": task_type,
                            "status": "error",
                            "error": str(result),
                            "timestamp": datetime.now().isoformat()
                        })
                    else:
                        processed_results.append(result)
                
                logger.info(f"批量处理完成，成功处理 {len([r for r in processed_results if r.get('status') == 'success'])} 条")
                return processed_results
                
        except Exception as e:
            logger.error(f"批量文本处理失败: {e}")
            raise
    
    async def _process_single_text(self, agent: ChineseAgent, text: str, task_type: str, index: int) -> Dict[str, Any]:
        """处理单条文本"""
        try:
            start_time = time.time()
            
            # 根据任务类型构建不同的提示
            if task_type == "summary":
                prompt = f"请为以下文本生成简洁的摘要：\n\n{text}"
            elif task_type == "sentiment":
                prompt = f"请分析以下文本的情感倾向：\n\n{text}"
            elif task_type == "keywords":
                prompt = f"请提取以下文本的关键词：\n\n{text}"
            elif task_type == "classification":
                prompt = f"请对以下文本进行分类：\n\n{text}"
            else:
                prompt = f"请分析以下文本：\n\n{text}"
            
            # 处理文本
            result = await agent.process_message(prompt)
            
            processing_time = time.time() - start_time
            
            return {
                "index": index,
                "text": text[:100] + "..." if len(text) > 100 else text,
                "task_type": task_type,
                "result": result,
                "processing_time": processing_time,
                "agent_name": agent.name,
                "status": "success",
                "timestamp": datetime.now().isoformat()
            }
            
        except Exception as e:
            logger.error(f"处理单条文本失败 (索引 {index}): {e}")
            raise
    
    async def process_sentiment_batch(self, texts: List[str]) -> List[Dict[str, Any]]:
        """批量情感分析"""
        try:
            with self.performance_monitor.measure("batch_sentiment_analysis"):
                logger.info(f"开始批量情感分析 {len(texts)} 条文本")
                
                tasks = []
                for i, text in enumerate(texts):
                    task = self._analyze_single_sentiment(text, i)
                    tasks.append(task)
                
                results = await asyncio.gather(*tasks, return_exceptions=True)
                
                processed_results = []
                for i, result in enumerate(results):
                    if isinstance(result, Exception):
                        logger.error(f"情感分析第 {i+1} 条文本时出错: {result}")
                        processed_results.append({
                            "index": i,
                            "text": texts[i][:100] + "..." if len(texts[i]) > 100 else texts[i],
                            "sentiment": "unknown",
                            "confidence": 0.0,
                            "status": "error",
                            "error": str(result)
                        })
                    else:
                        processed_results.append(result)
                
                return processed_results
                
        except Exception as e:
            logger.error(f"批量情感分析失败: {e}")
            raise
    
    async def _analyze_single_sentiment(self, text: str, index: int) -> Dict[str, Any]:
        """分析单条文本情感"""
        try:
            result = await self.sentiment_analyzer.analyze(text)
            
            return {
                "index": index,
                "text": text[:100] + "..." if len(text) > 100 else text,
                "sentiment": result.get("sentiment", "unknown"),
                "confidence": result.get("confidence", 0.0),
                "details": result.get("details", {}),
                "status": "success"
            }
            
        except Exception as e:
            logger.error(f"单条情感分析失败 (索引 {index}): {e}")
            raise
    
    def process_files_batch(self, file_paths: List[str], task_type: str = "summary") -> List[Dict[str, Any]]:
        """批量处理文件"""
        try:
            with self.performance_monitor.measure("batch_file_processing"):
                logger.info(f"开始批量处理 {len(file_paths)} 个文件")
                
                results = []
                with ThreadPoolExecutor(max_workers=self.max_workers) as executor:
                    # 提交文件处理任务
                    future_to_file = {
                        executor.submit(self._process_single_file, file_path, task_type, i): file_path
                        for i, file_path in enumerate(file_paths)
                    }
                    
                    # 收集结果
                    for future in as_completed(future_to_file):
                        file_path = future_to_file[future]
                        try:
                            result = future.result()
                            results.append(result)
                        except Exception as e:
                            logger.error(f"处理文件 {file_path} 时出错: {e}")
                            results.append({
                                "file_path": file_path,
                                "status": "error",
                                "error": str(e),
                                "timestamp": datetime.now().isoformat()
                            })
                
                # 按索引排序
                results.sort(key=lambda x: x.get("index", 0))
                
                logger.info(f"批量文件处理完成，成功处理 {len([r for r in results if r.get('status') == 'success'])} 个文件")
                return results
                
        except Exception as e:
            logger.error(f"批量文件处理失败: {e}")
            raise
    
    def _process_single_file(self, file_path: str, task_type: str, index: int) -> Dict[str, Any]:
        """处理单个文件"""
        try:
            start_time = time.time()
            
            # 读取文件内容
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()
            
            # 使用异步处理（在同步上下文中）
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            
            try:
                agent = self.agents[index % len(self.agents)]
                result = loop.run_until_complete(
                    self._process_single_text(agent, content, task_type, index)
                )
            finally:
                loop.close()
            
            processing_time = time.time() - start_time
            
            return {
                "index": index,
                "file_path": file_path,
                "file_size": len(content),
                "task_type": task_type,
                "result": result.get("result", ""),
                "processing_time": processing_time,
                "status": "success",
                "timestamp": datetime.now().isoformat()
            }
            
        except Exception as e:
            logger.error(f"处理文件 {file_path} 失败: {e}")
            raise
    
    async def generate_batch_report(self, results: List[Dict[str, Any]]) -> Dict[str, Any]:
        """生成批量处理报告"""
        try:
            total_items = len(results)
            successful_items = len([r for r in results if r.get("status") == "success"])
            failed_items = total_items - successful_items
            
            # 计算平均处理时间
            processing_times = [r.get("processing_time", 0) for r in results if r.get("processing_time")]
            avg_processing_time = sum(processing_times) / len(processing_times) if processing_times else 0
            
            # 统计任务类型
            task_types = {}
            for result in results:
                task_type = result.get("task_type", "unknown")
                task_types[task_type] = task_types.get(task_type, 0) + 1
            
            # 获取性能指标
            performance_metrics = self.performance_monitor.get_metrics()
            
            report = {
                "summary": {
                    "total_items": total_items,
                    "successful_items": successful_items,
                    "failed_items": failed_items,
                    "success_rate": (successful_items / total_items * 100) if total_items > 0 else 0,
                    "average_processing_time": avg_processing_time
                },
                "task_distribution": task_types,
                "performance_metrics": performance_metrics,
                "timestamp": datetime.now().isoformat(),
                "worker_count": len(self.agents)
            }
            
            return report
            
        except Exception as e:
            logger.error(f"生成批量处理报告失败: {e}")
            raise
    
    def save_results(self, results: List[Dict[str, Any]], output_file: str):
        """保存处理结果到文件"""
        try:
            output_path = Path(output_file)
            output_path.parent.mkdir(parents=True, exist_ok=True)
            
            with open(output_path, 'w', encoding='utf-8') as f:
                json.dump(results, f, ensure_ascii=False, indent=2)
            
            logger.info(f"处理结果已保存到: {output_path}")
            
        except Exception as e:
            logger.error(f"保存结果失败: {e}")
            raise


async def demo_text_batch_processing():
    """演示批量文本处理"""
    print("\n=== 批量文本处理演示 ===")
    
    # 示例文本数据
    sample_texts = [
        "人工智能技术正在快速发展，为各行各业带来了革命性的变化。",
        "今天天气很好，阳光明媚，适合外出游玩。",
        "这个产品的质量很差，我非常不满意，要求退款。",
        "机器学习算法在数据分析中发挥着重要作用。",
        "客服态度很好，及时解决了我的问题，非常感谢。",
        "深度学习模型需要大量的训练数据才能达到理想效果。",
        "这家餐厅的菜品味道一般，服务也不够周到。",
        "自然语言处理技术在智能对话系统中应用广泛。"
    ]
    
    processor = BatchProcessor(max_workers=3)
    await processor.initialize()
    
    # 批量摘要生成
    print("正在进行批量摘要生成...")
    summary_results = await processor.process_text_batch(sample_texts, "summary")
    
    print(f"摘要生成完成，处理了 {len(summary_results)} 条文本")
    for result in summary_results[:3]:  # 显示前3个结果
        if result.get("status") == "success":
            print(f"原文: {result['text']}")
            print(f"摘要: {result['result'][:100]}...")
            print(f"处理时间: {result['processing_time']:.2f}秒")
            print()
    
    # 批量情感分析
    print("正在进行批量情感分析...")
    sentiment_results = await processor.process_sentiment_batch(sample_texts)
    
    print(f"情感分析完成，处理了 {len(sentiment_results)} 条文本")
    for result in sentiment_results[:3]:  # 显示前3个结果
        if result.get("status") == "success":
            print(f"文本: {result['text']}")
            print(f"情感: {result['sentiment']} (置信度: {result['confidence']:.2f})")
            print()
    
    # 生成报告
    all_results = summary_results + sentiment_results
    report = await processor.generate_batch_report(all_results)
    
    print("=== 批量处理报告 ===")
    print(f"总处理项目: {report['summary']['total_items']}")
    print(f"成功项目: {report['summary']['successful_items']}")
    print(f"失败项目: {report['summary']['failed_items']}")
    print(f"成功率: {report['summary']['success_rate']:.1f}%")
    print(f"平均处理时间: {report['summary']['average_processing_time']:.2f}秒")
    print(f"任务分布: {report['task_distribution']}")


async def demo_file_batch_processing():
    """演示批量文件处理"""
    print("\n=== 批量文件处理演示 ===")
    
    # 创建示例文件
    temp_dir = Path("temp_batch_files")
    temp_dir.mkdir(exist_ok=True)
    
    sample_files = []
    sample_contents = [
        "这是第一个测试文件的内容。包含了一些中文文本用于测试批量处理功能。",
        "第二个文件包含了不同的内容。主要用于验证批量处理的并发能力。",
        "第三个文件的内容更加丰富。包含了多种类型的信息和数据。",
        "最后一个文件用于测试处理结果的准确性和一致性。"
    ]
    
    try:
        # 创建临时文件
        for i, content in enumerate(sample_contents):
            file_path = temp_dir / f"test_file_{i+1}.txt"
            with open(file_path, 'w', encoding='utf-8') as f:
                f.write(content)
            sample_files.append(str(file_path))
        
        processor = BatchProcessor(max_workers=2)
        await processor.initialize()
        
        # 批量处理文件
        print(f"正在批量处理 {len(sample_files)} 个文件...")
        file_results = processor.process_files_batch(sample_files, "summary")
        
        print("文件处理完成:")
        for result in file_results:
            if result.get("status") == "success":
                print(f"文件: {result['file_path']}")
                print(f"大小: {result['file_size']} 字符")
                print(f"处理时间: {result['processing_time']:.2f}秒")
                print(f"结果: {result['result']['result'][:100] if isinstance(result['result'], dict) else str(result['result'])[:100]}...")
                print()
        
        # 保存结果
        output_file = "batch_processing_results.json"
        processor.save_results(file_results, output_file)
        print(f"结果已保存到: {output_file}")
        
    finally:
        # 清理临时文件
        import shutil
        if temp_dir.exists():
            shutil.rmtree(temp_dir)


async def main():
    """主函数"""
    print("MultiAgent-Flow 批量处理演示")
    print("=" * 50)
    
    # 加载环境变量
    from dotenv import load_dotenv
    load_dotenv()
    
    try:
        await demo_text_batch_processing()
        await demo_file_batch_processing()
        
        print("\n所有批量处理演示完成！")
        
    except KeyboardInterrupt:
        print("\n演示被用户中断")
    except Exception as e:
        logger.error(f"演示运行失败: {e}")
        sys.exit(1)


if __name__ == "__main__":
    asyncio.run(main())