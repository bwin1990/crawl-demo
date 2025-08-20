#!/usr/bin/env python3
"""
爬虫Web应用启动脚本
"""

import os
import sys
import logging
from pathlib import Path

# 设置项目根目录和路径
ROOT = Path(__file__).parent
SRC = ROOT / "src"
sys.path.insert(0, str(SRC))

# 设置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('web_app.log', encoding='utf-8'),
        logging.StreamHandler()
    ]
)

logger = logging.getLogger(__name__)

def main():
    try:
        # 导入应用
        from web_app.app import app, run_app
        
        # 配置参数
        host = os.getenv('WEB_APP_HOST', '0.0.0.0')
        port = int(os.getenv('WEB_APP_PORT', '8000'))
        
        logger.info(f"启动爬虫Web管理系统")
        logger.info(f"监听地址: http://{host}:{port}")
        logger.info(f"项目根目录: {ROOT}")
        
        # 启动应用
        run_app(host=host, port=port)
        
    except Exception as e:
        logger.error(f"启动应用失败: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()