"""
Web应用配置管理
"""

import os
import json
from pathlib import Path
from typing import Dict, Any, Optional
try:
    from pydantic_settings import BaseSettings
except ImportError:
    from pydantic import BaseSettings
from pydantic import Field

class AppConfig(BaseSettings):
    """应用配置"""
    
    # 服务器配置
    host: str = Field(default="0.0.0.0", env="WEB_APP_HOST")
    port: int = Field(default=8000, env="WEB_APP_PORT")
    
    # 任务管理配置
    max_concurrent_tasks: int = Field(default=3, env="MAX_CONCURRENT_TASKS")
    task_db_path: str = Field(default="tasks.db", env="TASK_DB_PATH")
    
    # 爬虫配置
    default_output_dir: str = Field(default="output/aisixiang", env="DEFAULT_OUTPUT_DIR")
    default_concurrency: int = Field(default=2, env="DEFAULT_CONCURRENCY")
    default_depth: int = Field(default=1, env="DEFAULT_DEPTH")
    max_depth: int = Field(default=5, env="MAX_DEPTH")
    max_concurrency: int = Field(default=10, env="MAX_CONCURRENCY")
    
    # WebSocket配置
    websocket_enabled: bool = Field(default=True, env="WEBSOCKET_ENABLED")
    
    # 日志配置
    log_level: str = Field(default="INFO", env="LOG_LEVEL")
    log_file: str = Field(default="web_app.log", env="LOG_FILE")
    
    class Config:
        env_file = ".env"
        case_sensitive = False

class ConfigManager:
    """配置管理器"""
    
    def __init__(self, config_file: str = "web_app_config.json"):
        self.config_file = Path(config_file)
        self.app_config = AppConfig()
        self.user_config = {}
        self.load_user_config()
    
    def load_user_config(self):
        """加载用户配置"""
        try:
            if self.config_file.exists():
                with open(self.config_file, 'r', encoding='utf-8') as f:
                    self.user_config = json.load(f)
        except Exception as e:
            print(f"加载配置文件失败: {e}")
            self.user_config = {}
    
    def save_user_config(self):
        """保存用户配置"""
        try:
            with open(self.config_file, 'w', encoding='utf-8') as f:
                json.dump(self.user_config, f, ensure_ascii=False, indent=2)
        except Exception as e:
            print(f"保存配置文件失败: {e}")
    
    def get_config(self, key: str, default: Any = None) -> Any:
        """获取配置值"""
        # 优先级：用户配置 > 环境变量 > 默认配置
        if key in self.user_config:
            return self.user_config[key]
        
        if hasattr(self.app_config, key):
            return getattr(self.app_config, key)
        
        return default
    
    def set_config(self, key: str, value: Any):
        """设置配置值"""
        self.user_config[key] = value
        self.save_user_config()
    
    def get_all_config(self) -> Dict[str, Any]:
        """获取所有配置"""
        config = self.app_config.dict()
        config.update(self.user_config)
        return config
    
    def update_config(self, config_dict: Dict[str, Any]):
        """批量更新配置"""
        self.user_config.update(config_dict)
        self.save_user_config()
    
    def reset_config(self):
        """重置配置到默认值"""
        self.user_config = {}
        self.save_user_config()
    
    def validate_task_config(self, config: Dict[str, Any]) -> Dict[str, Any]:
        """验证任务配置"""
        validated = {}
        
        # 验证深度
        depth = config.get('depth', self.get_config('default_depth'))
        validated['depth'] = max(1, min(depth, self.get_config('max_depth')))
        
        # 验证并发数
        concurrency = config.get('concurrency', self.get_config('default_concurrency'))
        validated['concurrency'] = max(1, min(concurrency, self.get_config('max_concurrency')))
        
        # 验证输出目录
        output_dir = config.get('output_dir') or self.get_config('default_output_dir')
        validated['output_dir'] = output_dir
        
        return validated

# 全局配置管理器实例
config_manager = ConfigManager()

def get_config() -> ConfigManager:
    """获取配置管理器实例"""
    return config_manager