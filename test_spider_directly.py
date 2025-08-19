#!/usr/bin/env python3
"""Direct spider test to see what happens with navigation page parsing"""
import sys
import os
from pathlib import Path

# Setup paths
ROOT = Path(__file__).resolve().parents[0]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

import requests
from scrapy.http import HtmlResponse, Request
from aisixiang_crawler.spiders.aisixiang_spider import AisixiangSpider

def test_spider_parse():
    url = "https://www.aisixiang.com/thinktank/ZhengZhenduo.html"
    
    # Fetch the page
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
    }
    
    print(f"Fetching: {url}")
    response = requests.get(url, headers=headers)
    response.raise_for_status()
    
    # Create spider and response
    spider = AisixiangSpider(allowed_depth=1)
    request = Request(url=url, meta={"depth": 0})
    scrapy_response = HtmlResponse(
        url=url, 
        request=request, 
        body=response.content, 
        encoding="utf-8"
    )
    
    print(f"\nTesting spider.parse() with depth=0, allowed_depth={spider.allowed_depth}")
    print("=" * 70)
    
    # Call spider parse method
    requests_generated = list(spider.parse(scrapy_response))
    
    print(f"Generated {len(requests_generated)} requests:")
    
    detail_requests = []
    nav_requests = []
    
    for i, req in enumerate(requests_generated):
        depth = req.meta.get('depth', 'NO_DEPTH')
        if '/data/' in req.url:
            detail_requests.append(req)
            print(f"{i+1:2d}. DETAIL (depth={depth}): {req.url}")
        else:
            nav_requests.append(req)
            print(f"{i+1:2d}. NAV    (depth={depth}): {req.url}")
    
    print(f"\nSummary:")
    print(f"- Detail page requests: {len(detail_requests)}")
    print(f"- Navigation requests: {len(nav_requests)}")
    
    # Test a detail page request
    if detail_requests:
        print(f"\nTesting detail page parsing...")
        detail_req = detail_requests[0]
        print(f"Testing: {detail_req.url}")
        
        # Fetch detail page
        detail_response = requests.get(detail_req.url, headers=headers)
        detail_scrapy_response = HtmlResponse(
            url=detail_req.url,
            request=detail_req,
            body=detail_response.content,
            encoding="utf-8"
        )
        
        # Parse detail page
        detail_results = list(spider.parse(detail_scrapy_response))
        print(f"Detail page generated {len(detail_results)} results")
        for result in detail_results:
            if hasattr(result, 'article_id'):
                print(f"- Article: {result.article_id} - {result.title}")

if __name__ == "__main__":
    test_spider_parse()