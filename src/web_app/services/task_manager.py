"""
任务管理器
负责任务的创建、调度、状态管理和持久化
"""

import asyncio
import sqlite3
import json
from typing import List, Optional, Dict, Any
from datetime import datetime
import os
import threading
from queue import Queue, Empty
import logging

from ..models.task import CrawlTask, TaskStatus

class TaskManager:
    """任务管理器"""
    
    def __init__(self, db_path: str = "tasks.db", max_concurrent: int = 3):
        self.db_path = db_path
        self.max_concurrent = max_concurrent
        self.tasks: Dict[str, CrawlTask] = {}
        self.task_queue = Queue()
        self.running_tasks: Dict[str, threading.Thread] = {}
        self.logger = logging.getLogger(__name__)
        self.websocket_manager = None  # 将由app.py设置
        
        # 初始化数据库
        self._init_db()
        
        # 加载已有任务
        self._load_tasks_from_db()
        
        # 启动任务调度器
        self.scheduler_thread = threading.Thread(target=self._task_scheduler, daemon=True)
        self.scheduler_thread.start()
    
    def set_websocket_manager(self, manager):
        """设置WebSocket管理器"""
        self.websocket_manager = manager

    def _init_db(self):
        """初始化数据库"""
        try:
            # 确保数据库目录存在
            os.makedirs(os.path.dirname(self.db_path), exist_ok=True) if os.path.dirname(self.db_path) else None
            
            with sqlite3.connect(self.db_path) as conn:
                # 启用外键约束
                conn.execute('PRAGMA foreign_keys = ON')
                
                # 创建表
                conn.execute('''
                    CREATE TABLE IF NOT EXISTS tasks (
                        id TEXT PRIMARY KEY,
                        name TEXT NOT NULL,
                        urls TEXT NOT NULL,
                        depth INTEGER DEFAULT 1,
                        concurrency INTEGER DEFAULT 1,
                        output_dir TEXT,
                        status TEXT DEFAULT 'pending',
                        created_at TEXT NOT NULL,
                        started_at TEXT,
                        finished_at TEXT,
                        total_urls INTEGER DEFAULT 0,
                        processed_urls INTEGER DEFAULT 0,
                        successful_urls INTEGER DEFAULT 0,
                        failed_urls INTEGER DEFAULT 0,
                        logs TEXT,
                        error_message TEXT,
                        config TEXT
                    )
                ''')
                conn.commit()
                
                # 验证表是否创建成功
                cursor = conn.cursor()
                cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='tasks'")
                if cursor.fetchone():
                    self.logger.info(f"数据库初始化成功: {self.db_path}")
                else:
                    raise Exception("任务表创建失败")
                    
        except Exception as e:
            self.logger.error(f"数据库初始化失败: {e}")
            raise

    def _load_tasks_from_db(self):
        """从数据库加载任务"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                cursor.execute('SELECT * FROM tasks ORDER BY created_at DESC')
                rows = cursor.fetchall()
                
                for row in rows:
                    task_data = {
                        'id': row[0],
                        'name': row[1],
                        'urls': json.loads(row[2]),
                        'depth': row[3],
                        'concurrency': row[4],
                        'output_dir': row[5],
                        'status': row[6],
                        'created_at': datetime.fromisoformat(row[7]),
                        'started_at': datetime.fromisoformat(row[8]) if row[8] else None,
                        'finished_at': datetime.fromisoformat(row[9]) if row[9] else None,
                        'total_urls': row[10],
                        'processed_urls': row[11],
                        'successful_urls': row[12],
                        'failed_urls': row[13],
                        'logs': json.loads(row[14]) if row[14] else [],
                        'error_message': row[15],
                        'config': json.loads(row[16]) if row[16] else {}
                    }
                    task = CrawlTask(**task_data)
                    self.tasks[task.id] = task
                    
                    # 将待执行的任务重新加入队列
                    if task.status == TaskStatus.PENDING:
                        self.task_queue.put(task.id)
                        
        except Exception as e:
            self.logger.error(f"加载任务失败: {e}")

    def _save_task_to_db(self, task: CrawlTask):
        """保存任务到数据库"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                conn.execute('''
                    INSERT OR REPLACE INTO tasks 
                    (id, name, urls, depth, concurrency, output_dir, status, 
                     created_at, started_at, finished_at, total_urls, processed_urls, 
                     successful_urls, failed_urls, logs, error_message, config)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ''', (
                    task.id, task.name, json.dumps(task.urls), task.depth,
                    task.concurrency, task.output_dir, task.status.value,
                    task.created_at.isoformat(),
                    task.started_at.isoformat() if task.started_at else None,
                    task.finished_at.isoformat() if task.finished_at else None,
                    task.total_urls, task.processed_urls, task.successful_urls,
                    task.failed_urls, json.dumps(task.logs), task.error_message,
                    json.dumps(task.config)
                ))
                conn.commit()
        except Exception as e:
            self.logger.error(f"保存任务失败: {e}")

    def create_task(self, name: str, urls: List[str], depth: int = 1, 
                   concurrency: int = 1, output_dir: Optional[str] = None,
                   config: Dict[str, Any] = None) -> CrawlTask:
        """创建新任务"""
        task = CrawlTask(
            name=name,
            urls=urls,
            depth=depth,
            concurrency=concurrency,
            output_dir=output_dir,
            config=config or {},
            total_urls=len(urls)
        )
        
        self.tasks[task.id] = task
        self._save_task_to_db(task)
        
        # 添加到任务队列
        self.task_queue.put(task.id)
        
        self.logger.info(f"创建任务: {task.name} ({task.id})")
        return task

    def get_task(self, task_id: str) -> Optional[CrawlTask]:
        """获取任务"""
        return self.tasks.get(task_id)

    def get_all_tasks(self) -> List[CrawlTask]:
        """获取所有任务"""
        return list(self.tasks.values())

    def get_active_tasks(self) -> List[CrawlTask]:
        """获取活跃任务（正在运行或等待中）"""
        return [task for task in self.tasks.values() 
                if task.status in [TaskStatus.PENDING, TaskStatus.RUNNING]]

    def update_task_status(self, task_id: str, status: TaskStatus, 
                          error_message: Optional[str] = None):
        """更新任务状态"""
        if task_id not in self.tasks:
            return False
            
        task = self.tasks[task_id]
        old_status = task.status
        task.status = status
        
        if error_message:
            task.error_message = error_message
            
        # 更新时间戳
        now = datetime.now()
        if status == TaskStatus.RUNNING and old_status == TaskStatus.PENDING:
            task.started_at = now
        elif status in [TaskStatus.COMPLETED, TaskStatus.FAILED, TaskStatus.CANCELLED]:
            task.finished_at = now
            
        self._save_task_to_db(task)
        self.logger.info(f"任务 {task_id} 状态更新: {old_status} -> {status}")
        
        # 通过WebSocket推送更新
        self._broadcast_task_update(task)
        
        return True

    def update_task_progress(self, task_id: str, processed: int = None, 
                           successful: int = None, failed: int = None):
        """更新任务进度"""
        if task_id not in self.tasks:
            self.logger.warning(f"更新进度失败：任务不存在 {task_id}")
            return False
            
        task = self.tasks[task_id]
        old_processed = task.processed_urls
        
        if processed is not None:
            task.processed_urls = processed
        if successful is not None:
            task.successful_urls = successful
        if failed is not None:
            task.failed_urls = failed
            
        # 记录进度更新日志
        self.logger.info(f"任务 {task_id} 进度更新: {old_processed} -> {task.processed_urls}")
        
        self._save_task_to_db(task)
        
        # 广播进度更新
        self._broadcast_task_update(task)
        
        return True

    def add_task_log(self, task_id: str, message: str):
        """添加任务日志"""
        if task_id not in self.tasks:
            return False
            
        task = self.tasks[task_id]
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        log_entry = f"[{timestamp}] {message}"
        task.logs.append(log_entry)
        
        # 限制日志数量
        if len(task.logs) > 1000:
            task.logs = task.logs[-1000:]
            
        self._save_task_to_db(task)
        
        # 通过WebSocket推送日志更新
        self._broadcast_log_update(task_id, log_entry)
        
        return True

    def _broadcast_task_update(self, task: CrawlTask):
        """广播任务更新"""
        if self.websocket_manager and hasattr(self, '_main_loop'):
            try:
                import asyncio
                message = {
                    "type": "task_update", 
                    "data": task.dict()
                }
                
                # 使用保存的主事件循环
                if self._main_loop and not self._main_loop.is_closed():
                    future = asyncio.run_coroutine_threadsafe(
                        self.websocket_manager.broadcast(json.dumps(message)),
                        self._main_loop
                    )
                    # 不等待结果，避免阻塞
                    self.logger.debug(f"WebSocket任务更新已发送: {task.id}")
                else:
                    self.logger.debug("主事件循环不可用，跳过WebSocket推送")
                    
            except Exception as e:
                self.logger.warning(f"WebSocket广播失败: {e}")

    def _broadcast_log_update(self, task_id: str, log_entry: str):
        """广播日志更新"""  
        if self.websocket_manager and hasattr(self, '_main_loop'):
            try:
                import asyncio
                message = {
                    "type": "log_update",
                    "data": {
                        "task_id": task_id,
                        "log": log_entry
                    }
                }
                
                # 使用保存的主事件循环
                if self._main_loop and not self._main_loop.is_closed():
                    future = asyncio.run_coroutine_threadsafe(
                        self.websocket_manager.broadcast(json.dumps(message)),
                        self._main_loop
                    )
                    # 不等待结果，避免阻塞
                    self.logger.debug(f"WebSocket日志已发送: {task_id}")
                else:
                    self.logger.debug("主事件循环不可用，跳过WebSocket推送")
                    
            except Exception as e:
                self.logger.warning(f"WebSocket日志广播失败: {e}")

    def set_main_loop(self, loop):
        """设置主事件循环引用"""
        self._main_loop = loop
        self.logger.info("主事件循环已设置，WebSocket推送功能启用")

    def cancel_task(self, task_id: str) -> bool:
        """取消任务"""
        if task_id not in self.tasks:
            return False
            
        task = self.tasks[task_id]
        if task.status in [TaskStatus.COMPLETED, TaskStatus.FAILED, TaskStatus.CANCELLED]:
            return False
            
        # 如果任务正在运行，需要停止线程
        if task_id in self.running_tasks:
            # 这里需要实现线程停止逻辑
            pass
            
        self.update_task_status(task_id, TaskStatus.CANCELLED)
        return True

    def delete_task(self, task_id: str) -> bool:
        """删除任务"""
        if task_id not in self.tasks:
            return False
            
        # 先取消任务
        self.cancel_task(task_id)
        
        # 从数据库删除
        try:
            with sqlite3.connect(self.db_path) as conn:
                conn.execute('DELETE FROM tasks WHERE id = ?', (task_id,))
                conn.commit()
        except Exception as e:
            self.logger.error(f"删除任务失败: {e}")
            return False
            
        # 从内存删除
        del self.tasks[task_id]
        return True

    def _task_scheduler(self):
        """任务调度器，在后台线程中运行"""
        while True:
            try:
                # 检查运行中的任务数量
                if len(self.running_tasks) >= self.max_concurrent:
                    # 清理已完成的线程
                    finished_tasks = []
                    for task_id, thread in self.running_tasks.items():
                        if not thread.is_alive():
                            finished_tasks.append(task_id)
                    
                    for task_id in finished_tasks:
                        del self.running_tasks[task_id]
                    
                    # 如果仍然达到最大并发数，等待
                    if len(self.running_tasks) >= self.max_concurrent:
                        import time
                        time.sleep(1)
                        continue
                
                # 获取下一个任务
                try:
                    task_id = self.task_queue.get(timeout=1)
                    if task_id in self.tasks:
                        task = self.tasks[task_id]
                        if task.status == TaskStatus.PENDING:
                            # 启动任务
                            self._start_task(task)
                except Empty:
                    continue
                    
            except Exception as e:
                self.logger.error(f"任务调度器错误: {e}")
                import time
                time.sleep(1)

    def _start_task(self, task: CrawlTask):
        """启动任务"""
        from .crawler_service import CrawlerService
        
        def run_task():
            try:
                self.update_task_status(task.id, TaskStatus.RUNNING)
                self.add_task_log(task.id, f"开始执行任务: {task.name}")
                
                # 创建爬虫服务实例
                crawler_service = CrawlerService()
                
                # 执行爬虫任务
                result = crawler_service.run_crawler(task)
                
                if result['success']:
                    # 任务成功完成
                    self.add_task_log(task.id, "爬虫执行成功，更新任务进度")
                    
                    # 先更新进度信息
                    progress_updated = self.update_task_progress(
                        task.id,
                        processed=task.total_urls,
                        successful=task.total_urls,  # 简化处理，假设都成功
                        failed=0
                    )
                    
                    if not progress_updated:
                        self.logger.error(f"任务 {task.id} 进度更新失败")
                    
                    # 再更新状态
                    self.update_task_status(task.id, TaskStatus.COMPLETED)
                    self.add_task_log(task.id, "任务执行完成")
                    
                else:
                    # 任务执行失败
                    self.add_task_log(task.id, f"爬虫执行失败: {result.get('error', '未知错误')}")
                    
                    # 更新失败状态的进度
                    self.update_task_progress(
                        task.id,
                        processed=task.total_urls,
                        successful=0,
                        failed=task.total_urls
                    )
                    
                    self.update_task_status(task.id, TaskStatus.FAILED, result.get('error'))
                    self.add_task_log(task.id, f"任务执行失败: {result.get('error')}")
                    
            except Exception as e:
                self.update_task_status(task.id, TaskStatus.FAILED, str(e))
                self.add_task_log(task.id, f"任务执行异常: {str(e)}")
                
        # 创建并启动线程
        thread = threading.Thread(target=run_task, name=f"Task-{task.id}")
        thread.start()
        self.running_tasks[task.id] = thread