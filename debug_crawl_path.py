#!/usr/bin/env python3
"""Debug script to trace the exact crawl path"""
import sys
from pathlib import Path

# Setup paths
ROOT = Path(__file__).resolve().parents[0]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

import requests
from scrapy.http import HtmlResponse, Request
from aisixiang_crawler.spiders.aisixiang_spider import AisixiangSpider

def trace_crawl_path():
    """Trace the exact crawl path from ZhengZhenduo page"""
    start_url = "https://www.aisixiang.com/thinktank/ZhengZhenduo.html"
    spider = AisixiangSpider(allowed_depth=1)  # depth=1 to limit scope
    
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
    }
    
    print(f"🎯 Starting from: {start_url}")
    print(f"📏 Allowed depth: {spider.allowed_depth}")
    print("=" * 80)
    
    # Fetch and parse start page
    response = requests.get(start_url, headers=headers)
    response.raise_for_status()
    
    request = Request(url=start_url, meta={"depth": 0})
    scrapy_response = HtmlResponse(
        url=start_url,
        request=request,
        body=response.content,
        encoding="utf-8"
    )
    
    # Parse the start page
    print(f"\n📄 PARSING START PAGE (depth=0): {start_url}")
    requests_from_start = list(spider.parse(scrapy_response))
    
    detail_requests = [r for r in requests_from_start if '/data/' in r.url]
    nav_requests = [r for r in requests_from_start if '/data/' not in r.url]
    
    print(f"📊 Generated from start page:")
    print(f"   - Detail requests: {len(detail_requests)}")
    print(f"   - Navigation requests: {len(nav_requests)}")
    
    print(f"\n🎯 DETAIL REQUESTS FROM START PAGE:")
    for i, req in enumerate(detail_requests[:5]):  # Show first 5
        article_id = req.url.split('/data/')[1].split('.html')[0]
        depth = req.meta.get('depth', 'NO_DEPTH')
        print(f"   {i+1:2d}. {article_id} (depth={depth}): {req.url}")
    
    print(f"\n🧭 NAVIGATION REQUESTS FROM START PAGE:")
    for i, req in enumerate(nav_requests[:5]):  # Show first 5
        depth = req.meta.get('depth', 'NO_DEPTH')
        print(f"   {i+1:2d}. (depth={depth}): {req.url}")
    
    # Now test one navigation page to see what it generates
    if nav_requests:
        nav_url = nav_requests[0].url
        nav_depth = nav_requests[0].meta.get('depth', 1)
        
        print(f"\n📄 TESTING NAVIGATION PAGE (depth={nav_depth}): {nav_url}")
        
        try:
            nav_response = requests.get(nav_url, headers=headers, timeout=10)
            nav_response.raise_for_status()
            
            nav_scrapy_response = HtmlResponse(
                url=nav_url,
                request=Request(url=nav_url, meta={"depth": nav_depth}),
                body=nav_response.content,
                encoding="utf-8"
            )
            
            requests_from_nav = list(spider.parse(nav_scrapy_response))
            nav_detail_requests = [r for r in requests_from_nav if '/data/' in r.url]
            
            print(f"📊 Generated from navigation page:")
            print(f"   - Detail requests: {len(nav_detail_requests)}")
            
            if nav_detail_requests:
                print(f"\n🎯 DETAIL REQUESTS FROM NAVIGATION PAGE:")
                for i, req in enumerate(nav_detail_requests[:5]):
                    article_id = req.url.split('/data/')[1].split('.html')[0]
                    depth = req.meta.get('depth', 'NO_DEPTH')
                    print(f"   {i+1:2d}. {article_id} (depth={depth}): {req.url}")
                    
        except Exception as e:
            print(f"❌ Error fetching navigation page: {e}")

if __name__ == "__main__":
    trace_crawl_path()