"""
配置管理增强测试
测试统一配置管理器的各种场景
"""

import pytest
import os
import tempfile
import yaml
import json
from pathlib import Path
from unittest.mock import patch, mock_open

from multiagent.config.unified_config import (
    UnifiedConfigManager,
    get_config_manager,
    ConfigurationError
)


@pytest.fixture
def temp_config_dir():
    """创建临时配置目录"""
    with tempfile.TemporaryDirectory() as temp_dir:
        yield Path(temp_dir)


@pytest.fixture
def sample_config_data():
    """示例配置数据"""
    return {
        "model": {
            "provider": "openai",
            "model_name": "gpt-3.5-turbo",
            "api_key": "test-key",
            "temperature": 0.7
        },
        "agent": {
            "name": "chinese_agent",
            "type": "chinese",
            "max_tokens": 1000
        },
        "web": {
            "host": "0.0.0.0",
            "port": 8000,
            "debug": False
        },
        "cache": {
            "enabled": True,
            "ttl": 3600,
            "max_size": 1000
        }
    }


class TestUnifiedConfigManager:
    """测试统一配置管理器"""
    
    def test_singleton_pattern(self):
        """测试单例模式"""
        manager1 = get_config_manager()
        manager2 = get_config_manager()
        
        assert manager1 is manager2
        assert isinstance(manager1, UnifiedConfigManager)
    
    def test_config_loading_yaml(self, temp_config_dir, sample_config_data):
        """测试 YAML 配置加载"""
        config_file = temp_config_dir / "config.yaml"
        
        with open(config_file, 'w', encoding='utf-8') as f:
            yaml.dump(sample_config_data, f, allow_unicode=True)
        
        manager = UnifiedConfigManager()
        config = manager.load_config(str(config_file))
        
        assert config["model"]["provider"] == "openai"
        assert config["agent"]["name"] == "chinese_agent"
        assert config["web"]["port"] == 8000
    
    def test_config_loading_json(self, temp_config_dir, sample_config_data):
        """测试 JSON 配置加载"""
        config_file = temp_config_dir / "config.json"
        
        with open(config_file, 'w', encoding='utf-8') as f:
            json.dump(sample_config_data, f, ensure_ascii=False, indent=2)
        
        manager = UnifiedConfigManager()
        config = manager.load_config(str(config_file))
        
        assert config["model"]["model_name"] == "gpt-3.5-turbo"
        assert config["cache"]["enabled"] is True
    
    def test_config_loading_nonexistent_file(self):
        """测试加载不存在的配置文件"""
        manager = UnifiedConfigManager()
        
        # 应该返回默认配置而不是抛出异常
        config = manager.load_config("nonexistent.yaml")
        
        assert isinstance(config, dict)
        assert "model" in config
        assert "agent" in config
    
    def test_config_loading_invalid_yaml(self, temp_config_dir):
        """测试加载无效的 YAML 文件"""
        config_file = temp_config_dir / "invalid.yaml"
        
        with open(config_file, 'w') as f:
            f.write("invalid: yaml: content: [")
        
        manager = UnifiedConfigManager()
        
        # 应该返回默认配置
        config = manager.load_config(str(config_file))
        assert isinstance(config, dict)
    
    def test_environment_variable_override(self, sample_config_data):
        """测试环境变量覆盖"""
        with patch.dict(os.environ, {
            'MULTIAGENT_MODEL_API_KEY': 'env-api-key',
            'MULTIAGENT_WEB_PORT': '9000',
            'MULTIAGENT_CACHE_ENABLED': 'false'
        }):
            manager = UnifiedConfigManager()
            
            # 模拟配置文件内容
            with patch('builtins.open', mock_open(read_data=yaml.dump(sample_config_data))):
                with patch('os.path.exists', return_value=True):
                    config = manager.load_config("test.yaml")
            
            # 环境变量应该覆盖配置文件
            assert config["model"]["api_key"] == "env-api-key"
            assert config["web"]["port"] == 9000
            assert config["cache"]["enabled"] is False
    
    def test_get_config_section(self, sample_config_data):
        """测试获取配置节"""
        manager = UnifiedConfigManager()
        manager._config = sample_config_data
        
        model_config = manager.get_config("model")
        assert model_config["provider"] == "openai"
        
        web_config = manager.get_config("web")
        assert web_config["port"] == 8000
        
        # 测试默认值
        nonexistent_config = manager.get_config("nonexistent", {"default": "value"})
        assert nonexistent_config == {"default": "value"}
    
    def test_get_config_nested_key(self, sample_config_data):
        """测试获取嵌套配置键"""
        manager = UnifiedConfigManager()
        manager._config = sample_config_data
        
        # 使用点号分隔的键
        provider = manager.get_config("model.provider")
        assert provider == "openai"
        
        port = manager.get_config("web.port")
        assert port == 8000
        
        # 不存在的嵌套键
        nonexistent = manager.get_config("model.nonexistent", "default")
        assert nonexistent == "default"
    
    def test_config_validation(self):
        """测试配置验证"""
        manager = UnifiedConfigManager()
        
        # 测试有效配置
        valid_config = {
            "model": {"provider": "openai", "api_key": "test"},
            "agent": {"name": "test_agent"}
        }
        
        assert manager._validate_config(valid_config) is True
        
        # 测试无效配置
        invalid_config = "not a dict"
        assert manager._validate_config(invalid_config) is False
    
    def test_config_summary(self, sample_config_data):
        """测试配置摘要"""
        manager = UnifiedConfigManager()
        manager._config = sample_config_data
        
        summary = manager.get_config_summary()
        
        assert isinstance(summary, dict)
        assert "sections" in summary
        assert "model" in summary["sections"]
        assert "agent" in summary["sections"]
        assert "web" in summary["sections"]
        assert "cache" in summary["sections"]
    
    def test_config_update(self, sample_config_data):
        """测试配置更新"""
        manager = UnifiedConfigManager()
        manager._config = sample_config_data.copy()
        
        # 更新单个值
        manager.update_config("model.temperature", 0.9)
        assert manager.get_config("model.temperature") == 0.9
        
        # 更新整个节
        new_web_config = {"host": "127.0.0.1", "port": 9000, "debug": True}
        manager.update_config("web", new_web_config)
        assert manager.get_config("web") == new_web_config
    
    def test_config_reload(self, temp_config_dir, sample_config_data):
        """测试配置重新加载"""
        config_file = temp_config_dir / "config.yaml"
        
        # 创建初始配置
        with open(config_file, 'w', encoding='utf-8') as f:
            yaml.dump(sample_config_data, f, allow_unicode=True)
        
        manager = UnifiedConfigManager()
        config1 = manager.load_config(str(config_file))
        
        # 修改配置文件
        sample_config_data["web"]["port"] = 9000
        with open(config_file, 'w', encoding='utf-8') as f:
            yaml.dump(sample_config_data, f, allow_unicode=True)
        
        # 重新加载
        config2 = manager.load_config(str(config_file), force_reload=True)
        
        assert config1["web"]["port"] == 8000
        assert config2["web"]["port"] == 9000


