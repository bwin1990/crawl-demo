#!/usr/bin/env python3
"""Debug link extraction from zhengzhenduo page"""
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
from scrapy.linkextractors import LinkExtractor
import re

# Same regex as spider
DETAIL_RE = re.compile(r"^https?://www\.aisixiang\.com/data/(\d+)\.html$")

def test_link_extraction():
    url = "https://www.aisixiang.com/thinktank/ZhengZhenduo.html"
    
    # Fetch the page
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
    }
    
    print(f"Fetching: {url}")
    response = requests.get(url, headers=headers)
    response.raise_for_status()
    
    # Create scrapy response
    request = Request(url=url)
    scrapy_response = HtmlResponse(
        url=url, 
        request=request, 
        body=response.content, 
        encoding="utf-8"
    )
    
    # Test link extractors
    detail_extractor = LinkExtractor(allow=DETAIL_RE)
    same_domain_extractor = LinkExtractor(
        allow=r"^https?://www\.aisixiang\.com/", 
        deny=(r"/data/\d+\.html",)
    )
    
    print("\n=== DETAIL LINKS ===")
    detail_links = detail_extractor.extract_links(scrapy_response)
    print(f"Found {len(detail_links)} detail links:")
    for i, link in enumerate(detail_links[:10]):  # Show first 10
        article_id = re.search(r"/data/(\d+)\.html", link.url)
        id_str = article_id.group(1) if article_id else "NO_ID"
        print(f"{i+1:2d}. {id_str} -> {link.url}")
    
    print("\n=== NAVIGATION LINKS ===")  
    nav_links = same_domain_extractor.extract_links(scrapy_response)
    print(f"Found {len(nav_links)} navigation links:")
    for i, link in enumerate(nav_links[:5]):  # Show first 5
        print(f"{i+1:2d}. {link.url}")
    
    print(f"\n=== REGEX TEST ===")
    test_urls = [
        "https://www.aisixiang.com/data/165317.html",
        "/data/165317.html",
        "www.aisixiang.com/data/165317.html"
    ]
    for url in test_urls:
        match = DETAIL_RE.match(url)
        print(f"{url:50} -> {bool(match)}")

if __name__ == "__main__":
    test_link_extraction()