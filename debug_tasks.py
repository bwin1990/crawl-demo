#!/usr/bin/env python3
"""
任务调试脚本
用于检查任务状态和数据库内容
"""

import sys
import sqlite3
import json
from pathlib import Path

# 设置路径
ROOT = Path(__file__).parent
SRC = ROOT / "src"
sys.path.insert(0, str(SRC))

def check_database(db_path="tasks.db"):
    """检查数据库内容"""
    print(f"📂 检查数据库: {db_path}")
    
    try:
        with sqlite3.connect(db_path) as conn:
            cursor = conn.cursor()
            
            # 检查表是否存在
            cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
            tables = cursor.fetchall()
            print(f"数据库表: {[t[0] for t in tables]}")
            
            if ('tasks',) not in tables:
                print("❌ 任务表不存在")
                return False
            
            # 检查任务数量
            cursor.execute("SELECT COUNT(*) FROM tasks")
            count = cursor.fetchone()[0]
            print(f"任务总数: {count}")
            
            if count > 0:
                # 显示任务详情
                cursor.execute("SELECT id, name, status, created_at, total_urls, processed_urls FROM tasks ORDER BY created_at DESC LIMIT 10")
                tasks = cursor.fetchall()
                
                print("\n📋 最近的任务:")
                for task in tasks:
                    task_id, name, status, created_at, total_urls, processed_urls = task
                    print(f"  - {task_id[:8]}... | {name} | {status} | {processed_urls}/{total_urls} | {created_at}")
                
                # 按状态分组统计
                cursor.execute("SELECT status, COUNT(*) FROM tasks GROUP BY status")
                status_counts = cursor.fetchall()
                print(f"\n📊 任务状态统计:")
                for status, count in status_counts:
                    print(f"  - {status}: {count}")
            
            return True
            
    except Exception as e:
        print(f"❌ 数据库检查失败: {e}")
        return False

def test_task_manager():
    """测试任务管理器"""
    print("\n🔧 测试任务管理器...")
    
    try:
        from web_app.services.task_manager import TaskManager
        
        # 创建任务管理器实例
        task_manager = TaskManager(db_path="debug_tasks.db", max_concurrent=1)
        
        # 创建测试任务
        task = task_manager.create_task(
            name="调试测试任务",
            urls=["https://www.aisixiang.com/data/165317.html"],
            depth=1,
            concurrency=1
        )
        
        print(f"✅ 任务创建成功: {task.id}")
        print(f"   - 名称: {task.name}")
        print(f"   - 状态: {task.status}")
        print(f"   - URL数量: {len(task.urls)}")
        
        # 检查任务是否保存到数据库
        saved_task = task_manager.get_task(task.id)
        if saved_task:
            print("✅ 任务已保存到数据库")
        else:
            print("❌ 任务未保存到数据库")
        
        # 清理测试数据库
        import os
        try:
            os.unlink("debug_tasks.db")
        except:
            pass
            
        return True
        
    except Exception as e:
        print(f"❌ 任务管理器测试失败: {e}")
        return False

def check_web_app_status():
    """检查Web应用状态"""
    print("\n🌐 检查Web应用状态...")
    
    try:
        import requests
        
        # 检查健康检查接口
        response = requests.get("http://localhost:8000/health", timeout=5)
        if response.status_code == 200:
            data = response.json()
            print("✅ Web应用运行正常")
            print(f"   - 活跃任务: {data.get('active_tasks', 0)}")
            print(f"   - 总任务数: {data.get('total_tasks', 0)}")
        else:
            print(f"❌ 健康检查失败: {response.status_code}")
            
        # 检查任务API
        response = requests.get("http://localhost:8000/api/v1/tasks/", timeout=5)
        if response.status_code == 200:
            tasks = response.json()
            print(f"✅ 任务API可用，返回 {len(tasks)} 个任务")
            for task in tasks[:5]:  # 显示前5个任务
                print(f"   - {task['name']} | {task['status']}")
        else:
            print(f"❌ 任务API不可用: {response.status_code}")
            
        return True
        
    except requests.exceptions.ConnectionError:
        print("❌ 无法连接到Web应用，请确保应用已启动")
        print("   启动命令: python run_web_app.py")
        return False
    except Exception as e:
        print(f"❌ 检查Web应用状态失败: {e}")
        return False

def main():
    """主函数"""
    print("🐛 爬虫任务调试工具")
    print("=" * 50)
    
    # 检查数据库
    db_exists = Path("tasks.db").exists()
    if db_exists:
        check_database()
    else:
        print("📂 数据库文件不存在: tasks.db")
    
    # 测试任务管理器
    test_task_manager()
    
    # 检查Web应用状态
    check_web_app_status()
    
    print("\n" + "=" * 50)
    print("🔍 调试建议:")
    print("1. 如果数据库表不存在，重启Web应用")
    print("2. 如果任务创建后看不到，检查浏览器WebSocket连接")
    print("3. 如果任务执行但状态不更新，检查日志文件")
    print("4. 使用浏览器开发者工具查看网络请求")

if __name__ == "__main__":
    main()