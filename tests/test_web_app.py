"""
Web应用测试用例
"""

import pytest
import json
from fastapi.testclient import TestClient
from unittest.mock import Mock, patch
import tempfile
import os

from src.web_app.app import app
from src.web_app.models.task import CrawlTask, TaskStatus
from src.web_app.services.task_manager import TaskManager
from src.web_app.config import ConfigManager


@pytest.fixture
def client():
    """创建测试客户端"""
    return TestClient(app)


@pytest.fixture
def temp_db():
    """临时数据库"""
    with tempfile.NamedTemporaryFile(suffix='.db', delete=False) as f:
        db_path = f.name
    yield db_path
    try:
        os.unlink(db_path)
    except:
        pass


@pytest.fixture
def task_manager(temp_db):
    """任务管理器测试实例"""
    return TaskManager(db_path=temp_db, max_concurrent=1)


class TestWebApp:
    """Web应用测试"""

    def test_health_check(self, client):
        """测试健康检查接口"""
        response = client.get("/health")
        assert response.status_code == 200
        data = response.json()
        assert "status" in data
        assert data["status"] == "healthy"
        assert "timestamp" in data

    def test_root_page(self, client):
        """测试主页"""
        response = client.get("/")
        assert response.status_code == 200
        assert "text/html" in response.headers["content-type"]

    def test_static_files(self, client):
        """测试静态文件访问"""
        # 这个测试可能需要根据实际静态文件调整
        response = client.get("/static/js/app.js")
        # 静态文件可能不存在于测试环境，所以允许404
        assert response.status_code in [200, 404]


class TestTaskAPI:
    """任务API测试"""

    def test_create_task_valid_urls(self, client):
        """测试创建任务 - 有效URL"""
        task_data = {
            "name": "测试任务",
            "urls": [
                "https://www.aisixiang.com/data/165317.html",
                "https://www.aisixiang.com/thinktank/ZhengZhenduo.html"
            ],
            "depth": 1,
            "concurrency": 1
        }
        
        with patch('src.web_app.services.crawler_service.CrawlerService.validate_urls') as mock_validate:
            mock_validate.return_value = {
                'valid_urls': task_data['urls'],
                'invalid_urls': [],
                'is_valid': True
            }
            
            response = client.post("/api/v1/tasks/", json=task_data)
            assert response.status_code == 200
            data = response.json()
            assert "id" in data
            assert data["name"] == task_data["name"]

    def test_create_task_invalid_urls(self, client):
        """测试创建任务 - 无效URL"""
        task_data = {
            "name": "测试任务",
            "urls": ["https://invalid-url.com"],
            "depth": 1,
            "concurrency": 1
        }
        
        with patch('src.web_app.services.crawler_service.CrawlerService.validate_urls') as mock_validate:
            mock_validate.return_value = {
                'valid_urls': [],
                'invalid_urls': task_data['urls'],
                'is_valid': False
            }
            
            response = client.post("/api/v1/tasks/", json=task_data)
            assert response.status_code == 400

    def test_get_tasks(self, client):
        """测试获取任务列表"""
        response = client.get("/api/v1/tasks/")
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)

    def test_validate_urls(self, client):
        """测试URL验证"""
        urls = [
            "https://www.aisixiang.com/data/165317.html",
            "https://invalid-url.com"
        ]
        
        response = client.post("/api/v1/tasks/validate-urls", json=urls)
        assert response.status_code == 200
        data = response.json()
        assert "valid_urls" in data
        assert "invalid_urls" in data

    def test_get_tasks_stats(self, client):
        """测试任务统计"""
        response = client.get("/api/v1/tasks/stats/summary")
        assert response.status_code == 200
        data = response.json()
        assert "total" in data
        assert "pending" in data
        assert "running" in data
        assert "completed" in data
        assert "failed" in data


