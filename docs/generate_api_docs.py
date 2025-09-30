"""
自动生成 API 文档
使用 Sphinx 自动文档生成功能
"""

import os
import sys
from pathlib import Path
import subprocess
import shutil

# 添加项目根目录到 Python 路径
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

def setup_sphinx_autodoc():
    """设置 Sphinx 自动文档生成"""
    docs_dir = Path(__file__).parent
    source_dir = docs_dir / "source"
    
    # 确保源目录存在
    source_dir.mkdir(exist_ok=True)
    
    # 生成 API 文档结构
    api_docs = {
        "multiagent.rst": """
MultiAgent 包
=============

.. automodule:: multiagent
   :members:
   :undoc-members:
   :show-inheritance:

子模块
------

.. toctree::
   :maxdepth: 2

   multiagent.agents
   multiagent.models
   multiagent.tools
   multiagent.config
   multiagent.web
   multiagent.utils
""",
        
        "multiagent.agents.rst": """
智能体模块 (multiagent.agents)
==============================

.. automodule:: multiagent.agents
   :members:
   :undoc-members:
   :show-inheritance:

基础智能体
----------

.. automodule:: multiagent.agents.base_agent
   :members:
   :undoc-members:
   :show-inheritance:

中文智能体
----------

.. automodule:: multiagent.agents.chinese_agent
   :members:
   :undoc-members:
   :show-inheritance:

商务智能体
----------

.. automodule:: multiagent.agents.business_agent
   :members:
   :undoc-members:
   :show-inheritance:

客服智能体
----------

.. automodule:: multiagent.agents.customer_service_agent
   :members:
   :undoc-members:
   :show-inheritance:

教育智能体
----------

.. automodule:: multiagent.agents.education_agent
   :members:
   :undoc-members:
   :show-inheritance:
""",
        
        "multiagent.models.rst": """
模型模块 (multiagent.models)
============================

.. automodule:: multiagent.models
   :members:
   :undoc-members:
   :show-inheritance:

基础模型客户端
--------------

.. automodule:: multiagent.models.base_client
   :members:
   :undoc-members:
   :show-inheritance:

OpenAI 客户端
-------------

.. automodule:: multiagent.models.openai_client
   :members:
   :undoc-members:
   :show-inheritance:

千帆客户端
----------

.. automodule:: multiagent.models.qianfan_client
   :members:
   :undoc-members:
   :show-inheritance:

DeepSeek 客户端
---------------

.. automodule:: multiagent.models.deepseek_client
   :members:
   :undoc-members:
   :show-inheritance:

模型工厂
--------

.. automodule:: multiagent.models.factory
   :members:
   :undoc-members:
   :show-inheritance:

模型响应
--------

.. automodule:: multiagent.models.response
   :members:
   :undoc-members:
   :show-inheritance:

异常处理
--------

.. automodule:: multiagent.models.exceptions
   :members:
   :undoc-members:
   :show-inheritance:
""",
        
        "multiagent.tools.rst": """
工具模块 (multiagent.tools)
===========================

.. automodule:: multiagent.tools
   :members:
   :undoc-members:
   :show-inheritance:

基础工具
--------

.. automodule:: multiagent.tools.base
   :members:
   :undoc-members:
   :show-inheritance:

文本处理器
----------

.. automodule:: multiagent.tools.text_processor
   :members:
   :undoc-members:
   :show-inheritance:

情感分析器
----------

.. automodule:: multiagent.tools.sentiment_analyzer
   :members:
   :undoc-members:
   :show-inheritance:

知识库
------

.. automodule:: multiagent.tools.knowledge_base
   :members:
   :undoc-members:
   :show-inheritance:

HTTP 客户端
-----------

.. automodule:: multiagent.tools.http_client
   :members:
   :undoc-members:
   :show-inheritance:

工具执行器
----------

.. automodule:: multiagent.tools.executor
   :members:
   :undoc-members:
   :show-inheritance:

装饰器
------

.. automodule:: multiagent.tools.decorators
   :members:
   :undoc-members:
   :show-inheritance:
""",
        
        "multiagent.config.rst": """
配置模块 (multiagent.config)
============================

.. automodule:: multiagent.config
   :members:
   :undoc-members:
   :show-inheritance:

统一配置管理器
--------------

.. automodule:: multiagent.config.unified_config
   :members:
   :undoc-members:
   :show-inheritance:

智能体配置
----------

.. automodule:: multiagent.config.agent_config
   :members:
   :undoc-members:
   :show-inheritance:

模型配置
--------

.. automodule:: multiagent.config.model_config
   :members:
   :undoc-members:
   :show-inheritance:

工具配置
--------

.. automodule:: multiagent.config.tool_config
   :members:
   :undoc-members:
   :show-inheritance:

基础配置
--------

.. automodule:: multiagent.config.base_config
   :members:
   :undoc-members:
   :show-inheritance:

缓存配置
--------

.. automodule:: multiagent.config.cache_config
   :members:
   :undoc-members:
   :show-inheritance:

日志配置
--------

.. automodule:: multiagent.config.logging_config
   :members:
   :undoc-members:
   :show-inheritance:
""",
        
        "multiagent.web.rst": """
Web 模块 (multiagent.web)
=========================

.. automodule:: multiagent.web
   :members:
   :undoc-members:
   :show-inheritance:

FastAPI 应用
-------------

.. automodule:: multiagent.web.app
   :members:
   :undoc-members:
   :show-inheritance:

路由定义
--------

.. automodule:: multiagent.web.routes
   :members:
   :undoc-members:
   :show-inheritance:

数据模型
--------

.. automodule:: multiagent.web.models
   :members:
   :undoc-members:
   :show-inheritance:

认证模块
--------

.. automodule:: multiagent.web.auth
   :members:
   :undoc-members:
   :show-inheritance:
""",
        
        "multiagent.utils.rst": """
工具模块 (multiagent.utils)
===========================

.. automodule:: multiagent.utils
   :members:
   :undoc-members:
   :show-inheritance:

错误处理
--------

.. automodule:: multiagent.utils.error_handler
   :members:
   :undoc-members:
   :show-inheritance:

安全错误处理
------------

.. automodule:: multiagent.utils.secure_error_handler
   :members:
   :undoc-members:
   :show-inheritance:

改进的缓存
----------

.. automodule:: multiagent.utils.improved_cache
   :members:
   :undoc-members:
   :show-inheritance:

日志工具
--------

.. automodule:: multiagent.utils.logger
   :members:
   :undoc-members:
   :show-inheritance:

中文工具
--------

.. automodule:: multiagent.utils.chinese_utils
   :members:
   :undoc-members:
   :show-inheritance:

性能监控
--------

.. automodule:: multiagent.utils.performance
   :members:
   :undoc-members:
   :show-inheritance:

资源管理
--------

.. automodule:: multiagent.utils.resource_manager
   :members:
   :undoc-members:
   :show-inheritance:

追踪工具
--------

.. automodule:: multiagent.utils.trace
   :members:
   :undoc-members:
   :show-inheritance:
"""
    }
    
    # 写入 API 文档文件
    for filename, content in api_docs.items():
        file_path = source_dir / filename
        with open(file_path, 'w', encoding='utf-8') as f:
            f.write(content)
    
    print(f"✅ API 文档结构已生成到 {source_dir}")


