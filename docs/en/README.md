# MultiAgent-Flow Documentation

Welcome to MultiAgent-Flow, a multi-agent workflow framework designed specifically for Chinese language environments.

## 📖 Table of Contents

- [Quick Start](#quick-start)
- [Core Concepts](#core-concepts)
- [API Reference](#api-reference)
- [Tutorials](#tutorials)
- [Examples](#examples)
- [Configuration](#configuration)
- [Deployment](#deployment)
- [FAQ](#faq)

## 🚀 Quick Start

### Requirements

- Python 3.8+
- Supported OS: Linux, macOS, Windows
- Memory: 4GB+ recommended
- Disk Space: At least 2GB available

### Installation

1. **Clone the Repository**
   ```bash
   git clone https://github.com/your-org/MultiAgent-Flow.git
   cd MultiAgent-Flow
   ```

2. **Install Dependencies**
   ```bash
   # Basic installation
   bash scripts/install.sh
   
   # Development installation
   bash scripts/install.sh --dev
   
   # Install with virtual environment
   bash scripts/install.sh --venv --dev
   ```

3. **Configure Environment**
   ```bash
   # Copy environment configuration
   cp .env.example .env
   
   # Edit configuration file and add necessary API keys
   vim .env
   ```

4. **Run Tests**
   ```bash
   # Run basic tests
   make test
   
   # Run full test suite
   pytest tests/ -v
   ```

### First Example

Create a simple Chinese agent:

```python
from multiagent import ChineseAgent
from multiagent.config import AgentConfig

# Create configuration
config = AgentConfig(
    model="ERNIE-Bot-turbo",
    temperature=0.7,
    max_tokens=2000
)

# Initialize agent
agent = ChineseAgent(config=config)

# Send message
response = agent.chat("Hello, please introduce yourself")
print(response.content)
```

## 🧠 Core Concepts

### Agents

MultiAgent-Flow provides various types of agents:

- **ChineseAgent**: General-purpose agent optimized for Chinese
- **CustomerServiceAgent**: Specialized for customer service
- **EducationAgent**: Designed for educational scenarios
- **BusinessAgent**: Focused on business analysis

### Tool System

The framework includes a rich set of built-in tools:

- **Text Processing Tools**: Chinese word segmentation, sentiment analysis, keyword extraction
- **Knowledge Base Tools**: Document retrieval, Q&A matching
- **HTTP Client**: API calls, data fetching
- **Custom Tools**: Support for user extensions

### Configuration Management

- **Layered Configuration**: Global, environment, and agent-level configurations
- **Dynamic Loading**: Runtime configuration updates
- **Environment Isolation**: Separate configurations for dev, test, and production

## 📚 API Reference

### Agent API

#### ChineseAgent

```python
class ChineseAgent:
    def __init__(self, config: AgentConfig):
        """Initialize Chinese agent"""
        
    def chat(self, message: str, **kwargs) -> AgentResponse:
        """Send chat message"""
        
    def stream_chat(self, message: str, **kwargs) -> Iterator[AgentResponse]:
        """Stream chat"""
        
    def add_tool(self, tool: BaseTool):
        """Add tool"""
        
    def set_system_prompt(self, prompt: str):
        """Set system prompt"""
```

#### Configuration Classes

```python
class AgentConfig:
    model: str = "ERNIE-Bot-turbo"
    temperature: float = 0.7
    max_tokens: int = 2000
    stream: bool = False
    tools: List[str] = []
    system_prompt: str = ""
```

### Tools API

#### Text Processor

```python
class TextProcessor:
    def segment(self, text: str) -> List[str]:
        """Chinese word segmentation"""
        
    def extract_keywords(self, text: str, top_k: int = 10) -> List[str]:
        """Keyword extraction"""
        
    def analyze_sentiment(self, text: str) -> SentimentResult:
        """Sentiment analysis"""
```

## 🎯 Tutorials

### Basic Tutorials

1. [Installation and Setup](tutorials/installation.md)
2. [Creating Your First Agent](tutorials/first-agent.md)
3. [Using the Tool System](tutorials/tools-usage.md)
4. [Configuration Management](tutorials/configuration.md)

### Advanced Tutorials

1. [Custom Agent Development](tutorials/custom-agent.md)
2. [Tool Development](tutorials/tool-development.md)
3. [Multi-Agent Collaboration](tutorials/multi-agent.md)
4. [Performance Optimization](tutorials/performance.md)

### Scenario Tutorials

1. [Customer Service Bot](tutorials/customer-service.md)
2. [Educational Tutoring System](tutorials/education-system.md)
3. [Business Data Analysis](tutorials/business-analysis.md)
4. [Knowledge Q&A System](tutorials/qa-system.md)

## 💡 Examples

### Customer Service Example

```python
from multiagent.agents import CustomerServiceAgent
from multiagent.tools import KnowledgeBase

# Initialize knowledge base
kb = KnowledgeBase("data/knowledge/faq.json")

# Create customer service agent
agent = CustomerServiceAgent()
agent.add_tool(kb)

# Handle customer inquiry
response = agent.handle_inquiry("How to return or exchange items?")
```

### Education Example

```python
from multiagent.agents import EducationAgent
from multiagent.tools import TextProcessor

# Create education agent
agent = EducationAgent(
    subject="Mathematics",
    grade_level="Middle School"
)

# Answer student question
response = agent.answer_question("What is a quadratic function?")
```

### Business Analysis Example

```python
from multiagent.agents import BusinessAgent
from multiagent.tools import DataAnalyzer

# Create business analysis agent
agent = BusinessAgent()
agent.add_tool(DataAnalyzer())

# Analyze sales data
analysis = agent.analyze_sales_data("data/sales_2024.csv")
```

## ⚙️ Configuration

### Environment Configuration

```yaml
# configs/environments/dev.yaml
environment: "development"
debug: true

api:
  openai:
    api_key: "${OPENAI_API_KEY}"
    model: "gpt-3.5-turbo"
  
  qianfan:
    ak: "${QIANFAN_AK}"
    sk: "${QIANFAN_SK}"
    model: "ERNIE-Bot-turbo"
```

### Agent Configuration

```yaml
# configs/agents/chinese_agent.yaml
name: "chinese_agent"
model: "ERNIE-Bot-turbo"
temperature: 0.7
max_tokens: 2000

system_prompt: |
  You are a professional Chinese AI assistant with the following characteristics:
  1. Proficient in Chinese language and culture
  2. Able to understand context and nuances
  3. Provide accurate and helpful responses

tools:
  - text_processor
  - sentiment_analyzer
  - knowledge_base
```

## 🚀 Deployment

### Local Deployment

```bash
# Start development server
python scripts/run.py --mode interactive

# Start web service
python scripts/run.py --mode web --port 8000
```

### Docker Deployment

```bash
# Build image
docker build -t multiagent-flow .

# Run container
docker run -p 8000:8000 -e OPENAI_API_KEY=your_key multiagent-flow
```

### Production Deployment

```bash
# Using Gunicorn
gunicorn -c gunicorn.conf.py app:app

# Using Uvicorn
uvicorn app:app --host 0.0.0.0 --port 8000 --workers 4
```

## ❓ FAQ

### Installation Issues

**Q: What to do when dependency installation fails?**

A: Ensure Python version is 3.8+ and try the following solutions:
```bash
# Upgrade pip
pip install --upgrade pip

# Clear cache
pip cache purge

# Reinstall
pip install -r requirements.txt
```

**Q: How to configure Baidu API?**

A: Add to `.env` file:

QIANFAN_AK=your_ak
QIANFAN_SK=your_sk


### Usage Issues

**Q: What to do when agent response is slow?**

A: Try the following optimizations:
- Reduce `max_tokens` parameter
- Enable streaming response
- Use faster models
- Configure local caching

**Q: How to add custom tools?**

A: Inherit from `BaseTool` class and implement necessary methods:
```python
from multiagent.tools import BaseTool

class MyTool(BaseTool):
    def execute(self, **kwargs):
        # Implement tool logic
        pass
```

## 📞 Getting Help

- **GitHub Issues**: [Submit Issues](https://github.com/your-org/MultiAgent-Flow/issues)
- **Discussions**: [Join Discussions](https://github.com/your-org/MultiAgent-Flow/discussions)
- **Email Support**: support@multiagent-flow.com
- **Documentation Feedback**: docs@multiagent-flow.com

## 🤝 Contributing

We welcome community contributions! Please see the [Contributing Guide](../CONTRIBUTING.md) to learn how to participate in project development.

## 📄 License

This project is licensed under the MIT License. See the [LICENSE](../../LICENSE) file for details.

---

**Last Updated**: January 2024
**Documentation Version**: v1.0.0