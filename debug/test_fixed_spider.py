#!/usr/bin/env python3
"""测试修复后的Spider逻辑"""
import os
import sys
from pathlib import Path

# 确保能导入我们的包
ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

import httpx
from scrapy.http import HtmlResponse, Request
from aisixiang_crawler.spiders.aisixiang_spider import AisixiangSpider, DETAIL_RE


def test_spider_logic():
    """测试修复后的Spider逻辑"""
    print("🧪 测试修复后的Spider逻辑")
    print("=" * 60)
    
    # 模拟郑振铎专栏页面
    mock_html = '''
    <html><body>
        <h1>郑振铎专栏</h1>
        <div class="works">
            <a href="/data/21001.html">玄鸟篇</a>
            <a href="/data/21002.html">黄鸟篇</a>
            <a href="/data/21003.html">屈原作品影响</a>
        </div>
        <div class="nav">
            <a href="/thinktank/other.html">其他作者</a>
            <a href="/about">关于我们</a>
        </div>
    </body></html>
    '''
    
    def create_response(url: str, html: str, depth: int = 0) -> HtmlResponse:
        request = Request(url=url, meta={"depth": depth})
        return HtmlResponse(url=url, request=request, body=html.encode("utf-8"), encoding="utf-8")
    
    spider = AisixiangSpider(allowed_depth=2)
    
    # 测试不同深度下的行为
    test_cases = [
        {"depth": 0, "desc": "深度0 (起始页)"},
        {"depth": 1, "desc": "深度1 (中间页)"},
        {"depth": 2, "desc": "深度2 (边界页)"},
        {"depth": 3, "desc": "深度3 (超出限制)"},
    ]
    
    for case in test_cases:
        depth = case["depth"]
        desc = case["desc"]
        
        print(f"\n🎯 测试 {desc}:")
        
        url = f"https://www.aisixiang.com/thinktank/test.html"
        response = create_response(url, mock_html, depth)
        
        # 调用parse方法
        requests = list(spider.parse(response))
        
        # 分类请求
        detail_requests = [req for req in requests if DETAIL_RE.match(req.url)]
        nav_requests = [req for req in requests if not DETAIL_RE.match(req.url)]
        
        print(f"   📄 详情页请求: {len(detail_requests)} 个")
        print(f"   🧭 导航请求: {len(nav_requests)} 个")
        print(f"   📋 总请求: {len(requests)} 个")
        
        # 显示详情页请求
        if detail_requests:
            print(f"   ✅ 详情页链接:")
            for req in detail_requests:
                new_depth = req.meta.get("depth", "?")
                print(f"      depth={new_depth} -> {req.url}")
        
        # 显示导航请求
        if nav_requests:
            print(f"   🔗 导航链接:")
            for req in nav_requests[:2]:  # 只显示前2个
                new_depth = req.meta.get("depth", "?")
                print(f"      depth={new_depth} -> {req.url}")
        
        # 验证预期行为
        if depth <= 2:  # allowed_depth = 2
            expected_detail = 3  # 3个详情页链接
            expected_nav = 2 if depth < 2 else 0  # 边界页不跟导航链接
            
            detail_ok = len(detail_requests) == expected_detail
            nav_ok = len(nav_requests) == expected_nav
            
            print(f"   🎯 详情页: {'✅' if detail_ok else '❌'} (预期{expected_detail}, 实际{len(detail_requests)})")
            print(f"   🎯 导航: {'✅' if nav_ok else '❌'} (预期{expected_nav}, 实际{len(nav_requests)})")
        else:
            # 超出深度，应该什么都不做
            total_ok = len(requests) == 0
            print(f"   🎯 超出深度: {'✅' if total_ok else '❌'} (应该无请求)")

if __name__ == "__main__":
    test_spider_logic()
    
    print(f"\n💡 修复说明:")
    print(f"   🔧 调整了parse方法的逻辑顺序")
    print(f"   📄 总是先提取详情页链接（不受深度限制）")
    print(f"   🧭 然后判断是否继续跟踪导航链接")
    print(f"   🎯 这样即使在深度边界，也能发现详情页")
    
    print(f"\n🚀 重新运行爬虫:")
    print(f"   python debug/run_crawl.py --start https://www.aisixiang.com/thinktank/ZhengZhenduo.html --depth 2 --concurrency 1 --log DEBUG")
