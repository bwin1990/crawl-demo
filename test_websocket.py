#!/usr/bin/env python3
"""
测试WebSocket实时更新功能
"""

import asyncio
import websockets
import json
import sys
from pathlib import Path

# 设置路径
ROOT = Path(__file__).parent
SRC = ROOT / "src"
sys.path.insert(0, str(SRC))

async def test_websocket_connection():
    """测试WebSocket连接"""
    uri = "ws://localhost:8000/ws"
    
    try:
        print("🔌 尝试连接WebSocket...")
        async with websockets.connect(uri) as websocket:
            print("✅ WebSocket连接成功")
            
            # 监听消息
            print("🎧 开始监听WebSocket消息...")
            timeout_count = 0
            
            while timeout_count < 30:  # 最多等待30秒
                try:
                    message = await asyncio.wait_for(websocket.recv(), timeout=1.0)
                    data = json.loads(message)
                    print(f"📨 收到消息: {data['type']}")
                    
                    if data['type'] == 'tasks_update':
                        tasks = data['data']
                        print(f"   - 任务数量: {len(tasks)}")
                        for task in tasks:
                            print(f"   - {task['name']}: {task['status']}")
                    elif data['type'] == 'task_update':
                        task = data['data']
                        print(f"   - 单个任务更新: {task['name']} -> {task['status']}")
                    elif data['type'] == 'log_update':
                        log_data = data['data']
                        print(f"   - 日志更新: {log_data['task_id']} -> {log_data['log']}")
                    
                    timeout_count = 0  # 重置计数器
                    
                except asyncio.TimeoutError:
                    timeout_count += 1
                    if timeout_count % 10 == 0:
                        print(f"⏰ 等待消息中... ({timeout_count}秒)")
                
            print("🔚 监听结束")
            
    except Exception as e:
        print(f"❌ WebSocket连接失败: {e}")
        print("请确保Web应用已启动: python run_web_app.py")

async def test_task_creation():
    """测试创建任务并监听状态变化"""
    import aiohttp
    
    print("\n🚀 测试任务创建和状态监听...")
    
    # 创建任务
    task_data = {
        "name": "WebSocket测试任务",
        "urls": ["https://www.aisixiang.com/data/165317.html"],
        "depth": 1,
        "concurrency": 1
    }
    
    try:
        async with aiohttp.ClientSession() as session:
            # 创建任务
            async with session.post('http://localhost:8000/api/v1/tasks/', 
                                  json=task_data) as response:
                if response.status == 200:
                    task = await response.json()
                    task_id = task['id']
                    print(f"✅ 任务创建成功: {task_id}")
                    
                    # 同时监听WebSocket更新
                    uri = "ws://localhost:8000/ws"
                    async with websockets.connect(uri) as websocket:
                        print("🎧 开始监听任务状态变化...")
                        
                        start_time = asyncio.get_event_loop().time()
                        while asyncio.get_event_loop().time() - start_time < 60:  # 最多等60秒
                            try:
                                message = await asyncio.wait_for(websocket.recv(), timeout=2.0)
                                data = json.loads(message)
                                
                                if data['type'] == 'task_update':
                                    updated_task = data['data']
                                    if updated_task['id'] == task_id:
                                        print(f"📈 任务状态更新: {updated_task['status']}")
                                        if updated_task['status'] in ['completed', 'failed']:
                                            print("🎯 任务执行完成！")
                                            break
                                            
                            except asyncio.TimeoutError:
                                print("⏰ 等待状态更新...")
                                continue
                                
                else:
                    print(f"❌ 任务创建失败: {response.status}")
                    
    except Exception as e:
        print(f"❌ 测试失败: {e}")

def main():
    """主函数"""
    print("🧪 WebSocket实时更新测试工具")
    print("=" * 50)
    
    # 基础连接测试
    asyncio.run(test_websocket_connection())
    
    # 任务创建和状态监听测试
    try:
        asyncio.run(test_task_creation())
    except KeyboardInterrupt:
        print("\n👋 测试中断")
    except Exception as e:
        print(f"❌ 测试异常: {e}")

if __name__ == "__main__":
    main()