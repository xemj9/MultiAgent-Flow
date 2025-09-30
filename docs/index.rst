MultiAgent-Flow 文档
===================

欢迎使用 MultiAgent-Flow，一个强大的多智能体流程框架。

.. toctree::
   :maxdepth: 2
   :caption: 目录:

   installation
   quickstart
   api/index
   examples/index
   tutorials/index
   development
   changelog

概述
----

MultiAgent-Flow 是一个专为中文环境优化的多智能体系统框架，提供了：

* **智能体管理**: 支持多种类型的智能体，包括中文智能体、业务智能体和客服智能体
* **工具集成**: 丰富的工具库，包括文本处理、情感分析、知识库和HTTP客户端
* **配置管理**: 灵活的配置系统，支持YAML格式的配置文件
* **性能优化**: 针对中文处理进行了特别优化
* **扩展性**: 易于扩展和自定义的架构设计

主要特性
--------

智能体类型
~~~~~~~~~~

* **ChineseAgent**: 专门针对中文文本处理优化的智能体
* **BusinessAgent**: 面向业务分析和数据处理的智能体
* **CustomerServiceAgent**: 专门用于客户服务场景的智能体
* **EducationAgent**: 面向教育场景的智能体

工具库
~~~~~~

* **TextProcessor**: 中文文本处理工具，支持分词、词性标注、关键词提取
* **SentimentAnalyzer**: 情感分析工具，支持中文情感识别
* **KnowledgeBase**: 知识库工具，支持FAQ和政策文档检索
* **HTTPClient**: HTTP客户端工具，支持API调用和数据获取

配置系统
~~~~~~~~

* **Settings**: 全局配置管理
* **AgentConfig**: 智能体配置
* **ToolConfig**: 工具配置
* **ModelConfig**: 模型配置

快速开始
--------

安装
~~~~

.. code-block:: bash

   pip install -r requirements.txt

基本使用
~~~~~~~~

.. code-block:: python

   from multiagent.agents.chinese_agent import ChineseAgent
   from multiagent.config.settings import Settings
   
   # 初始化配置
   settings = Settings()
   
   # 创建中文智能体
   agent = ChineseAgent(settings.get_agent_config("chinese_agent"))
   
   # 处理文本
   result = agent.process("这是一个测试文本")
   print(result)

API 参考
--------

.. toctree::
   :maxdepth: 2
   :caption: API 文档:

   api/agents
   api/tools
   api/config
   api/utils

示例
----

.. toctree::
   :maxdepth: 2
   :caption: 示例:

   examples/basic_usage
   examples/business_analysis
   examples/customer_service
   examples/education

开发指南
--------

.. toctree::
   :maxdepth: 2
   :caption: 开发:

   development/setup
   development/testing
   development/contributing
   development/architecture

索引和表格
----------

* :ref:`genindex`
* :ref:`modindex`
* :ref:`search`