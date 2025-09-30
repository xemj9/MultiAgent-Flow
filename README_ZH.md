# MultiAgent-Flow

专为中文场景和百度生态系统优化的强大多智能体框架。

## 👨‍💻 Author

**xiemj**
- GitHub: [@xemj9](https://github.com/xemj9)
- Email: 785631669@qq.com

[![Python Version](https://img.shields.io/badge/python-3.10%2B-blue.svg)](https://python.org)
[![License](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)
[![Framework](https://img.shields.io/badge/framework-FastAPI-009688.svg)](https://fastapi.tiangolo.com/)
[![GitHub](https://img.shields.io/badge/GitHub-xemj9-blue.svg)](https://github.com/xemj9/MultiAgent-Flow)

[![Python 版本](https://img.shields.io/badge/python-3.10%2B-blue.svg)](https://python.org)
[![许可证](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)
[![框架](https://img.shields.io/badge/framework-FastAPI-009688.svg)](https://fastapi.tiangolo.com/)

## 🌟 特性

- **中文优化智能体**: 专门针对中文语言处理和理解优化的智能体
- **多模型支持**: 兼容 OpenAI、DeepSeek 和百度千帆模型
- **丰富工具生态**: 内置文本处理、情感分析、知识库和HTTP请求工具
- **灵活配置管理**: 统一配置管理，支持环境特定设置
- **Web API 接口**: 基于 FastAPI 的 REST API，提供完整文档
- **生产就绪**: 完整的测试框架、日志记录、缓存和错误处理
- **百度生态集成**: 原生集成百度AI服务和中文文本处理

## 🚀 快速开始

### 安装

```bash
# 克隆仓库
git clone https://github.com/xemj9/MultiAgent-Flow.git
cd MultiAgent-Flow

# 安装依赖
pip install -e .

# 或使用安装脚本
chmod +x scripts/install.sh
./scripts/install.sh
```

### 基本使用

```python
import asyncio
from multiagent.agents.chinese_agent import ChineseAgent
from multiagent.config.agent_config import AgentConfig

async def main():
    # 配置中文智能体
    config = AgentConfig(
        name="chinese_assistant",
        model_provider="openai",  # 或 "deepseek", "qianfan"
        model_name="gpt-3.5-turbo",
        system_prompt="你是一个专业的中文AI助手",
        enabled_tools=["text_processor", "sentiment_analyzer"]
    )
    
    # 创建并初始化智能体
    agent = ChineseAgent("assistant", config)
    await agent.build()
    
    # 与智能体对话
    response = await agent.chat("你好，请介绍一下自己")
    print(response)
    
    await agent.cleanup()

if __name__ == "__main__":
    asyncio.run(main())
```

### Web API 服务器

```bash
# 使用运行脚本启动Web服务器
python scripts/run.py --mode web --host 0.0.0.0 --port 8000

# 或直接使用 FastAPI 应用
python -c "
import asyncio
from multiagent.web.app import create_app
import uvicorn

app = create_app()
uvicorn.run(app, host='0.0.0.0', port=8000)
"
```

## 📋 配置

### 环境变量

```bash
# 模型 API 密钥
export OPENAI_API_KEY="your-openai-key"
export QIANFAN_ACCESS_KEY="your-qianfan-access-key"
export QIANFAN_SECRET_KEY="your-qianfan-secret-key"
export DEEPSEEK_API_KEY="your-deepseek-key"
```

### 配置文件

编辑 `configs/config.yaml` 进行自定义配置：

```yaml
# 模型配置
model_provider: "qianfan"
model_name: "ERNIE-Bot-turbo"
temperature: 0.7
max_tokens: 4000

# 系统提示
system_prompt: "你是一个专业的中文AI助手..."

# 启用的工具
enabled_tools:
  - "text_processor"
  - "sentiment_analyzer"
  - "knowledge_base"
  - "http_client"

# 性能设置
enable_cache: true
cache_ttl: 3600
max_retries: 3
```

## 🛠️ 可用工具

- **TextProcessor**: 中文文本处理、分词和分析
- **SentimentAnalyzer**: 中文文本情感和情绪分析
- **KnowledgeBase**: 文档存储和检索系统
- **HTTPClient**: HTTP请求处理，支持重试和错误管理

## 🏗️ 架构
MultiAgent-Flow/
├── multiagent/           # 核心框架
│   ├── agents/          # 智能体实现
│   │   ├── chinese_agent.py      # 中文优化智能体
│   │   ├── business_agent.py     # 商业分析智能体
│   │   ├── education_agent.py    # 教育辅导智能体
│   │   └── customer_service_agent.py  # 客服智能体
│   ├── models/          # 模型客户端 (OpenAI, DeepSeek, Qianfan)
│   │   ├── openai_client.py      # OpenAI 集成
│   │   ├── deepseek_client.py    # DeepSeek 集成
│   │   └── qianfan_client.py     # 百度千帆集成
│   ├── tools/           # 工具生态系统
│   │   ├── text_processor.py     # 中文文本处理
│   │   ├── sentiment_analyzer.py # 情感分析
│   │   ├── knowledge_base.py     # 知识管理
│   │   └── http_client.py        # HTTP请求
│   ├── config/          # 配置管理
│   ├── web/             # FastAPI Web 接口
│   └── utils/           # 工具和助手
├── configs/             # 配置文件
│   ├── agents/          # 智能体特定配置
│   ├── models/          # 模型特定配置
│   ├── tools/           # 工具特定配置
│   └── environments/    # 环境特定配置
├── examples/            # 使用示例
│   ├── basic_usage/     # 基础使用示例
│   ├── business_analysis/  # 商业分析示例
│   ├── customer_service/   # 客服示例
│   └── education/       # 教育示例
├── tests/               # 测试套件
│   ├── unit/           # 单元测试
│   ├── integration/    # 集成测试
│   └── performance/    # 性能测试
└── docs/                # 文档



## 🧪 测试

```bash
# 运行所有测试
make test

# 运行特定测试类别
make test-unit
make test-integration
make test-performance

# 运行覆盖率测试
pytest --cov=multiagent tests/

# 测试运行脚本
python scripts/test_run.py
```

## 📚 文档

- **API 文档**: 运行Web服务器后访问 `/docs`
- **示例**: 查看 `examples/` 目录了解使用模式
- **配置指南**: 查看 `docs/` 获取详细配置选项
- **API 生成**: 使用 `docs/generate_api_docs.py` 生成文档

## 🚀 运行应用

### 交互模式
```bash
python scripts/run.py --mode interactive
```

### 批处理模式
```bash
python scripts/run.py --mode batch --input input.txt --output output.txt
```

### Web服务器模式
```bash
python scripts/run.py --mode web --host 0.0.0.0 --port 8000
```

## 🤝 贡献

1. Fork 仓库
2. 创建特性分支 (`git checkout -b feature/amazing-feature`)
3. 提交更改 (`git commit -m 'Add amazing feature'`)
4. 推送到分支 (`git push origin feature/amazing-feature`)
5. 开启 Pull Request

### 开发环境设置

```bash
# 安装开发依赖
pip install -e ".[dev]"

# 安装 pre-commit 钩子
pre-commit install

# 运行代码检查
make lint

# 格式化代码
make format
```

## 📄 许可证

本项目采用 MIT 许可证 - 查看 [LICENSE](LICENSE) 文件了解详情。

## 🔗 链接

- [文档](docs/)
- [示例](examples/)
- [问题跟踪](../../issues)
- [更新日志](CHANGELOG.md)

## 🙏 致谢

- 基于 [FastAPI](https://fastapi.tiangolo.com/) 构建
- 由 [OpenAI](https://openai.com/)、[DeepSeek](https://deepseek.com/) 和 [百度千帆](https://cloud.baidu.com/product/wenxinworkshop) 提供支持
- 使用专业的中文NLP库进行中文文本处理

## 🔧 故障排除

### 常见问题

1. **导入错误**: 确保已使用 `pip install -e .` 安装包
2. **API密钥问题**: 确保在环境变量中正确设置了API密钥
3. **配置错误**: 检查 `configs/config.yaml` 文件的语法错误
4. **模型连接问题**: 验证网络连接和API密钥有效性

### 获取帮助

如果您在使用过程中遇到问题，请：

1. 查看 [文档](docs/) 和 [示例](examples/)
2. 搜索 [已有问题](../../issues)
3. 创建新的 [Issue](../../issues/new) 并提供详细信息

## 📞 支持

如果您需要技术支持：

1. 查阅项目文档和示例代码
2. 在GitHub Issues中搜索相关问题
3. 提交新的Issue并详细描述问题
4. 参与社区讨论

## 🎯 路线图

- [ ] 支持更多中文大语言模型（如智谱AI、通义千问等）
- [ ] 增强工具生态系统（添加更多专业工具）
- [ ] 添加图形化配置界面
- [ ] 支持分布式部署和负载均衡
- [ ] 集成更多百度AI服务
- [ ] 添加多智能体协作功能
- [ ] 支持插件系统
- [ ] 增加监控和分析功能

## 🌟 特色功能

### 中文优化
- 专门的中文文本处理工具
- 中文情感分析和语义理解
- 支持中文分词和词性标注
- 中文知识库构建和检索

### 百度生态集成
- 原生支持百度千帆大模型
- 集成百度AI开放平台服务
- 支持百度语音识别和合成
- 兼容百度智能云服务

### 企业级特性
- 完整的安全认证体系
- 详细的审计日志记录
- 高性能缓存机制
- 灵活的配置管理
- 全面的错误处理

---

**MultiAgent-Flow** - 让AI智能体更懂中文 🇨🇳