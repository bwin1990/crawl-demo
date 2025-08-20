"""
爬虫服务
负责集成现有的Scrapy爬虫到任务系统中
"""

import os
import sys
import subprocess
import tempfile
import json
from typing import Dict, Any, List
import logging
from pathlib import Path

from ..models.task import CrawlTask, TaskStatus

class CrawlerService:
    """爬虫服务类"""
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self.project_root = Path(__file__).parent.parent.parent.parent
        
    def run_crawler(self, task: CrawlTask) -> Dict[str, Any]:
        """执行爬虫任务"""
        try:
            # 创建临时任务配置文件
            task_config = {
                'task_id': task.id,
                'name': task.name,
                'urls': task.urls,
                'depth': task.depth,
                'concurrency': task.concurrency,
                'output_dir': task.output_dir
            }
            
            # 写入临时文件
            task_file = tempfile.NamedTemporaryFile(
                mode='w', 
                suffix='.json', 
                delete=False,
                encoding='utf-8'
            )
            
            json.dump(task_config, task_file, ensure_ascii=False, indent=2)
            task_file.close()
            
            try:
                # 执行爬虫脚本
                cmd = [
                    sys.executable,
                    str(self.project_root / "src" / "web_app" / "scripts" / "run_spider.py"),
                    "--task-file", task_file.name
                ]
                
                self.logger.info(f"执行命令: {' '.join(cmd)}")
                
                result = subprocess.run(
                    cmd,
                    cwd=self.project_root,
                    capture_output=True,
                    text=True,
                    timeout=3600  # 1小时超时
                )
                
                if result.returncode == 0:
                    return {
                        'success': True,
                        'stdout': result.stdout,
                        'stderr': result.stderr
                    }
                else:
                    return {
                        'success': False,
                        'error': f"爬虫执行失败 (退出码: {result.returncode}): {result.stderr}",
                        'stdout': result.stdout,
                        'stderr': result.stderr
                    }
            finally:
                # 清理临时文件
                try:
                    os.unlink(task_file.name)
                except:
                    pass
                    
        except subprocess.TimeoutExpired:
            return {
                'success': False,
                'error': "爬虫执行超时"
            }
        except Exception as e:
            return {
                'success': False,
                'error': f"爬虫执行异常: {str(e)}"
            }
    
    def validate_urls(self, urls: List[str]) -> Dict[str, Any]:
        """验证URL格式"""
        valid_urls = []
        invalid_urls = []
        
        for url in urls:
            url = url.strip()
            if not url:
                continue
                
            if self._is_valid_aisixiang_url(url):
                valid_urls.append(url)
            else:
                invalid_urls.append(url)
        
        return {
            'valid_urls': valid_urls,
            'invalid_urls': invalid_urls,
            'is_valid': len(invalid_urls) == 0
        }
    
    def _is_valid_aisixiang_url(self, url: str) -> bool:
        """检查是否是有效的爱思想URL"""
        if not url.startswith('http'):
            return False
            
        if 'aisixiang.com' not in url:
            return False
            
        # 检查是否是支持的URL类型
        # 详情页: /data/数字.html
        # 作者页: /thinktank/作者名.html
        # 栏目页等
        valid_patterns = [
            '/data/',
            '/thinktank/',
            '/academic/',
            '/column/'
        ]
        
        return any(pattern in url for pattern in valid_patterns)
    
    def get_output_info(self, output_dir: str) -> Dict[str, Any]:
        """获取输出目录信息"""
        try:
            if not os.path.exists(output_dir):
                return {
                    'exists': False,
                    'file_count': 0,
                    'total_size': 0,
                    'files': []
                }
            
            files = []
            total_size = 0
            
            for file_path in Path(output_dir).glob('*.md'):
                stat = file_path.stat()
                files.append({
                    'name': file_path.name,
                    'size': stat.st_size,
                    'modified': stat.st_mtime
                })
                total_size += stat.st_size
            
            return {
                'exists': True,
                'file_count': len(files),
                'total_size': total_size,
                'files': sorted(files, key=lambda x: x['modified'], reverse=True)
            }
            
        except Exception as e:
            self.logger.error(f"获取输出信息失败: {e}")
            return {
                'exists': False,
                'error': str(e),
                'file_count': 0,
                'total_size': 0,
                'files': []
            }