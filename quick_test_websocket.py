#!/usr/bin/env python3
"""
快速测试WebSocket推送功能
"""

import requests
import time
import sys
from pathlib import Path

# 设置路径
ROOT = Path(__file__).parent
SRC = ROOT / "src" 
sys.path.insert(0, str(SRC))

def test_quick():
    """快速测试"""
    print("🚀 快速测试WebSocket实时更新修复")
    print("=" * 50)
    
    try:
        # 检查Web应用是否运行
        response = requests.get("http://localhost:8000/health", timeout=5)
        if response.status_code != 200:
            print("❌ Web应用未运行，请先启动: python run_web_app.py")
            return
            
        print("✅ Web应用运行正常")
        
        # 创建测试任务
        task_data = {
            "name": f"实时更新测试_{int(time.time())}",
            "urls": ["https://www.aisixiang.com/data/165317.html"],
            "depth": 1,
            "concurrency": 1
        }
        
        print("📝 创建测试任务...")
        response = requests.post("http://localhost:8000/api/v1/tasks/", json=task_data)
        
        if response.status_code == 200:
            task = response.json()
            task_id = task['id']
            print(f"✅ 任务创建成功: {task['name']}")
            print(f"   任务ID: {task_id}")
            
            print("\n🔍 监控任务状态变化...")
            print("请在浏览器中观察任务状态是否实时更新！")
            print("任务应该会从 '等待中' -> '运行中' -> '已完成'")
            print("如果需要手动刷新才能看到状态变化，说明WebSocket还有问题")
            
            # 监控30秒
            for i in range(30):
                try:
                    response = requests.get(f"http://localhost:8000/api/v1/tasks/{task_id}")
                    if response.status_code == 200:
                        current_task = response.json()
                        status = current_task['status']
                        progress = f"{current_task['processed_urls']}/{current_task['total_urls']}"
                        
                        print(f"⏱️  第{i+1:2d}秒: 状态={status:10s} 进度={progress}")
                        
                        if status in ['completed', 'failed']:
                            print(f"\n🎯 任务执行完成! 最终状态: {status}")
                            break
                    
                    time.sleep(1)
                    
                except KeyboardInterrupt:
                    print("\n👋 监控中断")
                    break
                except Exception as e:
                    print(f"❌ 监控出错: {e}")
                    break
            
            print(f"\n🔗 在浏览器中查看: http://localhost:8000")
            print("检查任务是否实时更新，无需手动刷新")
            
        else:
            print(f"❌ 任务创建失败: {response.status_code} - {response.text}")
            
    except Exception as e:
        print(f"❌ 测试失败: {e}")
        print("请确保Web应用已启动: python run_web_app.py")

if __name__ == "__main__":
    test_quick()