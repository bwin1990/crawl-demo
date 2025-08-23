"""
爬虫Web应用主文件
提供任务管理、实时监控和配置管理功能
"""

from fastapi import FastAPI, HTTPException, WebSocket, Request
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from fastapi.responses import HTMLResponse
import uvicorn
from typing import List, Optional
import asyncio
import json
from datetime import datetime
import os

from .models.task import CrawlTask, TaskStatus
from .services.task_manager import TaskManager
from .services.crawler_service import CrawlerService
from .api.tasks import router as tasks_router
from .api.config import router as config_router

app = FastAPI(
    title="爱思想爬虫Web管理系统",
    description="基于Scrapy的爬虫任务管理和监控系统",
    version="1.0.0"
)

# 静态文件和模板
app.mount("/static", StaticFiles(directory="src/web_app/static"), name="static")
templates = Jinja2Templates(directory="src/web_app/templates")

# 连接管理器，用于WebSocket
class ConnectionManager:
    def __init__(self):
        self.active_connections: List[WebSocket] = []

    async def connect(self, websocket: WebSocket):
        await websocket.accept()
        self.active_connections.append(websocket)

    def disconnect(self, websocket: WebSocket):
        self.active_connections.remove(websocket)

    async def send_personal_message(self, message: str, websocket: WebSocket):
        await websocket.send_text(message)

    async def broadcast(self, message: str):
        if not self.active_connections:
            return
            
        dead_connections = []
        for connection in self.active_connections:
            try:
                await connection.send_text(message)
            except Exception as e:
                # 连接已断开，标记为待删除
                dead_connections.append(connection)
                
        # 移除断开的连接
        for connection in dead_connections:
            if connection in self.active_connections:
                self.active_connections.remove(connection)

manager = ConnectionManager()

# 任务管理器和服务
task_manager = TaskManager()
crawler_service = CrawlerService()

# 设置WebSocket管理器
task_manager.set_websocket_manager(manager)

# 设置全局实例到API模块
from .api.tasks import set_task_manager, set_crawler_service
set_task_manager(task_manager)
set_crawler_service(crawler_service)

# 注册API路由
app.include_router(tasks_router, prefix="/api/v1")
app.include_router(config_router, prefix="/api/v1")

@app.get("/", response_class=HTMLResponse)
async def read_root(request: Request):
    """主页面"""
    return templates.TemplateResponse("index.html", {"request": request})

@app.get("/health")
async def health_check():
    """健康检查"""
    return {
        "status": "healthy",
        "timestamp": datetime.now().isoformat(),
        "active_tasks": len(task_manager.get_active_tasks()),
        "total_tasks": len(task_manager.get_all_tasks())
    }

@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    """WebSocket连接，用于实时推送任务状态和日志"""
    await manager.connect(websocket)
    try:
        while True:
            # 发送当前任务状态
            tasks_status = {
                "type": "tasks_update",
                "data": [task.dict() for task in task_manager.get_all_tasks()]
            }
            await manager.send_personal_message(json.dumps(tasks_status), websocket)
            await asyncio.sleep(2)  # 每2秒更新一次
    except Exception as e:
        print(f"WebSocket error: {e}")
    finally:
        manager.disconnect(websocket)

@app.on_event("startup")
async def startup_event():
    """应用启动事件"""
    import asyncio
    loop = asyncio.get_running_loop()
    task_manager.set_main_loop(loop)
    print("🚀 应用启动完成，WebSocket实时更新已启用")

def run_app(host: str = "0.0.0.0", port: int = 8000):
    """启动Web应用"""
    uvicorn.run(app, host=host, port=port)

if __name__ == "__main__":
    run_app()