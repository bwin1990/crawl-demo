import pytest
import os
import sys
import tempfile
from pathlib import Path
from unittest.mock import Mock

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
	sys.path.insert(0, str(SRC))

os.environ.setdefault("SCRAPY_SETTINGS_MODULE", "aisixiang_crawler.settings")


@pytest.fixture
def project_root():
    """Get the project root directory."""
    return ROOT


@pytest.fixture
def sample_html_content():
    """Sample HTML content for testing."""
    return """
    <html>
        <head>
            <title>Test Page</title>
        </head>
        <body>
            <div class="content">
                <h1>Test Article Title</h1>
                <p>This is a test paragraph.</p>
                <a href="/data/123456.html">Article Link</a>
                <a href="/thinktank/author.html">Author Link</a>
            </div>
        </body>
    </html>
    """


@pytest.fixture
def temp_output_dir():
    """临时输出目录"""
    with tempfile.TemporaryDirectory() as temp_dir:
        yield temp_dir


@pytest.fixture
def mock_websocket_manager():
    """模拟WebSocket管理器"""
    manager = Mock()
    manager.broadcast = Mock()
    return manager


@pytest.fixture
def sample_task_data():
    """示例任务数据"""
    return {
        "name": "测试任务",
        "urls": [
            "https://www.aisixiang.com/data/165317.html",
            "https://www.aisixiang.com/thinktank/ZhengZhenduo.html"
        ],
        "depth": 1,
        "concurrency": 2,
        "output_dir": None,
        "config": {}
    }

