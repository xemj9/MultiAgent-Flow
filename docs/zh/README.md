# MultiAgent-Flow 中文文档

欢迎使用 MultiAgent-Flow，一个专为中文环境设计的多智能体流程框架。

## 📖 目录

- [快速开始](#快速开始)
- [核心概念](#核心概念)
- [API 文档](#api-文档)
- [教程指南](#教程指南)
- [示例代码](#示例代码)
- [配置说明](#配置说明)
- [部署指南](#部署指南)
- [常见问题](#常见问题)

## 🚀 快速开始

### 环境要求

- Python 3.8+
- 支持的操作系统：Linux、macOS、Windows
- 内存：建议 4GB 以上
- 磁盘空间：至少 2GB 可用空间

### 安装步骤

1. **克隆项目**
   ```bash
   git clone https://github.com/your-org/MultiAgent-Flow.git
   cd MultiAgent-Flow
   ```

2. **安装依赖**
   ```bash
   # 基础安装
   bash scripts/install.sh
   
   # 开发环境安装
   bash scripts/install.sh --dev
   
   # 使用虚拟环境安装
   bash scripts/install.sh --venv --dev
   ```

3. **配置环境**
   ```bash
   # 复制环境配置文件
   cp .env.example .env
   
   # 编辑配置文件，添加必要的API密钥
   vim .env
   ```

4. **运行测试**
   ```bash
   # 运行基础测试
   make test
   
   # 运行完整测试套件
   pytest tests/ -v
   ```

### 第一个示例

创建一个简单的中文智能体：

```python
from multiagent import ChineseAgent
from multiagent.config import AgentConfig

# 创建配置
config = AgentConfig(
    model="ERNIE-Bot-turbo",
    temperature=0.7,
    max_tokens=2000
)

# 初始化智能体
agent = ChineseAgent(config=config)

# 发送消息
response = agent.chat("你好，请介绍一下自己")
print(response.content)
```

## 🧠 核心概念

### 智能体 (Agents)

MultiAgent-Flow 提供了多种类型的智能体：

- **ChineseAgent**: 专为中文优化的通用智能体
- **CustomerServiceAgent**: 客户服务专用智能体
- **EducationAgent**: 教育场景智能体
- **BusinessAgent**: 商业分析智能体

### 工具系统 (Tools)

框架内置了丰富的工具集：

- **文本处理工具**: 中文分词、情感分析、关键词提取
- **知识库工具**: 文档检索、问答匹配
- **HTTP客户端**: API调用、数据获取
- **自定义工具**: 支持用户扩展

### 配置管理

- **分层配置**: 支持全局、环境、智能体级别的配置
- **动态加载**: 运行时配置更新
- **环境隔离**: 开发、测试、生产环境配置分离

## 📚 API 文档

### 智能体 API

#### ChineseAgent

```python
class ChineseAgent:
    def __init__(self, config: AgentConfig):
        """初始化中文智能体"""
        
    def chat(self, message: str, **kwargs) -> AgentResponse:
        """发送聊天消息"""
        
    def stream_chat(self, message: str, **kwargs) -> Iterator[AgentResponse]:
        """流式聊天"""
        
    def add_tool(self, tool: BaseTool):
        """添加工具"""
        
    def set_system_prompt(self, prompt: str):
        """设置系统提示"""
```

#### 配置类

```python
class AgentConfig:
    model: str = "ERNIE-Bot-turbo"
    temperature: float = 0.7
    max_tokens: int = 2000
    stream: bool = False
    tools: List[str] = []
    system_prompt: str = ""
```

### 工具 API

#### 文本处理器

```python
class TextProcessor:
    def segment(self, text: str) -> List[str]:
        """中文分词"""
        
    def extract_keywords(self, text: str, top_k: int = 10) -> List[str]:
        """关键词提取"""
        
    def analyze_sentiment(self, text: str) -> SentimentResult:
        """情感分析"""
```

## 🎯 教程指南

### 基础教程

1. [安装和配置](tutorials/installation.md)
2. [创建第一个智能体](tutorials/first-agent.md)
3. [使用工具系统](tutorials/tools-usage.md)
4. [配置管理](tutorials/configuration.md)

### 进阶教程

1. [自定义智能体](tutorials/custom-agent.md)
2. [工具开发](tutorials/tool-development.md)
3. [多智能体协作](tutorials/multi-agent.md)
4. [性能优化](tutorials/performance.md)

### 场景教程

1. [客户服务机器人](tutorials/customer-service.md)
2. [教育辅导系统](tutorials/education-system.md)
3. [商业数据分析](tutorials/business-analysis.md)
4. [知识问答系统](tutorials/qa-system.md)

## 💡 示例代码

### 客户服务示例

```python
from multiagent.agents import CustomerServiceAgent
from multiagent.tools import KnowledgeBase

# 初始化知识库
kb = KnowledgeBase("data/knowledge/faq.json")

# 创建客服智能体
agent = CustomerServiceAgent()
agent.add_tool(kb)

# 处理客户咨询
response = agent.handle_inquiry("如何退换货？")
```

### 教育辅导示例

```python
from multiagent.agents import EducationAgent
from multiagent.tools import TextProcessor

# 创建教育智能体
agent = EducationAgent(
    subject="数学",
    grade_level="初中"
)

# 解答学生问题
response = agent.answer_question("什么是二次函数？")
```

### 商业分析示例

```python
from multiagent.agents import BusinessAgent
from multiagent.tools import DataAnalyzer

# 创建商业分析智能体
agent = BusinessAgent()
agent.add_tool(DataAnalyzer())

# 分析销售数据
analysis = agent.analyze_sales_data("data/sales_2024.csv")
```

## ⚙️ 配置说明

### 环境配置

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

### 智能体配置

```yaml
# configs/agents/chinese_agent.yaml
name: "chinese_agent"
model: "ERNIE-Bot-turbo"
temperature: 0.7
max_tokens: 2000

system_prompt: |
  你是一个专业的中文AI助手，具备以下特点：
  1. 精通中文语言和文化
  2. 能够理解上下文和语境
  3. 提供准确、有用的回答

tools:
  - text_processor
  - sentiment_analyzer
  - knowledge_base
```

### 工具配置

```yaml
# configs/tools/text_processor.yaml
name: "text_processor"
type: "chinese_nlp"

settings:
  jieba_dict: "data/dicts/chinese_dict.txt"
  stopwords: "data/lexicons/stopwords.txt"
  enable_pos_tagging: true
  enable_ner: true
```

## 🚀 部署指南

### 本地部署

```bash
# 启动开发服务器
python scripts/run.py --mode interactive

# 启动Web服务
python scripts/run.py --mode web --port 8000
```

### Docker 部署

```bash
# 构建镜像
docker build -t multiagent-flow .

# 运行容器
docker run -p 8000:8000 -e OPENAI_API_KEY=your_key multiagent-flow
```

### 生产部署

```bash
# 使用 Gunicorn
gunicorn -c gunicorn.conf.py app:app

# 使用 Uvicorn
uvicorn app:app --host 0.0.0.0 --port 8000 --workers 4
```

## ❓ 常见问题

### 安装问题

**Q: 安装依赖时出现错误怎么办？**

A: 请确保Python版本为3.8+，并尝试以下解决方案：
```bash
# 升级pip
pip install --upgrade pip

# 清理缓存
pip cache purge

# 重新安装
pip install -r requirements.txt
```

**Q: 如何配置百度API？**

A: 在 `.env` 文件中添加：

QIANFAN_AK=your_access_key QIANFAN_SK=your_secret_key


### 使用问题

**Q: 智能体响应速度慢怎么办？**

A: 可以尝试以下优化：
- 减少 `max_tokens` 参数
- 启用流式响应
- 使用更快的模型
- 配置本地缓存

**Q: 如何添加自定义工具？**

A: 继承 `BaseTool` 类并实现必要方法：
```python
from multiagent.tools import BaseTool

class MyTool(BaseTool):
    def execute(self, **kwargs):
        # 实现工具逻辑
        pass
```

### 错误处理

**Q: API调用失败怎么办？**

A: 检查以下项目：
- API密钥是否正确
- 网络连接是否正常
- 请求频率是否超限
- 模型参数是否合法

## 📞 获取帮助

- **GitHub Issues**: [提交问题](https://github.com/your-org/MultiAgent-Flow/issues)
- **讨论区**: [参与讨论](https://github.com/your-org/MultiAgent-Flow/discussions)
- **邮件支持**: support@multiagent-flow.com
- **文档反馈**: docs@multiagent-flow.com

## 🤝 贡献指南

我们欢迎社区贡献！请查看 [贡献指南](../CONTRIBUTING.md) 了解如何参与项目开发。

## 📄 许可证

本项目采用 MIT 许可证，详见 [LICENSE](../../LICENSE) 文件。

---

**更新时间**: 2024年1月
**文档版本**: v1.0.0