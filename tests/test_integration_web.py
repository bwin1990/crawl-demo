"""
Web应用集成测试
"""

import pytest
import asyncio
import json
from unittest.mock import Mock, patch
from fastapi.testclient import TestClient
import tempfile
import os

from src.web_app.app import app
from src.web_app.models.task import TaskStatus


class TestWebAppIntegration:
    """Web应用集成测试"""

    @pytest.fixture
    def client(self):
        """测试客户端"""
        return TestClient(app)

    def test_full_task_lifecycle(self, client):
        """测试完整任务生命周期"""
        # 1. 创建任务
        task_data = {
            "name": "集成测试任务",
            "urls": ["https://www.aisixiang.com/data/165317.html"],
            "depth": 1,
            "concurrency": 1,
            "output_dir": None
        }
        
        with patch('src.web_app.services.crawler_service.CrawlerService.validate_urls') as mock_validate:
            mock_validate.return_value = {
                'valid_urls': task_data['urls'],
                'invalid_urls': [],
                'is_valid': True
            }
            
            # 创建任务
            response = client.post("/api/v1/tasks/", json=task_data)
            assert response.status_code == 200
            task = response.json()
            task_id = task["id"]
        
        # 2. 获取任务详情
        response = client.get(f"/api/v1/tasks/{task_id}")
        assert response.status_code == 200
        task_detail = response.json()
        assert task_detail["name"] == task_data["name"]
        
        # 3. 检查任务在列表中
        response = client.get("/api/v1/tasks/")
        assert response.status_code == 200
        tasks_list = response.json()
        task_ids = [t["id"] for t in tasks_list]
        assert task_id in task_ids
        
        # 4. 获取任务日志
        response = client.get(f"/api/v1/tasks/{task_id}/logs")
        assert response.status_code == 200
        
        # 5. 取消任务
        response = client.post(f"/api/v1/tasks/{task_id}/cancel")
        assert response.status_code == 200
        
        # 6. 验证任务状态已更新
        response = client.get(f"/api/v1/tasks/{task_id}")
        assert response.status_code == 200
        updated_task = response.json()
        assert updated_task["status"] == TaskStatus.CANCELLED.value
        
        # 7. 删除任务
        response = client.delete(f"/api/v1/tasks/{task_id}")
        assert response.status_code == 200
        
        # 8. 验证任务已删除
        response = client.get(f"/api/v1/tasks/{task_id}")
        assert response.status_code == 404

    def test_batch_url_validation(self, client):
        """测试批量URL验证"""
        urls = [
            "https://www.aisixiang.com/data/165317.html",  # 有效
            "https://www.aisixiang.com/thinktank/author.html",  # 有效
            "https://invalid-domain.com/page.html",  # 无效
            "not-a-url"  # 无效格式
        ]
        
        response = client.post("/api/v1/tasks/validate-urls", json=urls)
        assert response.status_code == 200
        result = response.json()
        
        assert "valid_urls" in result
        assert "invalid_urls" in result
        assert len(result["valid_urls"]) == 2
        assert len(result["invalid_urls"]) == 2

    def test_task_creation_validation(self, client):
        """测试任务创建时的验证"""
        # 测试深度超限
        task_data = {
            "name": "测试任务",
            "urls": ["https://www.aisixiang.com/data/165317.html"],
            "depth": 100,  # 超过最大值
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
            # 深度应该被限制在合理范围内

    def test_config_api_integration(self, client):
        """测试配置API集成"""
        # 获取所有配置
        response = client.get("/api/v1/config/")
        assert response.status_code == 200
        config_data = response.json()
        assert "config" in config_data
        
        # 获取特定配置
        response = client.get("/api/v1/config/host")
        assert response.status_code == 200
        host_config = response.json()
        assert host_config["key"] == "host"
        
        # 设置配置
        response = client.put("/api/v1/config/test_key", json="test_value")
        assert response.status_code == 200
        
        # 验证配置已设置
        response = client.get("/api/v1/config/test_key")
        assert response.status_code == 200
        assert response.json()["value"] == "test_value"

    def test_stats_api(self, client):
        """测试统计API"""
        response = client.get("/api/v1/tasks/stats/summary")
        assert response.status_code == 200
        stats = response.json()
        
        required_fields = ["total", "pending", "running", "completed", "failed", "cancelled"]
        for field in required_fields:
            assert field in stats
            assert isinstance(stats[field], int)
            assert stats[field] >= 0

    def test_error_handling(self, client):
        """测试错误处理"""
        # 测试获取不存在的任务
        response = client.get("/api/v1/tasks/nonexistent-id")
        assert response.status_code == 404
        
        # 测试无效的任务数据
        invalid_task_data = {
            "name": "",  # 空名称
            "urls": [],  # 空URL列表
        }
        
        response = client.post("/api/v1/tasks/", json=invalid_task_data)
        assert response.status_code == 422  # 验证错误

    def test_concurrent_task_creation(self, client):
        """测试并发任务创建"""
        import threading
        import time
        
        results = []
        
        def create_task(task_name):
            task_data = {
                "name": task_name,
                "urls": [f"https://www.aisixiang.com/data/16531{len(task_name)}.html"],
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
                results.append(response.status_code)
        
        # 创建多个线程同时创建任务
        threads = []
        for i in range(5):
            thread = threading.Thread(target=create_task, args=[f"并发测试任务{i}"])
            threads.append(thread)
        
        # 启动所有线程
        for thread in threads:
            thread.start()
        
        # 等待所有线程完成
        for thread in threads:
            thread.join(timeout=10)
        
        # 验证所有任务都创建成功
        assert len(results) == 5
        assert all(status == 200 for status in results)


class TestWebSocketIntegration:
    """WebSocket集成测试"""

    def test_websocket_connection(self):
        """测试WebSocket连接"""
        with TestClient(app) as client:
            with client.websocket_connect("/ws") as websocket:
                # 应该能够接收到初始数据
                data = websocket.receive_text()
                message = json.loads(data)
                assert "type" in message
                assert message["type"] == "tasks_update"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])