class TestTaskManager:
    """任务管理器测试"""

    def test_create_task(self, task_manager):
        """测试创建任务"""
        task = task_manager.create_task(
            name="测试任务",
            urls=["https://www.aisixiang.com/data/165317.html"],
            depth=1,
            concurrency=1
        )
        
        assert task.name == "测试任务"
        assert len(task.urls) == 1
        assert task.status == TaskStatus.PENDING

    def test_get_task(self, task_manager):
        """测试获取任务"""
        task = task_manager.create_task(
            name="测试任务",
            urls=["https://www.aisixiang.com/data/165317.html"]
        )
        
        retrieved_task = task_manager.get_task(task.id)
        assert retrieved_task is not None
        assert retrieved_task.id == task.id

    def test_update_task_status(self, task_manager):
        """测试更新任务状态"""
        task = task_manager.create_task(
            name="测试任务",
            urls=["https://www.aisixiang.com/data/165317.html"]
        )
        
        success = task_manager.update_task_status(task.id, TaskStatus.RUNNING)
        assert success
        
        updated_task = task_manager.get_task(task.id)
        assert updated_task.status == TaskStatus.RUNNING
        assert updated_task.started_at is not None

    def test_update_task_progress(self, task_manager):
        """测试更新任务进度"""
        task = task_manager.create_task(
            name="测试任务",
            urls=["https://www.aisixiang.com/data/165317.html"]
        )
        
        success = task_manager.update_task_progress(
            task.id, 
            processed=5, 
            successful=4, 
            failed=1
        )
        assert success
        
        updated_task = task_manager.get_task(task.id)
        assert updated_task.processed_urls == 5
        assert updated_task.successful_urls == 4
        assert updated_task.failed_urls == 1

    def test_add_task_log(self, task_manager):
        """测试添加任务日志"""
        task = task_manager.create_task(
            name="测试任务",
            urls=["https://www.aisixiang.com/data/165317.html"]
        )
        
        success = task_manager.add_task_log(task.id, "测试日志消息")
        assert success
        
        updated_task = task_manager.get_task(task.id)
        assert len(updated_task.logs) > 0
        assert "测试日志消息" in updated_task.logs[-1]

    def test_cancel_task(self, task_manager):
        """测试取消任务"""
        task = task_manager.create_task(
            name="测试任务",
            urls=["https://www.aisixiang.com/data/165317.html"]
        )
        
        success = task_manager.cancel_task(task.id)
        assert success
        
        updated_task = task_manager.get_task(task.id)
        assert updated_task.status == TaskStatus.CANCELLED

    def test_delete_task(self, task_manager):
        """测试删除任务"""
        task = task_manager.create_task(
            name="测试任务",
            urls=["https://www.aisixiang.com/data/165317.html"]
        )
        
        success = task_manager.delete_task(task.id)
        assert success
        
        deleted_task = task_manager.get_task(task.id)
        assert deleted_task is None


class TestConfigManager:
    """配置管理器测试"""

    def test_config_creation(self):
        """测试配置管理器创建"""
        with tempfile.NamedTemporaryFile(suffix='.json', delete=False) as f:
            config_file = f.name
        
        try:
            config_manager = ConfigManager(config_file)
            assert config_manager.app_config is not None
        finally:
            try:
                os.unlink(config_file)
            except:
                pass

    def test_get_default_config(self):
        """测试获取默认配置"""
        with tempfile.NamedTemporaryFile(suffix='.json', delete=False) as f:
            config_file = f.name
        
        try:
            config_manager = ConfigManager(config_file)
            host = config_manager.get_config('host')
            port = config_manager.get_config('port')
            
            assert host == '0.0.0.0'
            assert port == 8000
        finally:
            try:
                os.unlink(config_file)
            except:
                pass

    def test_set_and_get_config(self):
        """测试设置和获取配置"""
        with tempfile.NamedTemporaryFile(suffix='.json', delete=False) as f:
            config_file = f.name
        
        try:
            config_manager = ConfigManager(config_file)
            config_manager.set_config('test_key', 'test_value')
            
            value = config_manager.get_config('test_key')
            assert value == 'test_value'
        finally:
            try:
                os.unlink(config_file)
            except:
                pass

    def test_validate_task_config(self):
        """测试任务配置验证"""
        with tempfile.NamedTemporaryFile(suffix='.json', delete=False) as f:
            config_file = f.name
        
        try:
            config_manager = ConfigManager(config_file)
            
            # 测试有效配置
            valid_config = {
                'depth': 2,
                'concurrency': 3,
                'output_dir': '/tmp/test'
            }
            
            validated = config_manager.validate_task_config(valid_config)
            assert validated['depth'] == 2
            assert validated['concurrency'] == 3
            assert validated['output_dir'] == '/tmp/test'
            
            # 测试超出限制的配置
            invalid_config = {
                'depth': 100,  # 超过最大深度
                'concurrency': 100  # 超过最大并发
            }
            
            validated = config_manager.validate_task_config(invalid_config)
            assert validated['depth'] <= 5  # 应该被限制在最大值
            assert validated['concurrency'] <= 10  # 应该被限制在最大值
            
        finally:
            try:
                os.unlink(config_file)
            except:
                pass


class TestCrawlerService:
    """爬虫服务测试"""

    def test_validate_aisixiang_urls(self):
        """测试爱思想URL验证"""
        from src.web_app.services.crawler_service import CrawlerService
        
        service = CrawlerService()
        
        urls = [
            "https://www.aisixiang.com/data/165317.html",  # 有效的文章URL
            "https://www.aisixiang.com/thinktank/ZhengZhenduo.html",  # 有效的作者页URL
            "https://invalid-site.com/article.html",  # 无效URL
            "not-a-url"  # 无效格式
        ]
        
        result = service.validate_urls(urls)
        
        assert len(result['valid_urls']) == 2
        assert len(result['invalid_urls']) == 2
        assert not result['is_valid']

    def test_get_output_info_nonexistent_dir(self):
        """测试获取不存在目录的输出信息"""
        from src.web_app.services.crawler_service import CrawlerService
        
        service = CrawlerService()
        result = service.get_output_info('/nonexistent/directory')
        
        assert not result['exists']
        assert result['file_count'] == 0


if __name__ == "__main__":
    pytest.main([__file__, "-v"])