def generate_usage_examples():
    """生成使用示例文档"""
    docs_dir = Path(__file__).parent
    source_dir = docs_dir / "source"
    
    examples_content = """
使用示例
========

快速开始
--------

基本智能体使用
~~~~~~~~~~~~~~

.. code-block:: python

    from multiagent.agents.chinese_agent import ChineseAgent
    from multiagent.config.agent_config import AgentConfig
    from multiagent.config.model_config import ModelConfig, ModelProvider
    
    # 创建模型配置
    model_config = ModelConfig(
        provider=ModelProvider.OPENAI,
        model_name="gpt-3.5-turbo",
        api_key="your-api-key",
        temperature=0.7,
        max_tokens=1000
    )
    
    # 创建智能体配置
    agent_config = AgentConfig(
        name="my_chinese_agent",
        type="chinese",
        description="我的中文智能体",
        model=model_config,
        tools=["text_processor", "sentiment_analyzer"]
    )
    
    # 创建并构建智能体
    agent = ChineseAgent(agent_config)
    await agent.build()
    
    # 处理消息
    result = await agent.process(
        message="请分析这段文本的情感倾向",
        context={"session_id": "user_123"}
    )
    
    print(result["response"])

Web API 使用
~~~~~~~~~~~~

.. code-block:: python

    import requests
    import asyncio
    import aiohttp
    
    # 启动 Web 服务
    from multiagent.web.app import create_app
    from multiagent.agents.chinese_agent import ChineseAgent
    
    # 创建智能体
    agents = {
        "chinese_agent": ChineseAgent(agent_config)
    }
    
    # 创建应用
    app = create_app(agents=agents, debug=True)
    
    # 使用 requests 进行同步调用
    response = requests.post(
        "http://localhost:8000/api/v1/chat/chinese_agent",
        json={
            "message": "你好，请介绍一下自己",
            "context": {"user_id": "123"},
            "config": {"temperature": 0.8}
        },
        headers={"Authorization": "Bearer your-token"}
    )
    
    print(response.json())
    
    # 使用 aiohttp 进行异步调用
    async def async_chat():
        async with aiohttp.ClientSession() as session:
            async with session.post(
                "http://localhost:8000/api/v1/chat/chinese_agent",
                json={
                    "message": "请分析这段文本",
                    "context": {"session_id": "abc123"}
                },
                headers={"Authorization": "Bearer your-token"}
            ) as response:
                result = await response.json()
                print(result)
    
    # 运行异步调用
    asyncio.run(async_chat())

配置管理
~~~~~~~~

.. code-block:: python

    from multiagent.config.unified_config import get_config_manager
    from multiagent.config.model_config import ModelConfig, ModelProvider
    
    # 获取配置管理器
    config_manager = get_config_manager()
    
    # 加载配置文件
    config_manager.load_config_file("configs/config.yaml")
    
    # 获取模型配置
    model_config = config_manager.get_config("models.openai", {})
    
    # 创建模型配置对象
    openai_config = ModelConfig(
        provider=ModelProvider.OPENAI,
        **model_config
    )
    
    # 环境变量覆盖
    config_manager.set_config("models.openai.api_key", "new-api-key")
    
    # 获取配置摘要
    summary = config_manager.get_config_summary()
    print(summary)

工具使用
~~~~~~~~

.. code-block:: python

    from multiagent.tools.text_processor import TextProcessor
    from multiagent.tools.sentiment_analyzer import SentimentAnalyzer
    from multiagent.tools.knowledge_base import KnowledgeBase
    
    # 文本处理
    processor = TextProcessor()
    
    # 中文分词
    words = processor.segment("我爱北京天安门")
    print(words)  # ['我', '爱', '北京', '天安门']
    
    # 关键词提取
    keywords = processor.extract_keywords("人工智能技术发展迅速", top_k=3)
    print(keywords)  # ['人工智能', '技术', '发展']
    
    # 情感分析
    analyzer = SentimentAnalyzer()
    result = await analyzer.analyze("这个产品很棒！")
    print(result)  # {'sentiment': 'positive', 'confidence': 0.95}
    
    # 知识库查询
    kb = KnowledgeBase("data/knowledge/faq.json")
    answer = await kb.search("如何退货")
    print(answer)  # "30天内可退货..."

模型客户端使用
~~~~~~~~~~~~~~

.. code-block:: python

    from multiagent.models import ModelFactory
    from multiagent.config.model_config import ModelConfig, ModelProvider
    
    # 创建 OpenAI 配置
    openai_config = ModelConfig(
        provider=ModelProvider.OPENAI,
        model_name="gpt-3.5-turbo",
        api_key="your-openai-key",
        temperature=0.7,
        max_tokens=1000
    )
    
    # 创建客户端
    client = ModelFactory.create_client(openai_config)
    
    # 同步聊天
    messages = [{"role": "user", "content": "Hello!"}]
    response = client.chat_sync(messages)
    print(response.content)
    
    # 异步聊天
    response = await client.chat(messages)
    print(response.content)
    
    # 流式聊天
    async for chunk in client.chat_stream(messages):
        print(chunk.content, end="")
    
    # 使用托管客户端
    async with ModelFactory.managed_client(openai_config) as client:
        response = await client.chat(messages)
        print(response.content)

错误处理
~~~~~~~~

.. code-block:: python

    from multiagent.models.exceptions import (
        ModelException, 
        RateLimitError, 
        AuthenticationError,
        NetworkError
    )
    from multiagent.utils.secure_error_handler import get_secure_error_handler
    
    # 模型异常处理
    try:
        response = await client.chat(messages)
    except RateLimitError as e:
        print(f"速率限制: {e.message}, 重试时间: {e.retry_after}秒")
    except AuthenticationError as e:
        print(f"认证失败: {e.message}")
    except NetworkError as e:
        print(f"网络错误: {e.message}, 状态码: {e.status_code}")
    except ModelException as e:
        print(f"模型错误: {e.message}, 错误码: {e.error_code}")
    
    # 安全错误处理
    error_handler = get_secure_error_handler()
    
    try:
        # 一些可能出错的操作
        result = await some_operation()
    except Exception as e:
        # 安全处理错误
        secure_error = error_handler.handle_error(e, {
            "user_id": "123",
            "operation": "some_operation"
        })
        
        # 记录错误但不暴露敏感信息
        print(f"操作失败: {secure_error.context.error_id}")

缓存使用
~~~~~~~~

.. code-block:: python

    from multiagent.utils.improved_cache import get_improved_cache_manager
    
    # 获取缓存管理器
    cache = get_improved_cache_manager()
    
    # 初始化缓存
    await cache.initialize()
    
    # 设置缓存
    await cache.set("key1", "value1", ttl=3600, priority=2)
    
    # 获取缓存
    value = await cache.get("key1")
    print(value)  # "value1"
    
    # 批量操作
    await cache.set_many({
        "key2": "value2",
        "key3": "value3"
    }, ttl=1800)
    
    values = await cache.get_many(["key1", "key2", "key3"])
    print(values)  # {"key1": "value1", "key2": "value2", "key3": "value3"}
    
    # 获取统计信息
    stats = await cache.get_stats()
    print(f"命中率: {stats.hit_rate:.2%}")
    print(f"内存使用: {stats.memory_usage} bytes")
    
    # 清理缓存
    await cache.cleanup()

性能监控
~~~~~~~~

.. code-block:: python

    from multiagent.utils.performance import PerformanceMonitor
    from multiagent.utils.trace import trace_async
    
    # 性能监控
    monitor = PerformanceMonitor()
    
    # 监控函数执行
    @monitor.monitor_function
    async def slow_function():
        await asyncio.sleep(1)
        return "result"
    
    result = await slow_function()
    
    # 获取性能报告
    report = monitor.get_performance_report()
    print(report)
    
    # 追踪装饰器
    @trace_async("custom_operation")
    async def traced_function(param1, param2):
        # 一些操作
        return param1 + param2
    
    result = await traced_function("hello", "world")

部署配置
~~~~~~~~

.. code-block:: python

    # 生产环境配置示例
    from multiagent.web.app import create_app
    from multiagent.agents.chinese_agent import ChineseAgent
    from multiagent.config.unified_config import get_config_manager
    import uvicorn
    
    # 加载生产配置
    config_manager = get_config_manager()
    config_manager.load_config_file("configs/environments/prod.yaml")
    
    # 创建智能体
    agents = {}
    agent_configs = config_manager.get_config("agents", {})
    
    for name, config in agent_configs.items():
        if config.get("type") == "chinese":
            agents[name] = ChineseAgent.from_config(config)
    
    # 创建应用
    app = create_app(
        agents=agents,
        app_name="MultiAgent Production API",
        debug=False,
        environment="production"
    )
    
    # 启动服务
    if __name__ == "__main__":
        uvicorn.run(
            app,
            host="0.0.0.0",
            port=8000,
            workers=4,
            access_log=True,
            log_config="configs/logging.yaml"
        )
"""
    
    # 写入示例文档
    examples_file = source_dir / "examples.rst"
    with open(examples_file, 'w', encoding='utf-8') as f:
        f.write(examples_content)
    
    print(f"✅ 使用示例已生成到 {examples_file}")


