"""
任务相关API路由
"""

from fastapi import APIRouter, HTTPException, Depends
from typing import List, Optional
import logging

from ..models.task import (
    CrawlTask, TaskCreateRequest, TaskUpdateRequest, 
    TaskResponse, TaskStatus
)
from ..services.task_manager import TaskManager
from ..services.crawler_service import CrawlerService

router = APIRouter(prefix="/tasks", tags=["tasks"])
logger = logging.getLogger(__name__)

# 全局实例，在app.py中设置
_task_manager_instance = None
_crawler_service_instance = None

def set_task_manager(task_manager: TaskManager):
    """设置全局任务管理器实例"""
    global _task_manager_instance
    _task_manager_instance = task_manager

def set_crawler_service(crawler_service: CrawlerService):
    """设置全局爬虫服务实例"""
    global _crawler_service_instance
    _crawler_service_instance = crawler_service

# 依赖注入
def get_task_manager() -> TaskManager:
    """获取任务管理器实例"""
    global _task_manager_instance
    if _task_manager_instance is None:
        raise RuntimeError("TaskManager未初始化，请检查应用启动流程")
    return _task_manager_instance

def get_crawler_service() -> CrawlerService:
    """获取爬虫服务实例"""
    global _crawler_service_instance
    if _crawler_service_instance is None:
        raise RuntimeError("CrawlerService未初始化，请检查应用启动流程")
    return _crawler_service_instance

@router.post("/", response_model=TaskResponse)
async def create_task(
    request: TaskCreateRequest,
    task_manager: TaskManager = Depends(get_task_manager),
    crawler_service: CrawlerService = Depends(get_crawler_service)
):
    """创建新的爬虫任务"""
    try:
        # 验证URL
        validation_result = crawler_service.validate_urls(request.urls)
        if not validation_result['is_valid']:
            raise HTTPException(
                status_code=400,
                detail={
                    "message": "URL验证失败",
                    "invalid_urls": validation_result['invalid_urls']
                }
            )
        
        # 创建任务
        task = task_manager.create_task(
            name=request.name,
            urls=validation_result['valid_urls'],
            depth=request.depth,
            concurrency=request.concurrency,
            output_dir=request.output_dir,
            config=request.config
        )
        
        logger.info(f"创建任务成功: {task.id}")
        
        return TaskResponse(
            id=task.id,
            name=task.name,
            status=task.status,
            created_at=task.created_at,
            progress_percent=task.progress_percent,
            total_urls=task.total_urls,
            processed_urls=task.processed_urls,
            successful_urls=task.successful_urls,
            failed_urls=task.failed_urls,
            duration=task.duration
        )
        
    except Exception as e:
        logger.error(f"创建任务失败: {e}")
        raise HTTPException(status_code=500, detail=f"创建任务失败: {str(e)}")

@router.get("/", response_model=List[TaskResponse])
async def list_tasks(
    status: Optional[TaskStatus] = None,
    limit: int = 50,
    offset: int = 0,
    task_manager: TaskManager = Depends(get_task_manager)
):
    """获取任务列表"""
    try:
        all_tasks = task_manager.get_all_tasks()
        
        # 状态过滤
        if status:
            all_tasks = [task for task in all_tasks if task.status == status]
        
        # 排序（按创建时间倒序）
        all_tasks.sort(key=lambda x: x.created_at, reverse=True)
        
        # 分页
        tasks = all_tasks[offset:offset + limit]
        
        return [
            TaskResponse(
                id=task.id,
                name=task.name,
                status=task.status,
                created_at=task.created_at,
                progress_percent=task.progress_percent,
                total_urls=task.total_urls,
                processed_urls=task.processed_urls,
                successful_urls=task.successful_urls,
                failed_urls=task.failed_urls,
                duration=task.duration
            )
            for task in tasks
        ]
        
    except Exception as e:
        logger.error(f"获取任务列表失败: {e}")
        raise HTTPException(status_code=500, detail=f"获取任务列表失败: {str(e)}")

@router.get("/{task_id}", response_model=CrawlTask)
async def get_task(
    task_id: str,
    task_manager: TaskManager = Depends(get_task_manager)
):
    """获取任务详情"""
    task = task_manager.get_task(task_id)
    if not task:
        raise HTTPException(status_code=404, detail="任务不存在")
    return task

@router.put("/{task_id}/status")
async def update_task_status(
    task_id: str,
    status: TaskStatus,
    error_message: Optional[str] = None,
    task_manager: TaskManager = Depends(get_task_manager)
):
    """更新任务状态"""
    success = task_manager.update_task_status(task_id, status, error_message)
    if not success:
        raise HTTPException(status_code=404, detail="任务不存在")
    return {"message": "状态更新成功"}

@router.post("/{task_id}/cancel")
async def cancel_task(
    task_id: str,
    task_manager: TaskManager = Depends(get_task_manager)
):
    """取消任务"""
    success = task_manager.cancel_task(task_id)
    if not success:
        raise HTTPException(status_code=400, detail="无法取消任务")
    return {"message": "任务已取消"}

@router.delete("/{task_id}")
async def delete_task(
    task_id: str,
    task_manager: TaskManager = Depends(get_task_manager)
):
    """删除任务"""
    success = task_manager.delete_task(task_id)
    if not success:
        raise HTTPException(status_code=404, detail="任务不存在")
    return {"message": "任务已删除"}

@router.get("/{task_id}/logs")
async def get_task_logs(
    task_id: str,
    limit: int = 100,
    task_manager: TaskManager = Depends(get_task_manager)
):
    """获取任务日志"""
    task = task_manager.get_task(task_id)
    if not task:
        raise HTTPException(status_code=404, detail="任务不存在")
    
    # 返回最近的日志
    logs = task.logs[-limit:] if len(task.logs) > limit else task.logs
    return {"logs": logs}

@router.post("/validate-urls")
async def validate_urls(
    urls: List[str],
    crawler_service: CrawlerService = Depends(get_crawler_service)
):
    """验证URL"""
    result = crawler_service.validate_urls(urls)
    return result

@router.get("/stats/summary")
async def get_tasks_stats(
    task_manager: TaskManager = Depends(get_task_manager)
):
    """获取任务统计信息"""
    all_tasks = task_manager.get_all_tasks()
    
    stats = {
        "total": len(all_tasks),
        "pending": len([t for t in all_tasks if t.status == TaskStatus.PENDING]),
        "running": len([t for t in all_tasks if t.status == TaskStatus.RUNNING]),
        "completed": len([t for t in all_tasks if t.status == TaskStatus.COMPLETED]),
        "failed": len([t for t in all_tasks if t.status == TaskStatus.FAILED]),
        "cancelled": len([t for t in all_tasks if t.status == TaskStatus.CANCELLED])
    }
    
    return stats