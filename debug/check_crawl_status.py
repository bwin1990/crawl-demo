#!/usr/bin/env python3
"""检查当前爬取状态和诊断问题"""
import os
import sys
from pathlib import Path
import json

# 确保能导入我们的包
ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

def check_crawl_status():
    """检查爬取状态"""
    print("🔍 爬取状态检查")
    print("=" * 50)
    
    # 检查输出目录
    output_dir = Path("output/aisixiang")
    if not output_dir.exists():
        print("❌ 输出目录不存在")
        return
    
    # 检查生成的文件
    md_files = list(output_dir.glob("*.md"))
    index_file = output_dir / "index.jsonl"
    failed_file = output_dir / "failed.jsonl"
    
    print(f"📁 输出目录: {output_dir}")
    print(f"📄 Markdown文件: {len(md_files)} 个")
    print(f"📋 索引文件: {'存在' if index_file.exists() else '不存在'}")
    print(f"❌ 失败记录: {'存在' if failed_file.exists() else '不存在'}")
    
    # 分析索引文件
    if index_file.exists():
        print(f"\n📊 索引文件分析:")
        with open(index_file, 'r', encoding='utf-8') as f:
            lines = [line.strip() for line in f if line.strip()]
        
        print(f"   记录数: {len(lines)}")
        
        if lines:
            # 解析记录
            records = []
            for line in lines:
                try:
                    record = json.loads(line)
                    records.append(record)
                except:
                    print(f"   ⚠️  无效记录: {line[:50]}...")
            
            # 统计
            unique_ids = set(r.get('id') for r in records)
            print(f"   唯一文章ID: {len(unique_ids)}")
            print(f"   重复记录: {len(records) - len(unique_ids)}")
            
            # 显示文章列表
            print(f"\n📝 抓取的文章:")
            for i, record in enumerate(records[:5], 1):
                title = record.get('title', '未知标题')[:40]
                id_str = record.get('id', '?')
                print(f"   {i}. [{id_str}] {title}...")
    
    # 分析失败记录
    if failed_file.exists():
        print(f"\n❌ 失败记录分析:")
        with open(failed_file, 'r', encoding='utf-8') as f:
            failed_lines = [line.strip() for line in f if line.strip()]
        
        print(f"   失败数: {len(failed_lines)}")
        
        if failed_lines:
            failure_reasons = {}
            for line in failed_lines[:10]:  # 只分析前10个
                try:
                    record = json.loads(line)
                    reason = record.get('reason', 'unknown')
                    failure_reasons[reason] = failure_reasons.get(reason, 0) + 1
                except:
                    pass
            
            print(f"   失败原因统计:")
            for reason, count in failure_reasons.items():
                print(f"     {reason}: {count} 次")
    
    # 检查具体文件
    if md_files:
        print(f"\n📄 文件详情:")
        for md_file in md_files[:3]:  # 只检查前3个
            size = md_file.stat().st_size
            print(f"   {md_file.name} ({size:,} 字节)")
            
            # 读取文件开头
            try:
                with open(md_file, 'r', encoding='utf-8') as f:
                    content = f.read(200)  # 只读前200字符
                
                has_front_matter = content.startswith('---')
                print(f"     Front Matter: {'✓' if has_front_matter else '✗'}")
                
                if '\n---\n' in content:
                    body_start = content.find('\n---\n') + 5
                    body_preview = content[body_start:].strip()[:50]
                    print(f"     正文预览: {body_preview}...")
                
            except Exception as e:
                print(f"     ❌ 读取失败: {e}")

def suggest_improvements():
    """建议改进方案"""
    print(f"\n💡 改进建议:")
    print(f"1. 如果 'scraped 0 items' 持续显示:")
    print(f"   - 检查深度设置是否合理")
    print(f"   - 确认详情页链接是否在合适的深度被发现")
    print(f"   - 考虑增加 allowed_depth")
    
    print(f"\n2. 如果有重复记录:")
    print(f"   - 可能是同一文章被重复抓取")
    print(f"   - 检查去重机制是否正常")
    
    print(f"\n3. 优化建议:")
    print(f"   - 使用 LOG_LEVEL=DEBUG 查看详细日志")
    print(f"   - 从单个详情页开始测试")
    print(f"   - 检查 failed.jsonl 了解失败原因")

if __name__ == "__main__":
    check_crawl_status()
    suggest_improvements()
    
    print(f"\n🎯 快速诊断命令:")
    print(f"   python debug/run_crawl.py --start https://www.aisixiang.com/data/21616.html --depth 1 --concurrency 1 --log DEBUG")
    print(f"   (直接从详情页开始，depth=1，开启调试日志)")