class TestConfigurationError:
    """测试配置错误"""
    
    def test_configuration_error_creation(self):
        """测试配置错误创建"""
        error = ConfigurationError("Test error")
        
        assert str(error) == "Test error"
        assert error.args[0] == "Test error"
    
    def test_configuration_error_with_details(self):
        """测试带详情的配置错误"""
        details = {"file": "config.yaml", "line": 10}
        error = ConfigurationError("Parse error", details=details)
        
        assert "Parse error" in str(error)
        assert hasattr(error, 'details')


class TestEnvironmentSpecificConfig:
    """测试环境特定配置"""
    
    def test_development_config(self, temp_config_dir):
        """测试开发环境配置"""
        dev_config = {
            "web": {"debug": True, "port": 8000},
            "logging": {"level": "DEBUG"}
        }
        
        config_file = temp_config_dir / "development.yaml"
        with open(config_file, 'w', encoding='utf-8') as f:
            yaml.dump(dev_config, f, allow_unicode=True)
        
        with patch.dict(os.environ, {'ENVIRONMENT': 'development'}):
            manager = UnifiedConfigManager()
            config = manager.load_config(str(config_file))
            
            assert config["web"]["debug"] is True
            assert config["logging"]["level"] == "DEBUG"
    
    def test_production_config(self, temp_config_dir):
        """测试生产环境配置"""
        prod_config = {
            "web": {"debug": False, "port": 80},
            "logging": {"level": "INFO"},
            "security": {"strict_mode": True}
        }
        
        config_file = temp_config_dir / "production.yaml"
        with open(config_file, 'w', encoding='utf-8') as f:
            yaml.dump(prod_config, f, allow_unicode=True)
        
        with patch.dict(os.environ, {'ENVIRONMENT': 'production'}):
            manager = UnifiedConfigManager()
            config = manager.load_config(str(config_file))
            
            assert config["web"]["debug"] is False
            assert config["security"]["strict_mode"] is True


