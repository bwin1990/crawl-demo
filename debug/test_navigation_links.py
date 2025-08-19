#!/usr/bin/env python3
"""独立测试脚本：验证导航页面链接提取"""
import os
import sys
from pathlib import Path

# 确保能导入我们的包
ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from scrapy.http import HtmlResponse, Request
from aisixiang_crawler.spiders.aisixiang_spider import AisixiangSpider, DETAIL_RE


def fake_response(url: str, body: str, meta: dict = None) -> HtmlResponse:
    request = Request(url=url, meta=meta or {})
    response = HtmlResponse(url=url, request=request, body=body.encode("utf-8"), encoding="utf-8")
    return response


def test_real_navigation_page():
    """测试真实的郑振铎专栏页面内容"""
    # 基于搜索结果的实际页面结构
    real_html = '''
    <!DOCTYPE html>
    <html>
    <head>
        <meta charset="utf-8">
        <title>郑振铎_爱思想</title>
    </head>
    <body>
        <div class="nav">
            <a href="/">首页</a>
            <a href="/thinktank/">思想库</a>
        </div>
        
        <div class="author-profile">
            <h1>郑振铎</h1>
        </div>
        
        <div class="works-section">
            <h3>论文</h3>
            <ul>
                <li><a href="/data/21001.html">玄鸟篇——一名感生篇</a></li>
                <li><a href="/data/21002.html">黄鸟篇</a></li>
                <li><a href="/data/21003.html">屈原作品在中国文学上的影响</a></li>
                <li><a href="/data/21004.html">话本的产生[1]</a></li>
                <li><a href="/data/21005.html">戏文的起来[1]</a></li>
                <li><a href="/data/21006.html">何谓"俗文学"[1]</a></li>
            </ul>
            
            <h3>随笔</h3>
            <ul>
                <li><a href="/data/22001.html">猫</a></li>
            </ul>
            
            <h3>著作</h3>
            <ul>
                <li><a href="/data/23001.html">新乐府辞</a></li>
                <li><a href="/data/23002.html">佛教文学的输入</a></li>
                <li><a href="/data/23003.html">南渡及宋的诗人们</a></li>
                <li><a href="/data/23004.html">玄谈及其反响</a></li>
                <li><a href="/data/23005.html">魏与西晋的诗人</a></li>
                <li><a href="/data/23006.html">建安时代</a></li>
                <li><a href="/data/23007.html">汉代的历史学家与哲学家</a></li>
                <li><a href="/data/23008.html">五言诗的产生</a></li>
                <li><a href="/data/23009.html">辞赋时代</a></li>
            </ul>
        </div>
    </body>
    </html>
    '''
    
    print("🔍 测试导航页面链接提取能力...")
    print("=" * 60)
    
    spider = AisixiangSpider(allowed_depth=2)
    resp = fake_response("https://www.aisixiang.com/thinktank/ZhengZhenduo.html", real_html)
    
    # 测试详情页链接提取
    print("📄 详情页链接提取测试:")
    detail_links = spider.detail_extractor.extract_links(resp)
    detail_urls = [link.url for link in detail_links]
    
    print(f"   ✓ 提取到 {len(detail_urls)} 个详情页链接")
    for i, url in enumerate(detail_urls[:5], 1):
        print(f"   {i}. {url}")
    if len(detail_urls) > 5:
        print(f"   ... 还有 {len(detail_urls) - 5} 个链接")
    
    # 测试导航链接提取
    print("\n🧭 导航页面链接提取测试:")
    nav_links = spider.same_domain_extractor.extract_links(resp)
    nav_urls = [link.url for link in nav_links]
    
    print(f"   ✓ 提取到 {len(nav_urls)} 个导航链接")
    for i, url in enumerate(nav_urls, 1):
        print(f"   {i}. {url}")
    
    # 测试 parse 方法生成的请求
    print("\n🎯 Spider.parse 方法测试:")
    resp = fake_response("https://www.aisixiang.com/thinktank/ZhengZhenduo.html", real_html, meta={"depth": 0})
    requests = list(spider.parse(resp))
    
    detail_requests = [req for req in requests if DETAIL_RE.match(req.url)]
    nav_requests = [req for req in requests if not DETAIL_RE.match(req.url)]
    
    print(f"   ✓ 生成 {len(detail_requests)} 个详情页请求")
    print(f"   ✓ 生成 {len(nav_requests)} 个导航页请求")
    print(f"   ✓ 总计 {len(requests)} 个请求")
    
    # 验证深度传递
    depths = [req.meta.get("depth", "未设置") for req in requests]
    print(f"   ✓ 请求深度: {set(depths)}")
    
    return detail_urls, nav_urls, requests


def test_regex_patterns():
    """测试正则表达式模式"""
    print("\n🔬 正则表达式模式测试:")
    print("=" * 60)
    
    test_cases = [
        ("https://www.aisixiang.com/data/21616.html", True, "标准详情页"),
        ("https://www.aisixiang.com/data/123.html", True, "短ID详情页"),
        ("https://www.aisixiang.com/thinktank/ZhengZhenduo.html", False, "专栏页"),
        ("https://www.aisixiang.com/login", False, "登录页"),
        ("https://www.aisixiang.com/", False, "首页"),
        ("https://external.com/data/123.html", False, "外域详情页"),
        ("/data/relative.html", False, "相对链接"),
    ]
    
    for url, should_match, desc in test_cases:
        matches = bool(DETAIL_RE.match(url))
        status = "✓" if matches == should_match else "✗"
        print(f"   {status} {desc}: {url} -> {matches}")
        if matches != should_match:
            print(f"      ❌ 预期: {should_match}, 实际: {matches}")


if __name__ == "__main__":
    print("🧪 开始导航页面链接提取测试")
    print("🌐 测试页面: https://www.aisixiang.com/thinktank/ZhengZhenduo.html")
    print()
    
    # 测试正则模式
    test_regex_patterns()
    
    # 测试实际链接提取
    detail_urls, nav_urls, requests = test_real_navigation_page()
    
    print("\n📊 测试总结:")
    print("=" * 60)
    print(f"✓ 详情页链接提取: {len(detail_urls)} 个")
    print(f"✓ 导航链接提取: {len(nav_urls)} 个") 
    print(f"✓ 生成爬取请求: {len(requests)} 个")
    print("\n🎉 所有测试完成!")
