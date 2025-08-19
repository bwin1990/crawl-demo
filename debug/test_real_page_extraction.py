#!/usr/bin/env python3
"""真实页面URL提取测试：访问实际网站验证链接识别能力"""
import os
import sys
from pathlib import Path
import time

# 确保能导入我们的包
ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

import httpx
from scrapy.http import HtmlResponse, Request
from aisixiang_crawler.spiders.aisixiang_spider import AisixiangSpider, DETAIL_RE


def fetch_real_page(url: str, timeout: float = 20.0) -> str:
    """获取真实页面内容"""
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                      "AppleWebKit/537.36 (KHTML, like Gecko) "
                      "Chrome/126.0 Safari/537.36",
        "Accept-Language": "zh-CN,zh;q=0.9",
    }
    
    print(f"🌐 正在访问: {url}")
    with httpx.Client(follow_redirects=True, headers=headers, timeout=timeout) as client:
        try:
            response = client.get(url)
            response.raise_for_status()
            print(f"✅ 成功获取页面 (状态码: {response.status_code}, 长度: {len(response.text)} 字符)")
            return response.text
        except Exception as e:
            print(f"❌ 获取页面失败: {e}")
            raise


def create_scrapy_response(url: str, html_content: str, depth: int = 0) -> HtmlResponse:
    """将真实HTML转换为Scrapy Response对象"""
    request = Request(url=url, meta={"depth": depth})
    response = HtmlResponse(
        url=url, 
        request=request, 
        body=html_content.encode("utf-8"), 
        encoding="utf-8"
    )
    return response


def test_real_page_link_extraction(target_url: str):
    """测试真实页面的链接提取"""
    print("🧪 开始真实页面链接提取测试")
    print("=" * 80)
    
    # 1. 获取真实页面
    try:
        html_content = fetch_real_page(target_url)
    except Exception as e:
        print(f"❌ 无法获取页面，测试终止: {e}")
        return None
    
    # 2. 创建Spider和Response
    spider = AisixiangSpider(allowed_depth=2)
    response = create_scrapy_response(target_url, html_content, depth=0)
    
    print(f"\n📄 页面信息:")
    print(f"   URL: {target_url}")
    print(f"   长度: {len(html_content):,} 字符")
    print(f"   编码: {response.encoding}")
    
    # 3. 测试详情页链接提取
    print(f"\n🔍 详情页链接提取测试:")
    detail_links = spider.detail_extractor.extract_links(response)
    detail_urls = [link.url for link in detail_links]
    
    print(f"   ✓ 找到 {len(detail_urls)} 个详情页链接")
    if detail_urls:
        print("   📝 详情页链接示例:")
        for i, url in enumerate(detail_urls[:10], 1):
            # 提取文章ID
            match = DETAIL_RE.match(url)
            article_id = match.group(1) if match else "未知"
            print(f"      {i:2d}. ID={article_id} -> {url}")
        
        if len(detail_urls) > 10:
            print(f"      ... 还有 {len(detail_urls) - 10} 个链接")
    else:
        print("   ⚠️  未找到任何详情页链接")
    
    # 4. 测试导航链接提取
    print(f"\n🧭 导航链接提取测试:")
    nav_links = spider.same_domain_extractor.extract_links(response)
    nav_urls = [link.url for link in nav_links]
    
    print(f"   ✓ 找到 {len(nav_urls)} 个导航链接")
    if nav_urls:
        print("   🔗 导航链接示例:")
        for i, url in enumerate(nav_urls[:8], 1):
            print(f"      {i:2d}. {url}")
        
        if len(nav_urls) > 8:
            print(f"      ... 还有 {len(nav_urls) - 8} 个链接")
    
    # 5. 测试Spider.parse完整流程
    print(f"\n🎯 Spider.parse 完整测试:")
    requests = list(spider.parse(response))
    
    detail_requests = [req for req in requests if DETAIL_RE.match(req.url)]
    nav_requests = [req for req in requests if not DETAIL_RE.match(req.url)]
    
    print(f"   ✓ 生成 {len(detail_requests)} 个详情页请求")
    print(f"   ✓ 生成 {len(nav_requests)} 个导航页请求")
    print(f"   ✓ 总计 {len(requests)} 个请求")
    
    # 验证深度设置
    depths = [req.meta.get("depth", "未设置") for req in requests]
    depth_counts = {}
    for d in depths:
        depth_counts[d] = depth_counts.get(d, 0) + 1
    print(f"   ✓ 深度分布: {dict(depth_counts)}")
    
    # 6. 分析页面特征
    print(f"\n📊 页面特征分析:")
    
    # 检查常见元素
    content_lower = html_content.lower()
    features = {
        "包含论文列表": "论文" in content_lower or "paper" in content_lower,
        "包含著作列表": "著作" in content_lower or "著作" in html_content,
        "包含随笔列表": "随笔" in content_lower,
        "包含data链接": "/data/" in html_content,
        "包含作者信息": "作者" in content_lower or "author" in content_lower,
        "包含专栏信息": "专栏" in content_lower or "thinktank" in content_lower,
    }
    
    for feature, exists in features.items():
        status = "✓" if exists else "✗"
        print(f"   {status} {feature}")
    
    return {
        "url": target_url,
        "detail_links": detail_urls,
        "nav_links": nav_urls,
        "total_requests": len(requests),
        "detail_requests": len(detail_requests),
        "nav_requests": len(nav_requests),
        "features": features,
    }


