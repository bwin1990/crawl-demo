"""
任务相关数据模型
"""

from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any
from datetime import datetime
from enum import Enum
import uuid

class TaskStatus(str, Enum):
    """任务状态枚举"""
    PENDING = "pending"      # 等待执行
    RUNNING = "running"      # 正在执行
    COMPLETED = "completed"  # 执行完成
    FAILED = "failed"        # 执行失败
    CANCELLED = "cancelled"  # 已取消

class CrawlTask(BaseModel):
    """爬虫任务模型"""
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    name: str = Field(..., description="任务名称")
    urls: List[str] = Field(..., description="要爬取的URL列表")
    depth: int = Field(default=1, description="爬取深度")
    concurrency: int = Field(default=1, description="并发数")
    output_dir: Optional[str] = Field(None, description="输出目录")
    
    status: TaskStatus = Field(default=TaskStatus.PENDING, description="任务状态")
    created_at: datetime = Field(default_factory=datetime.now)
    started_at: Optional[datetime] = None
    finished_at: Optional[datetime] = None
    
    # 进度信息
    total_urls: int = Field(default=0, description="总URL数量")
    processed_urls: int = Field(default=0, description="已处理URL数量")
    successful_urls: int = Field(default=0, description="成功URL数量")
    failed_urls: int = Field(default=0, description="失败URL数量")
    
    # 日志和错误信息
    logs: List[str] = Field(default_factory=list, description="任务日志")
    error_message: Optional[str] = None
    
    # 配置信息
    config: Dict[str, Any] = Field(default_factory=dict, description="任务配置")
    
    @property
    def progress_percent(self) -> float:
        """计算任务进度百分比"""
        if self.total_urls == 0:
            return 0.0
        return (self.processed_urls / self.total_urls) * 100

    @property
    def duration(self) -> Optional[float]:
        """任务执行时长（秒）"""
        if not self.started_at:
            return None
        end_time = self.finished_at or datetime.now()
        return (end_time - self.started_at).total_seconds()

class TaskCreateRequest(BaseModel):
    """创建任务请求模型"""
    name: str = Field(..., description="任务名称")
    urls: List[str] = Field(..., description="要爬取的URL列表")
    depth: int = Field(default=1, ge=1, le=5, description="爬取深度(1-5)")
    concurrency: int = Field(default=1, ge=1, le=10, description="并发数(1-10)")
    output_dir: Optional[str] = Field(None, description="输出目录")
    config: Dict[str, Any] = Field(default_factory=dict, description="额外配置")

class TaskUpdateRequest(BaseModel):
    """更新任务请求模型"""
    status: Optional[TaskStatus] = None
    processed_urls: Optional[int] = None
    successful_urls: Optional[int] = None
    failed_urls: Optional[int] = None
    error_message: Optional[str] = None

class TaskResponse(BaseModel):
    """任务响应模型"""
    id: str
    name: str
    status: TaskStatus
    created_at: datetime
    progress_percent: float
    total_urls: int
    processed_urls: int
    successful_urls: int
    failed_urls: int
    duration: Optional[float]