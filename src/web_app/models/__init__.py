"""数据模型包"""

from .task import CrawlTask, TaskStatus, TaskCreateRequest, TaskUpdateRequest, TaskResponse

__all__ = ['CrawlTask', 'TaskStatus', 'TaskCreateRequest', 'TaskUpdateRequest', 'TaskResponse']