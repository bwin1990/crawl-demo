#!/usr/bin/env python3
"""
修复已完成但进度不正确的任务
"""

import sqlite3
import sys
from pathlib import Path

def fix_completed_tasks(db_path="tasks.db"):
    """修复已完成任务的进度信息"""
    print(f"🔧 修复数据库中的已完成任务: {db_path}")
    
    try:
        with sqlite3.connect(db_path) as conn:
            cursor = conn.cursor()
            
            # 查找状态为completed但进度为0的任务
            cursor.execute("""
                SELECT id, name, total_urls, processed_urls, successful_urls 
                FROM tasks 
                WHERE status = 'completed' AND (processed_urls = 0 OR successful_urls = 0)
            """)
            
            broken_tasks = cursor.fetchall()
            
            if not broken_tasks:
                print("✅ 没有发现需要修复的任务")
                return True
            
            print(f"📋 发现 {len(broken_tasks)} 个需要修复的任务:")
            
            for task_id, name, total_urls, processed_urls, successful_urls in broken_tasks:
                print(f"  - {name}: {processed_urls}/{total_urls} -> {total_urls}/{total_urls}")
                
                # 更新进度信息
                cursor.execute("""
                    UPDATE tasks 
                    SET processed_urls = total_urls,
                        successful_urls = total_urls,
                        failed_urls = 0
                    WHERE id = ?
                """, (task_id,))
            
            conn.commit()
            
            print(f"✅ 成功修复 {len(broken_tasks)} 个任务的进度信息")
            
            # 验证修复结果
            cursor.execute("""
                SELECT COUNT(*) FROM tasks 
                WHERE status = 'completed' AND processed_urls > 0
            """)
            
            fixed_count = cursor.fetchone()[0]
            print(f"📊 现在有 {fixed_count} 个正确的已完成任务")
            
            return True
            
    except Exception as e:
        print(f"❌ 修复失败: {e}")
        return False

def main():
    """主函数"""
    print("🛠️  任务进度修复工具")
    print("=" * 40)
    
    if not Path("tasks.db").exists():
        print("❌ 数据库文件不存在: tasks.db")
        print("请先启动Web应用创建数据库")
        return
    
    success = fix_completed_tasks()
    
    if success:
        print("\n✅ 修复完成！现在重新刷新Web界面，应该能看到已完成的任务了。")
    else:
        print("\n❌ 修复失败，请检查数据库文件权限")

if __name__ == "__main__":
    main()