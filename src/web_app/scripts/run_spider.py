#!/usr/bin/env python3
"""
Web应用专用的爬虫启动脚本
用于在后台任务中执行爬虫
"""

import os
import sys
import json
import argparse
from pathlib import Path

# 设置项目根目录
ROOT = Path(__file__).parent.parent.parent.parent
SRC = ROOT / "src"
sys.path.insert(0, str(SRC))

# 设置环境
os.environ.setdefault("SCRAPY_SETTINGS_MODULE", "aisixiang_crawler.settings")

from scrapy.crawler import CrawlerProcess
from scrapy.utils.project import get_project_settings
from aisixiang_crawler.spiders.aisixiang_spider import AisixiangSpider


def main():
    parser = argparse.ArgumentParser(description="Web应用爬虫任务执行器")
    parser.add_argument("--task-file", required=True, help="任务配置文件路径")
    args = parser.parse_args()
    
    # 读取任务配置
    with open(args.task_file, 'r', encoding='utf-8') as f:
        task_config = json.load(f)
    
    # 获取Scrapy设置
    settings = get_project_settings()
    
    # 应用任务配置
    if task_config.get('output_dir'):
        settings.set('AISIXIANG_OUTPUT_DIR', task_config['output_dir'])
    
    settings.set('CONCURRENT_REQUESTS', task_config.get('concurrency', 1))
    settings.set('DOWNLOAD_DELAY', 2.0 / task_config.get('concurrency', 1))
    settings.set('LOG_LEVEL', 'INFO')
    
    # 创建爬虫进程
    process = CrawlerProcess(settings)
    
    # 启动爬虫
    process.crawl(
        AisixiangSpider,
        start_urls=",".join(task_config['urls']),
        allowed_depth=task_config.get('depth', 1),
        concurrency=task_config.get('concurrency', 1)
    )
    
    try:
        process.start()
        print("爬虫执行完成")
    except Exception as e:
        print(f"爬虫执行失败: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()