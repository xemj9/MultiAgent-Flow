"""
配置加载机制测试

测试智能配置加载、验证、热重载等功能。
"""

import pytest
import tempfile
import os
import yaml
import json
from pathlib import Path
from unittest.mock import patch, MagicMock

from multiagent.config import (
    load_config,
    load_agent_config,
    load_model_config,
    load_tool_config,
    ConfigurationError,
    get_config_manager,
    init_config_manager
)


class TestConfigLoading:
    """配置加载测试类"""
    
    def setup_method(self):
        """测试前准备"""
        self.temp_dir = tempfile.mkdtemp()
        self.config_dir = Path(self.temp_dir) / "configs"
        self.config_dir.mkdir(parents=True, exist_ok=True)
    
    def teardown_method(self):
        """测试后清理"""
        import shutil
        shutil.rmtree(self.temp_dir, ignore_errors=True)
    
    def create_test_config_files(self):
        """创建测试配置文件"""
        # 创建环境配置
        env_dir = self.config_dir / "environments"
        env_dir.mkdir(exist_ok=True)
        
        dev_config = {
            "app": {
                "name": "TestApp",
                "debug": True,
                "log_level": "DEBUG"
            },
            "server": {
                "host": "localhost",
                "port": 8080
            }
        }
        
        with open(env_dir / "development.yaml", 'w') as f:
            yaml.dump(dev_config, f)
        
        # 创建智能体配置
        agents_dir = self.config_dir / "agents"
        agents_dir.mkdir(exist_ok=True)
        
        agent_config = {
            "agent": {
                "name": "test_agent",
                "description": "测试智能体",
                "model_provider": "openai",
                "model_name": "gpt-3.5-turbo"
            }
        }
        
        with open(agents_dir / "test_agent.yaml", 'w') as f:
            yaml.dump(agent_config, f)
    
    def test_basic_config_loading(self):
        """测试基础配置加载"""
        self.create_test_config_files()
        
        # 测试基础加载
        settings = load_config(str(self.config_dir))
        assert settings is not None
        
        # 验证配置管理器已初始化
        config_manager = get_config_manager()
        assert config_manager is not None
    
    def test_environment_specific_loading(self):
        """测试环境特定配置加载"""
        self.create_test_config_files()
        
        # 测试开发环境配置
        with patch.dict(os.environ, {"ENVIRONMENT": "development"}):
            settings = load_config(str(self.config_dir))
            config_manager = get_config_manager()
            
            assert config_manager.get("app.name") == "TestApp"
            assert config_manager.get("app.debug") is True
            assert config_manager.get("server.port") == 8080
    
    def test_config_validation(self):
        """测试配置验证"""
        # 创建不完整的配置
        env_dir = self.config_dir / "environments"
        env_dir.mkdir(exist_ok=True)
        
        incomplete_config = {
            "app": {
                "name": "TestApp"
                # 缺少其他必需配置
            }
        }
        
        with open(env_dir / "development.yaml", 'w') as f:
            yaml.dump(incomplete_config, f)
        
        # 测试配置验证和默认值设置
        settings = load_config(str(self.config_dir), validate_config=True)
        config_manager = get_config_manager()
        
        # 验证默认值已设置
        assert config_manager.get("server.host") == "localhost"
        assert config_manager.get("server.port") == 8000
    
    def test_config_loading_with_errors(self):
        """测试配置加载错误处理"""
        # 测试不存在的配置目录
        non_existent_dir = str(Path(self.temp_dir) / "non_existent")
        settings = load_config(non_existent_dir)
        
        # 应该创建默认配置结构
        assert Path(non_existent_dir).exists()
        assert (Path(non_existent_dir) / "environments").exists()
    
    def test_minimal_config_fallback(self):
        """测试最小配置回退机制"""
        # 创建损坏的配置文件
        env_dir = self.config_dir / "environments"
        env_dir.mkdir(exist_ok=True)
        
        with open(env_dir / "development.yaml", 'w') as f:
            f.write("invalid: yaml: content: [")
        
        # 测试回退到最小配置
        settings = load_config(str(self.config_dir))
        config_manager = get_config_manager()
        
        # 验证最小配置已加载
        assert config_manager.get("app.name") == "MultiAgent-Flow"
        assert config_manager.get("server.host") == "localhost"
    
    def test_agent_config_loading(self):
        """测试智能体配置加载"""
        self.create_test_config_files()
        
        # 测试智能体配置加载
        agent_config = load_agent_config("test_agent", str(self.config_dir))
        assert agent_config is not None
        assert agent_config.name == "test_agent"
    
    def test_model_config_loading(self):
        """测试模型配置加载"""
        # 创建模型配置
        models_dir = self.config_dir / "models"
        models_dir.mkdir(exist_ok=True)
        
        model_config = {
            "model": {
                "name": "test_model",
                "provider": "openai",
                "model_name": "gpt-3.5-turbo"
            }
        }
        
        with open(models_dir / "test_model.yaml", 'w') as f:
            yaml.dump(model_config, f)
        
        # 测试模型配置加载
        model_cfg = load_model_config("test_model", str(self.config_dir))
        assert model_cfg is not None
        assert model_cfg.name == "test_model"
    
    def test_tool_config_loading(self):
        """测试工具配置加载"""
        # 创建工具配置
        tools_dir = self.config_dir / "tools"
        tools_dir.mkdir(exist_ok=True)
        
        tool_config = {
            "tool": {
                "name": "test_tool",
                "description": "测试工具",
                "enabled": True
            }
        }
        
        with open(tools_dir / "test_tool.yaml", 'w') as f:
            yaml.dump(tool_config, f)
        
        # 测试工具配置加载
        tool_cfg = load_tool_config("test_tool", str(self.config_dir))
        assert tool_cfg is not None
        assert tool_cfg.name == "test_tool"
    
    @patch('multiagent.config.Observer')
    def test_auto_reload_setup(self, mock_observer):
        """测试配置自动重载设置"""
        self.create_test_config_files()
        
        # 测试启用自动重载
        settings = load_config(str(self.config_dir), auto_reload=True)
        
        # 验证文件监控已设置
        mock_observer.assert_called_once()
    
    def test_environment_variable_override(self):
        """测试环境变量覆盖配置"""
        self.create_test_config_files()
        
        # 设置环境变量
        with patch.dict(os.environ, {
            "DEBUG": "false",
            "PORT": "9000",
            "HOST": "0.0.0.0"
        }):
            settings = load_config(str(self.config_dir))
            config_manager = get_config_manager()
            
            # 验证环境变量覆盖了配置文件
            assert config_manager.get("app.debug") is False
            assert config_manager.get("server.port") == 9000
            assert config_manager.get("server.host") == "0.0.0.0"
    
    def test_config_priority(self):
        """测试配置优先级"""
        self.create_test_config_files()
        
        # 设置环境变量（最高优先级）
        with patch.dict(os.environ, {"PORT": "9999"}):
            settings = load_config(str(self.config_dir))
            config_manager = get_config_manager()
            
            # 环境变量应该覆盖配置文件
            assert config_manager.get("server.port") == 9999
            
            # 运行时设置（最高优先级）
            config_manager.set("server.port", 7777)
            assert config_manager.get("server.port") == 7777


if __name__ == "__main__":
    # 运行测试
    pytest.main([__file__, "-v"])