def generate_deployment_guide():
    """生成部署指南"""
    docs_dir = Path(__file__).parent
    source_dir = docs_dir / "source"
    
    deployment_content = """
部署指南
========

开发环境部署
------------

环境准备
~~~~~~~~

1. Python 环境要求：

.. code-block:: bash

    # 确保 Python 版本 >= 3.8
    python --version
    
    # 创建虚拟环境
    python -m venv multiagent_env
    
    # 激活虚拟环境
    # Linux/Mac:
    source multiagent_env/bin/activate
    # Windows:
    multiagent_env\\Scripts\\activate

2. 安装依赖：

.. code-block:: bash

    # 安装基础依赖
    pip install -r requirements.txt
    
    # 安装开发依赖
    pip install -e ".[dev]"
    
    # 安装百度相关依赖（可选）
    pip install -e ".[baidu]"

配置设置
~~~~~~~~

1. 复制环境配置：

.. code-block:: bash

    cp .env.example .env

2. 编辑 `.env` 文件，设置必要的环境变量：

.. code-block:: bash

    # OpenAI 配置
    OPENAI_API_KEY=your_openai_api_key
    OPENAI_BASE_URL=https://api.openai.com/v1
    
    # 百度千帆配置（可选）
    QIANFAN_ACCESS_KEY=your_qianfan_access_key
    QIANFAN_SECRET_KEY=your_qianfan_secret_key
    
    # DeepSeek 配置（可选）
    DEEPSEEK_API_KEY=your_deepseek_api_key
    
    # 日志级别
    LOG_LEVEL=INFO
    
    # 缓存配置
    CACHE_TYPE=memory
    CACHE_TTL=3600

3. 配置文件设置：

.. code-block:: yaml

    # configs/environments/dev.yaml
    models:
      openai:
        provider: "openai"
        model_name: "gpt-3.5-turbo"
        temperature: 0.7
        max_tokens: 1000
    
    agents:
      chinese_agent:
        type: "chinese"
        name: "中文智能体"
        description: "专门处理中文对话的智能体"
        model: "openai"
        tools:
          - "text_processor"
          - "sentiment_analyzer"
    
    web:
      host: "127.0.0.1"
      port: 8000
      debug: true
      cors:
        allow_origins:
          - "http://localhost:3000"
          - "http://127.0.0.1:3000"

运行服务
~~~~~~~~

1. 命令行方式：

.. code-block:: bash

    # 交互模式
    python scripts/run.py --mode interactive
    
    # Web 服务模式
    python scripts/run.py --mode web --port 8000
    
    # 批处理模式
    python scripts/run.py --mode batch --input data/input.json

2. 直接启动 Web 服务：

.. code-block:: bash

    # 使用 uvicorn 启动
    uvicorn multiagent.web.app:app --host 0.0.0.0 --port 8000 --reload
    
    # 使用 gunicorn 启动（生产环境）
    gunicorn multiagent.web.app:app -w 4 -k uvicorn.workers.UvicornWorker

生产环境部署
------------

Docker 部署
~~~~~~~~~~~

1. 构建 Docker 镜像：

.. code-block:: dockerfile

    # Dockerfile
    FROM python:3.9-slim
    
    WORKDIR /app
    
    # 安装系统依赖
    RUN apt-get update && apt-get install -y \\
        gcc \\
        g++ \\
        && rm -rf /var/lib/apt/lists/*
    
    # 复制依赖文件
    COPY requirements.txt .
    COPY pyproject.toml .
    
    # 安装 Python 依赖
    RUN pip install --no-cache-dir -r requirements.txt
    RUN pip install --no-cache-dir -e .
    
    # 复制应用代码
    COPY . .
    
    # 创建非 root 用户
    RUN useradd -m -u 1000 multiagent
    RUN chown -R multiagent:multiagent /app
    USER multiagent
    
    # 暴露端口
    EXPOSE 8000
    
    # 启动命令
    CMD ["uvicorn", "multiagent.web.app:app", "--host", "0.0.0.0", "--port", "8000"]

2. 构建和运行：

.. code-block:: bash

    # 构建镜像
    docker build -t multiagent-flow:latest .
    
    # 运行容器
    docker run -d \\
        --name multiagent-service \\
        -p 8000:8000 \\
        -e OPENAI_API_KEY=your_key \\
        -v $(pwd)/configs:/app/configs \\
        -v $(pwd)/data:/app/data \\
        -v $(pwd)/logs:/app/logs \\
        multiagent-flow:latest

Docker Compose 部署
~~~~~~~~~~~~~~~~~~~

.. code-block:: yaml

    # docker-compose.yml
    version: '3.8'
    
    services:
      multiagent:
        build: .
        ports:
          - "8000:8000"
        environment:
          - OPENAI_API_KEY=${OPENAI_API_KEY}
          - QIANFAN_ACCESS_KEY=${QIANFAN_ACCESS_KEY}
          - QIANFAN_SECRET_KEY=${QIANFAN_SECRET_KEY}
          - LOG_LEVEL=INFO
          - CACHE_TYPE=redis
          - REDIS_URL=redis://redis:6379
        volumes:
          - ./configs:/app/configs
          - ./data:/app/data
          - ./logs:/app/logs
        depends_on:
          - redis
        restart: unless-stopped
      
      redis:
        image: redis:7-alpine
        ports:
          - "6379:6379"
        volumes:
          - redis_data:/data
        restart: unless-stopped
      
      nginx:
        image: nginx:alpine
        ports:
          - "80:80"
          - "443:443"
        volumes:
          - ./nginx.conf:/etc/nginx/nginx.conf
          - ./ssl:/etc/nginx/ssl
        depends_on:
          - multiagent
        restart: unless-stopped
    
    volumes:
      redis_data:

Kubernetes 部署
~~~~~~~~~~~~~~~

.. code-block:: yaml

    # k8s-deployment.yaml
    apiVersion: apps/v1
    kind: Deployment
    metadata:
      name: multiagent-deployment
      labels:
        app: multiagent
    spec:
      replicas: 3
      selector:
        matchLabels:
          app: multiagent
      template:
        metadata:
          labels:
            app: multiagent
        spec:
          containers:
          - name: multiagent
            image: multiagent-flow:latest
            ports:
            - containerPort: 8000
            env:
            - name: OPENAI_API_KEY
              valueFrom:
                secretKeyRef:
                  name: multiagent-secrets
                  key: openai-api-key
            - name: LOG_LEVEL
              value: "INFO"
            - name: CACHE_TYPE
              value: "redis"
            - name: REDIS_URL
              value: "redis://redis-service:6379"
            volumeMounts:
            - name: config-volume
              mountPath: /app/configs
            - name: data-volume
              mountPath: /app/data
            resources:
              requests:
                memory: "512Mi"
                cpu: "250m"
              limits:
                memory: "1Gi"
                cpu: "500m"
          volumes:
          - name: config-volume
            configMap:
              name: multiagent-config
          - name: data-volume
            persistentVolumeClaim:
              claimName: multiagent-pvc
    
    ---
    apiVersion: v1
    kind: Service
    metadata:
      name: multiagent-service
    spec:
      selector:
        app: multiagent
      ports:
        - protocol: TCP
          port: 80
          targetPort: 8000
      type: LoadBalancer

监控和日志
~~~~~~~~~~

1. 日志配置：

.. code-block:: yaml

    # configs/logging.yaml
    version: 1
    disable_existing_loggers: false
    
    formatters:
      standard:
        format: '%(asctime)s [%(levelname)s] %(name)s: %(message)s'
      json:
        format: '{"timestamp": "%(asctime)s", "level": "%(levelname)s", "logger": "%(name)s", "message": "%(message)s"}'
    
    handlers:
      console:
        class: logging.StreamHandler
        level: INFO
        formatter: standard
        stream: ext://sys.stdout
      
      file:
        class: logging.handlers.RotatingFileHandler
        level: INFO
        formatter: json
        filename: logs/multiagent.log
        maxBytes: 10485760  # 10MB
        backupCount: 5
    
    loggers:
      multiagent:
        level: INFO
        handlers: [console, file]
        propagate: false
    
    root:
      level: INFO
      handlers: [console]

2. 健康检查：

.. code-block:: bash

    # 健康检查脚本
    #!/bin/bash
    
    # 检查服务状态
    curl -f http://localhost:8000/api/v1/health || exit 1
    
    # 检查智能体状态
    curl -f http://localhost:8000/api/v1/agents || exit 1

性能优化
~~~~~~~~

1. 生产环境配置：

.. code-block:: yaml

    # configs/environments/prod.yaml
    web:
      workers: 4
      max_requests: 1000
      max_requests_jitter: 100
      timeout: 30
      keepalive: 2
    
    cache:
      type: "redis"
      url: "redis://localhost:6379"
      max_connections: 20
      ttl: 3600
      max_memory: "1gb"
    
    models:
      openai:
        timeout: 30
        max_retries: 3
        retry_delay: 1
        connection_pool_size: 20

2. 负载均衡配置：

.. code-block:: nginx

    # nginx.conf
    upstream multiagent_backend {
        server 127.0.0.1:8000;
        server 127.0.0.1:8001;
        server 127.0.0.1:8002;
        server 127.0.0.1:8003;
    }
    
    server {
        listen 80;
        server_name your-domain.com;
        
        location / {
            proxy_pass http://multiagent_backend;
            proxy_set_header Host $host;
            proxy_set_header X-Real-IP $remote_addr;
            proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
            proxy_set_header X-Forwarded-Proto $scheme;
            
            # 超时设置
            proxy_connect_timeout 30s;
            proxy_send_timeout 30s;
            proxy_read_timeout 30s;
            
            # 缓存设置
            proxy_cache_bypass $http_upgrade;
        }
        
        # 健康检查
        location /health {
            access_log off;
            proxy_pass http://multiagent_backend/api/v1/health;
        }
    }

安全配置
~~~~~~~~

1. HTTPS 配置：

.. code-block:: nginx

    server {
        listen 443 ssl http2;
        server_name your-domain.com;
        
        ssl_certificate /etc/nginx/ssl/cert.pem;
        ssl_certificate_key /etc/nginx/ssl/key.pem;
        
        ssl_protocols TLSv1.2 TLSv1.3;
        ssl_ciphers ECDHE-RSA-AES256-GCM-SHA512:DHE-RSA-AES256-GCM-SHA512;
        ssl_prefer_server_ciphers off;
        
        # 安全头
        add_header Strict-Transport-Security "max-age=63072000" always;
        add_header X-Frame-Options DENY;
        add_header X-Content-Type-Options nosniff;
        add_header X-XSS-Protection "1; mode=block";
        
        location / {
            proxy_pass http://multiagent_backend;
            # ... 其他配置
        }
    }

2. 环境变量安全：

.. code-block:: bash

    # 使用 secrets 管理敏感信息
    kubectl create secret generic multiagent-secrets \\
        --from-literal=openai-api-key=your_openai_key \\
        --from-literal=qianfan-access-key=your_qianfan_key \\
        --from-literal=qianfan-secret-key=your_qianfan_secret

故障排除
--------

常见问题
~~~~~~~~

1. **模型客户端连接失败**

.. code-block:: bash

    # 检查网络连接
    curl -I https://api.openai.com/v1/models
    
    # 检查 API 密钥
    export OPENAI_API_KEY=your_key
    python -c "from multiagent.models import ModelFactory; print('API Key OK')"

2. **内存使用过高**

.. code-block:: bash

    # 监控内存使用
    docker stats multiagent-service
    
    # 调整缓存配置
    # 在配置文件中设置更小的缓存大小

3. **响应时间过长**

.. code-block:: bash

    # 检查模型响应时间
    curl -w "@curl-format.txt" -o /dev/null -s "http://localhost:8000/api/v1/health"
    
    # 启用性能监控
    # 在配置中启用 performance monitoring

日志分析
~~~~~~~~

.. code-block:: bash

    # 查看错误日志
    tail -f logs/multiagent.log | grep ERROR
    
    # 分析访问模式
    grep "POST /api/v1/chat" logs/access.log | wc -l
    
    # 监控响应时间
    grep "response_time" logs/multiagent.log | awk '{print $NF}' | sort -n
"""
    
    # 写入部署指南
    deployment_file = source_dir / "deployment.rst"
    with open(deployment_file, 'w', encoding='utf-8') as f:
        f.write(deployment_content)
    
    print(f"✅ 部署指南已生成到 {deployment_file}")


