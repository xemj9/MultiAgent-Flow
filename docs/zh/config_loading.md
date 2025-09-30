# 配置加载机制

MultiAgent-Flow 提供了强大而灵活的配置加载机制，支持多种配置源、优先级处理、自动验证和热重载等功能。

## 核心特性

### 1. 智能配置加载
- 自动环境检测
- 配置文件自动发现
- 默认配置结构创建
- 错误恢复机制

### 2. 多配置源支持
- 默认配置
- 配置文件 (YAML/JSON)
- 环境特定配置
- 环境变量
- 运行时设置

### 3. 优先级处理
配置优先级从低到高：
1. 默认配置 (priority: 1)
2. 配置文件 (priority: 2)
3. 环境文件 (priority: 3)
4. 环境变量 (priority: 4)
5. 运行时设置 (priority: 5)

### 4. 配置验证
- 必需配置项检查
- 类型验证
- 默认值自动设置
- 配置完整性验证

### 5. 热重载
- 文件变化监控
- 自动配置重载
- 变更通知机制

## 基础用法

### 简单配置加载

```python
from multiagent.config import load_config

# 基础配置加载
settings = load_config("configs")

# 获取配置管理器
from multiagent.config import get_config_manager
config_manager = get_config_manager()

# 获取配置值
app_name = config_manager.get("app.name", "默认应用名")
server_port = config_manager.get("server.port", 8000)
```

### 环境特定配置

```python
# 指定环境加载
settings = load_config("configs", environment="production")

# 自动从环境变量获取
import os
os.environ["ENVIRONMENT"] = "development"
settings = load_config("configs")  # 自动使用 development 环境
```

### 配置验证

```python
# 启用配置验证
settings = load_config("configs", validate_config=True)

# 配置验证会自动：
# 1. 检查必需配置项
# 2. 设置缺失配置的默认值
# 3. 验证配置类型
```

### 自动重载

```python
# 启用配置自动重载
settings = load_config("configs", auto_reload=True)

# 当配置文件发生变化时，配置会自动重载
# 支持监听整个配置目录树
```

## 高级用法

### 专用配置加载函数

```python
from multiagent.config import (
    load_agent_config,
    load_model_config,
    load_tool_config
)

# 加载智能体配置
agent_config = load_agent_config("chinese_agent")

# 加载模型配置
model_config = load_model_config("openai")

# 加载工具配置
tool_config = load_tool_config("text_processor")
```

### 配置优先级演示

```python
import os
from multiagent.config import load_config, get_config_manager

# 设置环境变量
os.environ["PORT"] = "9999"

# 加载配置
settings = load_config("configs")
config_manager = get_config_manager()

print(f"端口 (环境变量): {config_manager.get('server.port')}")  # 9999

# 运行时设置（最高优先级）
config_manager.set("server.port", 7777)
print(f"端口 (运行时): {config_manager.get('server.port')}")  # 7777

# 查看配置来源
source = config_manager.get_source("server.port")
print(f"配置来源: {source.value}")  # runtime
```

### 配置变更监听

```python
def config_change_listener(key, old_value, new_value):
    print(f"配置变更: {key} = {old_value} -> {new_value}")

# 添加监听器
config_manager = get_config_manager()
config_manager.add_change_listener(config_change_listener)

# 配置变更时会触发监听器
config_manager.set("app.debug", True)
```

## 配置文件结构

### 目录结构
configs/ ├── agents/ # 智能体配置 │ ├── chinese_agent.yaml │ ├── business_agent.yaml │ └── customer_service.yaml ├── models/ # 模型配置 │ ├── openai.yaml │ ├── deepseek.yaml │ └── qianfan.yaml ├── tools/ # 工具配置 │ ├── text_processor.yaml │ ├── sentiment_analyzer.yaml │ └── knowledge_base.yaml ├── environments/ # 环境配置 │ ├── development.yaml │ ├── production.yaml │ └── staging.yaml └── logging.yaml # 日志配置


### 环境配置示例

```yaml
# configs/environments/development.yaml
app:
  name: "MultiAgent-Flow"
  debug: true
  log_level: "DEBUG"

server:
  host: "localhost"
  port: 8000
  workers: 1
  reload: true

cors:
  allow_origins: ["http://localhost:3000"]
  allow_credentials: true

auth:
  enable: false
  mode: "api_key"

agent:
  default_model: "openai"
  default_temperature: 0.7
  timeout: 30

cache:
  enable: true
  ttl: 3600
  max_size: 1000

logging:
  level: "DEBUG"
  console_enabled: true
  file_enabled: true
```