class TestConfigMerging:
    """测试配置合并"""
    
    def test_config_merge_simple(self):
        """测试简单配置合并"""
        manager = UnifiedConfigManager()
        
        base_config = {
            "model": {"provider": "openai", "temperature": 0.7},
            "web": {"port": 8000}
        }
        
        override_config = {
            "model": {"temperature": 0.9},
            "cache": {"enabled": True}
        }
        
        merged = manager._merge_configs(base_config, override_config)
        
        assert merged["model"]["provider"] == "openai"  # 保留
        assert merged["model"]["temperature"] == 0.9    # 覆盖
        assert merged["web"]["port"] == 8000            # 保留
        assert merged["cache"]["enabled"] is True       # 新增
    
    def test_config_merge_nested(self):
        """测试嵌套配置合并"""
        manager = UnifiedConfigManager()
        
        base_config = {
            "database": {
                "host": "localhost",
                "port": 5432,
                "credentials": {
                    "username": "user",
                    "password": "pass"
                }
            }
        }
        
        override_config = {
            "database": {
                "port": 3306,
                "credentials": {
                    "password": "newpass"
                }
            }
        }
        
        merged = manager._merge_configs(base_config, override_config)
        
        assert merged["database"]["host"] == "localhost"
        assert merged["database"]["port"] == 3306
        assert merged["database"]["credentials"]["username"] == "user"
        assert merged["database"]["credentials"]["password"] == "newpass"


@pytest.mark.integration
class TestConfigIntegration:
    """配置集成测试"""
    
    def test_full_config_workflow(self, temp_config_dir):
        """测试完整配置工作流"""
        # 创建基础配置
        base_config = {
            "model": {
                "provider": "openai",
                "model_name": "gpt-3.5-turbo",
                "temperature": 0.7
            },
            "agent": {
                "name": "test_agent",
                "max_tokens": 1000
            }
        }
        
        config_file = temp_config_dir / "config.yaml"
        with open(config_file, 'w', encoding='utf-8') as f:
            yaml.dump(base_config, f, allow_unicode=True)
        
        # 设置环境变量
        with patch.dict(os.environ, {
            'MULTIAGENT_MODEL_API_KEY': 'secret-key',
            'MULTIAGENT_AGENT_MAX_TOKENS': '2000'
        }):
            manager = get_config_manager()
            config = manager.load_config(str(config_file))
            
            # 验证配置加载和环境变量覆盖
            assert config["model"]["provider"] == "openai"
            assert config["model"]["api_key"] == "secret-key"
            assert config["agent"]["max_tokens"] == 2000
            
            # 测试配置获取
            model_config = manager.get_config("model")
            assert model_config["api_key"] == "secret-key"
            
            # 测试配置更新
            manager.update_config("model.temperature", 0.9)
            assert manager.get_config("model.temperature") == 0.9
            
            # 测试配置摘要
            summary = manager.get_config_summary()
            assert "model" in summary["sections"]
            assert "agent" in summary["sections"]