def test_multiple_pages():
    """测试多个不同类型的页面"""
    test_pages = [
        {
            "url": "https://www.aisixiang.com/thinktank/ZhengZhenduo.html",
            "name": "郑振铎专栏页",
            "expected_detail_links": 5,  # 预期至少5个详情页链接
        },
        {
            "url": "https://www.aisixiang.com/",
            "name": "网站首页",
            "expected_detail_links": 1,  # 首页可能有推荐文章
        },
        {
            "url": "https://www.aisixiang.com/thinktank/",
            "name": "思想库列表页",
            "expected_detail_links": 0,  # 列表页主要是导航链接
        },
    ]
    
    results = []
    
    for page_info in test_pages:
        print(f"\n{'='*80}")
        print(f"🧪 测试页面: {page_info['name']}")
        print(f"🌐 URL: {page_info['url']}")
        
        try:
            result = test_real_page_link_extraction(page_info['url'])
            if result:
                results.append(result)
                
                # 验证预期
                actual_links = len(result['detail_links'])
                expected_links = page_info['expected_detail_links']
                
                if actual_links >= expected_links:
                    print(f"✅ 符合预期: 找到 {actual_links} 个详情页链接 (预期 ≥{expected_links})")
                else:
                    print(f"⚠️  低于预期: 找到 {actual_links} 个详情页链接 (预期 ≥{expected_links})")
            
            # 避免请求过快
            time.sleep(2)
            
        except Exception as e:
            print(f"❌ 测试失败: {e}")
            continue
    
    return results


if __name__ == "__main__":
    print("🌐 真实页面URL提取测试工具")
    print("🎯 目标: 验证爬虫对真实网站的链接识别能力")
    print()
    
    # 可以选择单页面测试或多页面测试
    import sys
    
    if len(sys.argv) > 1:
        # 命令行指定URL
        target_url = sys.argv[1]
        print(f"🔍 单页面测试模式")
        result = test_real_page_link_extraction(target_url)
    else:
        # 多页面测试
        print(f"🔍 多页面测试模式")
        results = test_multiple_pages()
        
        # 打印总结
        print(f"\n{'='*80}")
        print(f"📈 测试总结:")
        for i, result in enumerate(results, 1):
            print(f"   {i}. {result['url']}")
            print(f"      详情页链接: {len(result['detail_links'])} 个")
            print(f"      导航链接: {len(result['nav_links'])} 个")
    
    print(f"\n🎉 测试完成!")