### 智能体配置示例

```yaml
# configs/agents/chinese_agent.yaml
agent:
  name: "chinese-agent"
  description: "专为中文场景优化的智能体"
  version: "1.0.0"
  language: "zh-CN"

model:
  provider: "baidu"
  model_name: "ernie-bot-turbo"
  api_key: "${BAIDU_API_KEY}"
  secret_key: "${BAIDU_SECRET_KEY}"
  temperature: 0.7
  max_tokens: 2048

chinese:
  preprocessing:
    normalize_punctuation: true
    convert_traditional: false
    remove_extra_spaces: true
  
  tokenization:
    engine: "jieba"
    user_dict_path: "configs/dicts/user_dict.txt"

prompts:
  system_template: |
    你是一个专业的中文AI助手，具备以下特点：
    1. 精通中文语言和文化
    2. 能够理解上下文和语境
    3. 提供准确、有用的信息
```

## 环境变量映射

系统支持以下环境变量：

| 环境变量 | 配置键 | 说明 |
|---------|--------|------|
| `ENVIRONMENT` | `app.environment` | 运行环境 |
| `DEBUG` | `app.debug` | 调试模式 |
| `LOG_LEVEL` | `app.log_level` | 日志级别 |
| `HOST` | `server.host` | 服务器主机 |
| `PORT` | `server.port` | 服务器端口 |
| `WORKERS` | `server.workers` | 工作进程数 |
| `ALLOWED_ORIGINS` | `cors.allow_origins` | 允许的源 |
| `ENABLE_AUTH` | `auth.enable` | 启用认证 |
| `AUTH_MODE` | `auth.mode` | 认证模式 |
| `JWT_SECRET_KEY` | `auth.jwt_secret` | JWT密钥 |
| `VALID_API_KEYS` | `auth.api_keys` | 有效API密钥 |

## 错误处理

### 配置加载错误

```python
from multiagent.config import load_config, ConfigurationError

try:
    settings = load_config("configs")
except ConfigurationError as e:
    print(f"配置加载失败: {e}")
    # 系统会自动回退到最小配置
```

### 最小配置模式

当配置加载失败时，系统会自动启用最小配置模式：

```python
# 最小配置包含：
{
    "app.name": "MultiAgent-Flow",
    "app.debug": True,
    "server.host": "localhost",
    "server.port": 8000,
    "agent.default_model": "openai"
}
```

## 最佳实践

### 1. 环境分离
- 为不同环境创建独立的配置文件
- 使用环境变量控制敏感信息
- 生产环境禁用调试模式

### 2. 配置验证
- 始终启用配置验证
- 为关键配置设置默认值
- 定期检查配置完整性

### 3. 安全考虑
- 敏感信息使用环境变量
- 不要在配置文件中硬编码密钥
- 使用配置模板和变量替换

### 4. 性能优化
- 合理使用配置缓存
- 避免频繁的配置重载
- 监控配置加载性能

### 5. 维护性
- 保持配置文件结构清晰
- 添加适当的注释和文档
- 使用版本控制管理配置变更

## 故障排除

### 常见问题

1. **配置文件不存在**
   - 系统会自动创建默认配置结构
   - 检查配置目录路径是否正确

2. **配置格式错误**
   - 检查YAML/JSON语法
   - 使用配置验证功能

3. **环境变量未生效**
   - 确认环境变量名称正确
   - 检查变量类型转换

4. **配置优先级问题**
   - 理解配置优先级顺序
   - 使用 `get_source()` 查看配置来源

5. **自动重载不工作**
   - 确认文件监控权限
   - 检查配置文件路径

### 调试技巧

```python
# 查看所有配置
config_manager = get_config_manager()
summary = config_manager.get_config_summary()
for key, info in summary.items():
    print(f"{key}: {info['value']} (来源: {info['source']})")

# 查看特定前缀的配置
server_configs = config_manager.get_all_with_prefix("server")
print("服务器配置:", server_configs)

# 重新加载配置
config_manager.reload()
```

通过这个完善的配置加载机制，MultiAgent-Flow 现在具备了强大的配置管理能力，支持多种使用场景和部署环境。