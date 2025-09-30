#!/usr/bin/env python3
"""
MultiAgent-Flow 运行脚本
支持多种运行模式：交互式、批量处理、Web服务等
"""

import asyncio
import argparse
import sys
import os
from pathlib import Path
from typing import Optional, Dict, Any

# 添加项目根目录到Python路径
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from multiagent.agents import ChineseAgent
from multiagent.config import AgentConfig, load_config
from multiagent.utils.logger import get_logger
from multiagent.models.factory import ModelFactory

logger = get_logger(__name__)

class MultiAgentRunner:
    """多智能体运行器"""
    
    def __init__(self, config_path: Optional[str] = None):
        """初始化运行器
        
        Args:
            config_path: 配置文件路径
        """
        self.config = load_config(config_path) if config_path else {}
        self.agents: Dict[str, Any] = {}
        self._ensure_model_clients_registered()
    
    def _ensure_model_clients_registered(self) -> None:
        """确保模型客户端已注册"""
        try:
            # 检查已注册的客户端
            registered_providers = ModelFactory.get_supported_providers()
            logger.info(f"已注册的模型提供商: {registered_providers}")
            
            # 如果没有注册任何客户端，尝试手动注册
            if not registered_providers:
                logger.warning("未发现已注册的模型客户端，尝试手动注册...")
                self._manual_register_clients()
                
        except Exception as e:
            logger.error(f"检查模型客户端注册状态失败: {e}")
    
    def _manual_register_clients(self) -> None:
        """手动注册模型客户端"""
        try:
            # 尝试注册OpenAI客户端
            try:
                from multiagent.models.openai_client import OpenAIClient
                ModelFactory.register_client("openai", OpenAIClient)
                logger.info("成功注册OpenAI客户端")
            except ImportError as e:
                logger.warning(f"无法导入OpenAI客户端: {e}")
            
            # 尝试注册千帆客户端
            try:
                from multiagent.models.qianfan_client import QianfanClient
                ModelFactory.register_client("qianfan", QianfanClient)
                ModelFactory.register_client("baidu", QianfanClient)
                logger.info("成功注册千帆客户端")
            except ImportError as e:
                logger.warning(f"无法导入千帆客户端: {e}")
            
            # 尝试注册DeepSeek客户端
            try:
                from multiagent.models.deepseek_client import DeepSeekClient
                ModelFactory.register_client("deepseek", DeepSeekClient)
                logger.info("成功注册DeepSeek客户端")
            except ImportError as e:
                logger.warning(f"无法导入DeepSeek客户端: {e}")
                
        except Exception as e:
            logger.error(f"手动注册模型客户端失败: {e}")
    
    async def initialize_agents(self) -> None:
        """初始化智能体"""
        logger.info("初始化智能体...")
        
        try:
            # 创建中文智能体配置
            agent_config = AgentConfig(
                name="chinese_assistant",
                description="中文智能助手",
                model_provider=self.config.get("model_provider", "qianfan"),
                model_name=self.config.get("model_name", "ERNIE-Bot-turbo"),
                temperature=self.config.get("temperature", 0.7),
                max_tokens=self.config.get("max_tokens", 4000),
                system_prompt=self.config.get("system_prompt", "你是一个专业的中文AI助手，请用中文回答用户的问题。"),
                enabled_tools=self.config.get("enabled_tools", []),
                enable_cache=self.config.get("enable_cache", True),
                cache_ttl=self.config.get("cache_ttl", 3600)
            )
            
            # 验证配置
            agent_config.validate()
            
            # 创建中文智能体
            self.agents["chinese"] = ChineseAgent(
                name="chinese_assistant",
                config=agent_config
            )
            
            # 构建智能体
            await self.agents["chinese"].build()
            
            logger.info("中文智能体初始化完成")
            
        except Exception as e:
            logger.error(f"初始化智能体失败: {e}")
            raise
    
    async def interactive_mode(self) -> None:
        """交互式模式"""
        print("🤖 MultiAgent-Flow 交互式模式")
        print("输入 'quit' 或 'exit' 退出")
        print("=" * 50)
        
        agent = self.agents["chinese"]
        
        while True:
            try:
                user_input = input("\n👤 您: ").strip()
                
                if user_input.lower() in ['quit', 'exit', '退出']:
                    print("👋 再见！")
                    break
                
                if not user_input:
                    continue
                
                print("🤖 助手: ", end="", flush=True)
                
                # 使用process方法处理用户输入
                response_data = await agent.process(user_input)
                response = response_data.get("response", "抱歉，无法处理您的请求")
                
                print(response)
                
                # 显示工具使用信息（如果有）
                metadata = response_data.get("metadata", {})
                if metadata.get("tool_results"):
                    print(f"🔧 使用了 {len(metadata['tool_results'])} 个工具")
                
            except KeyboardInterrupt:
                print("\n\n👋 再见！")
                break
            except Exception as e:
                logger.error(f"处理用户输入时出错: {e}")
                print(f"❌ 出现错误: {e}")
    
    async def batch_mode(self, input_file: str, output_file: Optional[str] = None) -> None:
        """批量处理模式"""
        logger.info(f"批量处理模式: {input_file}")
        
        if not os.path.exists(input_file):
            logger.error(f"输入文件不存在: {input_file}")
            return
        
        agent = self.agents["chinese"]
        results = []
        
        with open(input_file, 'r', encoding='utf-8') as f:
            lines = f.readlines()
        
        for i, line in enumerate(lines, 1):
            line = line.strip()
            if not line:
                continue
            
            logger.info(f"处理第 {i} 行: {line[:50]}...")
            try:
                response_data = await agent.process(line)
                results.append({
                    "input": line,
                    "output": response_data.get("response", "处理失败"),
                    "metadata": response_data.get("metadata", {}),
                    "line_number": i
                })
            except Exception as e:
                logger.error(f"处理第 {i} 行时出错: {e}")
                results.append({
                    "input": line,
                    "output": f"错误: {e}",
                    "metadata": {"error": True},
                    "line_number": i
                })
        
        # 保存结果
        if output_file:
            with open(output_file, 'w', encoding='utf-8') as f:
                for result in results:
                    f.write(f"输入: {result['input']}\n")
                    f.write(f"输出: {result['output']}\n")
                    if result['metadata'].get('tool_results'):
                        f.write(f"工具使用: {len(result['metadata']['tool_results'])} 个\n")
                    f.write("-" * 50 + "\n")
            logger.info(f"结果已保存到: {output_file}")
        else:
            for result in results:
                print(f"输入: {result['input']}")
                print(f"输出: {result['output']}")
                if result['metadata'].get('tool_results'):
                    print(f"工具使用: {len(result['metadata']['tool_results'])} 个")
                print("-" * 50)
    
    async def web_mode(self, host: str = "localhost", port: int = 8000) -> None:
        """Web服务模式"""
        try:
            import uvicorn
            from multiagent.web import create_app
        except ImportError:
            logger.error("Web模式需要安装fastapi和uvicorn: pip install fastapi uvicorn")
            return
        
        logger.info(f"启动Web服务: http://{host}:{port}")
        app = create_app(self.agents)
        
        config = uvicorn.Config(
            app=app,
            host=host,
            port=port,
            log_level="info"
        )
        server = uvicorn.Server(config)
        await server.serve()
    
    async def cleanup(self) -> None:
        """清理资源"""
        logger.info("清理运行器资源...")
        for name, agent in self.agents.items():
            try:
                await agent.cleanup()
                logger.info(f"已清理智能体: {name}")
            except Exception as e:
                logger.warning(f"清理智能体 {name} 时出错: {e}")