def build_documentation():
    """构建文档"""
    docs_dir = Path(__file__).parent
    build_dir = docs_dir / "_build"
    source_dir = docs_dir / "source"
    
    # 确保构建目录存在
    build_dir.mkdir(exist_ok=True)
    
    try:
        # 运行 Sphinx 构建
        cmd = [
            "sphinx-build",
            "-b", "html",
            "-d", str(build_dir / "doctrees"),
            str(source_dir),
            str(build_dir / "html")
        ]
        
        result = subprocess.run(cmd, capture_output=True, text=True, cwd=docs_dir)
        
        if result.returncode == 0:
            print(f"✅ 文档构建成功！")
            print(f"📖 HTML 文档位置: {build_dir / 'html' / 'index.html'}")
        else:
            print(f"❌ 文档构建失败:")
            print(result.stderr)
            
    except FileNotFoundError:
        print("❌ 未找到 sphinx-build 命令，请安装 Sphinx:")
        print("pip install sphinx sphinx-rtd-theme")


def main():
    """主函数"""
    print("🚀 开始生成 API 文档...")
    
    # 设置 Sphinx 自动文档
    setup_sphinx_autodoc()
    
    # 生成使用示例
    generate_usage_examples()
    
    # 生成部署指南
    generate_deployment_guide()
    
    # 构建文档
    build_documentation()
    
    print("✅ API 文档生成完成！")


if __name__ == "__main__":
    main()