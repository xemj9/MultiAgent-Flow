# MultiAgent-Flow

A powerful multi-agent framework optimized for Chinese scenarios and Baidu ecosystem integration.

## 👨‍💻 Author

**xiemj**
- GitHub: [@xemj9](https://github.com/xemj9)
- Email: 785631669@qq.com

[![Python Version](https://img.shields.io/badge/python-3.10%2B-blue.svg)](https://python.org)
[![License](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)
[![Framework](https://img.shields.io/badge/framework-FastAPI-009688.svg)](https://fastapi.tiangolo.com/)
[![GitHub](https://img.shields.io/badge/GitHub-xemj9-blue.svg)](https://github.com/xemj9/MultiAgent-Flow)

[![Python Version](https://img.shields.io/badge/python-3.10%2B-blue.svg)](https://python.org)
[![License](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)
[![Framework](https://img.shields.io/badge/framework-FastAPI-009688.svg)](https://fastapi.tiangolo.com/)

## 🌟 Features

- **Chinese-Optimized AI Agents**: Specialized agents for Chinese language processing and understanding
- **Multi-Model Support**: Compatible with OpenAI, DeepSeek, and Baidu Qianfan models
- **Rich Tool Ecosystem**: Built-in tools for text processing, sentiment analysis, knowledge base, and HTTP requests
- **Flexible Configuration**: Unified configuration management with environment-specific settings
- **Web API Interface**: FastAPI-based REST API with comprehensive documentation
- **Production Ready**: Complete testing framework, logging, caching, and error handling
- **Baidu Ecosystem**: Native integration with Baidu AI services and Chinese text processing

## 🚀 Quick Start

### Installation

```bash
# Clone the repository
git clone https://github.com/xemj9/MultiAgent-Flow.git
cd MultiAgent-Flow

# Install dependenciesF
pip install -e .

# Or use the installation script
chmod +x scripts/install.sh
./scripts/install.sh
```

### Basic Usage

```python
import asyncio
from multiagent.agents.chinese_agent import ChineseAgent
from multiagent.config.agent_config import AgentConfig

async def main():
    # Configure the Chinese agent
    config = AgentConfig(
        name="chinese_assistant",
        model_provider="openai",  # or "deepseek", "qianfan"
        model_name="gpt-3.5-turbo",
        system_prompt="你是一个专业的中文AI助手",
        enabled_tools=["text_processor", "sentiment_analyzer"]
    )
    
    # Create and initialize agent
    agent = ChineseAgent("assistant", config)
    await agent.build()
    
    # Chat with the agent
    response = await agent.chat("你好，请介绍一下自己")
    print(response)
    
    await agent.cleanup()

if __name__ == "__main__":
    asyncio.run(main())
```

### Web API Server

```bash
# Start the web server using the runner script
python scripts/run.py --mode web --host 0.0.0.0 --port 8000

# Or use the FastAPI app directly
python -c "
import asyncio
from multiagent.web.app import create_app
import uvicorn

app = create_app()
uvicorn.run(app, host='0.0.0.0', port=8000)
"
```

## 📋 Configuration

### Environment Variables

```bash
# Model API Keys
export OPENAI_API_KEY="your-openai-key"
export QIANFAN_ACCESS_KEY="your-qianfan-access-key"
export QIANFAN_SECRET_KEY="your-qianfan-secret-key"
export DEEPSEEK_API_KEY="your-deepseek-key"
```

### Configuration File

Edit `configs/config.yaml` to customize:

```yaml
# Model configuration
model_provider: "qianfan"
model_name: "ERNIE-Bot-turbo"
temperature: 0.7
max_tokens: 4000

# System prompt
system_prompt: "你是一个专业的中文AI助手..."

# Enabled tools
enabled_tools:
  - "text_processor"
  - "sentiment_analyzer"
  - "knowledge_base"
  - "http_client"

# Performance settings
enable_cache: true
cache_ttl: 3600
max_retries: 3
```

## 🛠️ Available Tools

- **TextProcessor**: Chinese text processing, segmentation, and analysis
- **SentimentAnalyzer**: Emotion and sentiment analysis for Chinese text
- **KnowledgeBase**: Document storage and retrieval system
- **HTTPClient**: HTTP request handling with retry and error management

## 🏗️ Architecture
MultiAgent-Flow/
├── multiagent/           # Core framework
│   ├── agents/          # Agent implementations
│   │   ├── chinese_agent.py      # Chinese-optimized agent
│   │   ├── business_agent.py     # Business analysis agent
│   │   ├── education_agent.py    # Education tutor agent
│   │   └── customer_service_agent.py  # Customer service agent
│   ├── models/          # Model clients (OpenAI, DeepSeek, Qianfan)
│   │   ├── openai_client.py      # OpenAI integration
│   │   ├── deepseek_client.py    # DeepSeek integration
│   │   └── qianfan_client.py     # Baidu Qianfan integration
│   ├── tools/           # Tool ecosystem
│   │   ├── text_processor.py     # Chinese text processing
│   │   ├── sentiment_analyzer.py # Sentiment analysis
│   │   ├── knowledge_base.py     # Knowledge management
│   │   └── http_client.py        # HTTP requests
│   ├── config/          # Configuration management
│   ├── web/             # FastAPI web interface
│   └── utils/           # Utilities and helpers
├── configs/             # Configuration files
│   ├── agents/          # Agent-specific configs
│   ├── models/          # Model-specific configs
│   ├── tools/           # Tool-specific configs
│   └── environments/    # Environment-specific configs
├── examples/            # Usage examples
│   ├── basic_usage/     # Basic usage examples
│   ├── business_analysis/  # Business analysis examples
│   ├── customer_service/   # Customer service examples
│   └── education/       # Education examples
├── tests/               # Test suite
│   ├── unit/           # Unit tests
│   ├── integration/    # Integration tests
│   └── performance/    # Performance tests
└── docs/                # Documentation



## 🧪 Testing

```bash
# Run all tests
make test

# Run specific test categories
make test-unit
make test-integration
make test-performance

# Run with coverage
pytest --cov=multiagent tests/

# Test the runner script
python scripts/test_run.py
```

## 📚 Documentation

- **API Documentation**: Available at `/docs` when running the web server
- **Examples**: Check the `examples/` directory for usage patterns
- **Configuration Guide**: See `docs/` for detailed configuration options
- **API Generation**: Use `docs/generate_api_docs.py` to generate documentation

## 🚀 Running the Application

### Interactive Mode
```bash
python scripts/run.py --mode interactive
```

### Batch Processing Mode
```bash
python scripts/run.py --mode batch --input input.txt --output output.txt
```

### Web Server Mode
```bash
python scripts/run.py --mode web --host 0.0.0.0 --port 8000
```

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

### Development Setup

```bash
# Install development dependencies
pip install -e ".[dev]"

# Install pre-commit hooks
pre-commit install

# Run linting
make lint

# Format code
make format
```

## 📄 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## 🔗 Links

- [Documentation](docs/)
- [Examples](examples/)
- [Issue Tracker](../../issues)
- [Changelog](CHANGELOG.md)

## 🙏 Acknowledgments

- Built with [FastAPI](https://fastapi.tiangolo.com/)
- Powered by [OpenAI](https://openai.com/), [DeepSeek](https://deepseek.com/), and [Baidu Qianfan](https://cloud.baidu.com/product/wenxinworkshop)
- Chinese text processing with specialized NLP libraries

## 🔧 Troubleshooting

### Common Issues

1. **Import Errors**: Make sure you've installed the package with `pip install -e .`
2. **API Key Issues**: Ensure your API keys are properly set in environment variables
3. **Configuration Errors**: Check your `configs/config.yaml` file for syntax errors
4. **Model Connection Issues**: Verify your internet connection and API key validity

### Getting Help

If you encounter issues:

1. Check the [documentation](docs/) and [examples](examples/)
2. Search [existing issues](../../issues)
3. Create a [new issue](../../issues/new) with detailed information

---

**MultiAgent-Flow** - Making AI agents understand Chinese better 🇨🇳