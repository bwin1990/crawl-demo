#!/usr/bin/env python3
"""
Web应用基础测试脚本
用于验证Web应用基本功能是否正常
"""

import sys
from pathlib import Path
import requests
import time
import json

# 设置路径
ROOT = Path(__file__).parent
SRC = ROOT / "src"
sys.path.insert(0, str(SRC))

def test_web_app_startup():
    """测试Web应用是否能正常启动"""
    print("🚀 测试Web应用启动...")
    
    try:
        # 导入检查
        from web_app.app import app
        from web_app.models.task import CrawlTask, TaskStatus
        from web_app.services.task_manager import TaskManager
        from web_app.services.crawler_service import CrawlerService
        print("✅ 所有模块导入成功")
        return True
    except Exception as e:
        print(f"❌ 模块导入失败: {e}")
        return False

def test_task_manager():
    """测试任务管理器基本功能"""
    print("📋 测试任务管理器...")
    
    try:
        from web_app.services.task_manager import TaskManager
        
        # 使用临时数据库
        import tempfile
        with tempfile.NamedTemporaryFile(suffix='.db', delete=False) as f:
            db_path = f.name
        
        task_manager = TaskManager(db_path=db_path, max_concurrent=1)
        
        try:
            # 创建测试任务
            task = task_manager.create_task(
                name="测试任务",
                urls=["https://www.aisixiang.com/data/165317.html"],
                depth=1,
                concurrency=1
            )
            
            assert task.name == "测试任务"
            assert len(task.urls) == 1
            print("✅ 任务管理器测试通过")
        
        finally:
            # 清理
            import os
            try:
                os.unlink(db_path)
            except:
                pass
            
        return True
    except Exception as e:
        print(f"❌ 任务管理器测试失败: {e}")
        return False

def test_crawler_service():
    """测试爬虫服务"""
    print("🕷️ 测试爬虫服务...")
    
    try:
        from web_app.services.crawler_service import CrawlerService
        
        service = CrawlerService()
        
        # 测试URL验证
        urls = [
            "https://www.aisixiang.com/data/165317.html",
            "https://invalid-url.com"
        ]
        
        result = service.validate_urls(urls)
        assert "valid_urls" in result
        assert "invalid_urls" in result
        assert len(result["valid_urls"]) == 1
        print("✅ 爬虫服务测试通过")
        return True
    except Exception as e:
        print(f"❌ 爬虫服务测试失败: {e}")
        return False

def test_config_manager():
    """测试配置管理器"""
    print("⚙️ 测试配置管理器...")
    
    try:
        from web_app.config import ConfigManager
        
        import tempfile
        with tempfile.NamedTemporaryFile(suffix='.json', delete=False) as f:
            config_file = f.name
        
        config_manager = ConfigManager(config_file)
        
        # 测试配置设置和获取
        config_manager.set_config('test_key', 'test_value')
        value = config_manager.get_config('test_key')
        assert value == 'test_value'
        
        print("✅ 配置管理器测试通过")
        
        # 清理
        import os
        try:
            os.unlink(config_file)
        except:
            pass
            
        return True
    except Exception as e:
        print(f"❌ 配置管理器测试失败: {e}")
        return False

def main():
    """主测试函数"""
    print("🧪 开始Web应用基础测试")
    print("=" * 50)
    
    tests = [
        test_web_app_startup,
        test_task_manager,
        test_crawler_service,
        test_config_manager
    ]
    
    passed = 0
    failed = 0
    
    for test in tests:
        try:
            if test():
                passed += 1
            else:
                failed += 1
        except Exception as e:
            print(f"❌ 测试异常: {e}")
            failed += 1
        print()
    
    print("=" * 50)
    print(f"📊 测试结果: {passed} 通过, {failed} 失败")
    
    if failed == 0:
        print("🎉 所有基础测试通过！Web应用可以正常使用。")
        print("\n🚀 启动Web应用:")
        print("python run_web_app.py")
        print("\n🌐 然后访问: http://localhost:8000")
        return True
    else:
        print("⚠️ 有测试失败，请检查依赖安装或配置。")
        return False

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)