async def main():
    """主函数"""
    parser = argparse.ArgumentParser(description="MultiAgent-Flow 运行器")
    parser.add_argument("--mode", "-m", choices=["interactive", "batch", "web"], 
                       default="interactive", help="运行模式")
    parser.add_argument("--config", "-c", help="配置文件路径")
    parser.add_argument("--input", "-i", help="批量模式的输入文件")
    parser.add_argument("--output", "-o", help="批量模式的输出文件")
    parser.add_argument("--host", default="localhost", help="Web模式的主机地址")
    parser.add_argument("--port", type=int, default=8000, help="Web模式的端口")
    
    args = parser.parse_args()
    
    # 创建运行器
    runner = MultiAgentRunner(args.config)
    
    try:
        # 初始化智能体
        await runner.initialize_agents()
        
        # 根据模式运行
        if args.mode == "interactive":
            await runner.interactive_mode()
        elif args.mode == "batch":
            if not args.input:
                print("❌ 批量模式需要指定输入文件 --input")
                sys.exit(1)
            await runner.batch_mode(args.input, args.output)
        elif args.mode == "web":
            await runner.web_mode(args.host, args.port)
            
    except Exception as e:
        logger.error(f"运行时出错: {e}")
        sys.exit(1)
    finally:
        # 清理资源
        try:
            await runner.cleanup()
        except Exception as e:
            logger.warning(f"清理资源时出错: {e}")

if __name__ == "__main__":
    asyncio.run(main())