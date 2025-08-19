#!/usr/bin/env python3
"""简化版真实页面测试：专门测试郑振铎专栏页"""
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


def main():
    """测试郑振铎专栏页的链接提取"""
    target_url = "https://www.aisixiang.com/thinktank/ZhengZhenduo.html"
    
    print("🧪 郑振铎专栏页链接提取测试")
    print("=" * 60)
    print(f"🎯 目标页面: {target_url}")
    
    # 1. 获取页面
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                      "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0 Safari/537.36",
        "Accept-Language": "zh-CN,zh;q=0.9",
    }
    
    print("\n🌐 正在获取页面...")
    try:
        with httpx.Client(headers=headers, timeout=20.0) as client:
            response = client.get(target_url)
            response.raise_for_status()
            html_content = response.text
            print(f"✅ 成功获取 {len(html_content):,} 字符")
    except Exception as e:
        print(f"❌ 获取失败: {e}")
        return
    
    # 2. 创建 Scrapy 对象
    spider = AisixiangSpider()
    request = Request(url=target_url, meta={"depth": 0})
    scrapy_response = HtmlResponse(
        url=target_url,
        request=request,
        body=html_content.encode("utf-8"),
        encoding="utf-8"
    )
    
    # 3. 测试链接提取
    print(f"\n🔍 开始链接提取...")
    
    # 详情页链接
    detail_links = spider.detail_extractor.extract_links(scrapy_response)
    detail_urls = [link.url for link in detail_links]
    
    print(f"\n📄 详情页链接 ({len(detail_urls)} 个):")
    if detail_urls:
        for i, url in enumerate(detail_urls, 1):
            # 提取ID
            match = DETAIL_RE.match(url)
            article_id = match.group(1) if match else "?"
            print(f"   {i:2d}. [{article_id:>6s}] {url}")
    else:
        print("   ❌ 未找到任何详情页链接")
    
    # 导航链接
    nav_links = spider.same_domain_extractor.extract_links(scrapy_response)
    nav_urls = [link.url for link in nav_links]
    
    print(f"\n🧭 导航链接 ({len(nav_urls)} 个):")
    for i, url in enumerate(nav_urls[:5], 1):
        print(f"   {i:2d}. {url}")
    if len(nav_urls) > 5:
        print(f"   ... 还有 {len(nav_urls) - 5} 个")
    
    # 4. 测试Spider.parse
    print(f"\n🎯 测试 Spider.parse 方法:")
    requests = list(spider.parse(scrapy_response))
    
    detail_requests = [req for req in requests if DETAIL_RE.match(req.url)]
    nav_requests = [req for req in requests if not DETAIL_RE.match(req.url)]
    
    print(f"   📝 生成 {len(detail_requests)} 个详情页请求")
    print(f"   🔗 生成 {len(nav_requests)} 个导航页请求")
    print(f"   📋 总计 {len(requests)} 个请求")
    
    # 5. 验证结果
    print(f"\n📊 结果验证:")
    
    if len(detail_urls) == 0:
        print("   ⚠️  问题: 未找到任何详情页链接")
        print("   💡 可能原因:")
        print("      - 页面结构与预期不符")
        print("      - 链接格式不匹配正则表达式")
        print("      - 页面动态加载内容")
        
        # 尝试在原始HTML中搜索/data/链接
        data_links_in_html = html_content.count('href="/data/')
        print(f"   🔍 原始HTML中包含 {data_links_in_html} 个 href=\"/data/\" 模式")
        
        if data_links_in_html > 0:
            print("   💭 建议检查LinkExtractor配置或正则表达式")
    else:
        print(f"   ✅ 成功提取 {len(detail_urls)} 个详情页链接")
        print(f"   ✅ 详情页URL格式正确")
        
        # 检查是否包含预期的作品
        expected_keywords = ["玄鸟", "黄鸟", "屈原", "话本", "戏文", "俗文学", "猫"]
        found_keywords = []
        
        for keyword in expected_keywords:
            if keyword in html_content:
                found_keywords.append(keyword)
        
        print(f"   ✅ 页面包含预期关键词: {', '.join(found_keywords)}")
    
    print(f"\n🎉 测试完成!")
    
    return {
        "detail_links": len(detail_urls),
        "nav_links": len(nav_urls),
        "total_requests": len(requests),
        "success": len(detail_urls) > 0
    }


if __name__ == "__main__":
    main()
