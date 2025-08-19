#!/usr/bin/env python3
"""端到端测试：从郑振铎专栏页发现链接到抓取详情页"""
import os
import sys
import tempfile
import time
from pathlib import Path

# 确保能导入我们的包
ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

import httpx
from scrapy.http import HtmlResponse, Request
from aisixiang_crawler.spiders.aisixiang_spider import AisixiangSpider, DETAIL_RE
from aisixiang_crawler.pipelines import MarkdownPipeline


def fetch_page(url: str) -> str:
    """获取页面内容"""
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                      "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0 Safari/537.36",
        "Accept-Language": "zh-CN,zh;q=0.9",
    }
    
    with httpx.Client(headers=headers, timeout=20.0) as client:
        response = client.get(url)
        response.raise_for_status()
        return response.text


def create_response(url: str, html: str, depth: int = 0) -> HtmlResponse:
    """创建Scrapy Response"""
    request = Request(url=url, meta={"depth": depth})
    return HtmlResponse(url=url, request=request, body=html.encode("utf-8"), encoding="utf-8")


def test_end_to_end_workflow(navigation_url: str, max_detail_pages: int = 3):
    """端到端工作流测试"""
    print("🔄 端到端工作流测试")
    print("=" * 80)
    print(f"🎯 起始页: {navigation_url}")
    print(f"📄 最大详情页测试数: {max_detail_pages}")
    
    with tempfile.TemporaryDirectory() as temp_dir:
        print(f"📁 临时输出目录: {temp_dir}")
        
        # 1. 获取导航页并提取链接
        print(f"\n📥 步骤1: 获取导航页面...")
        try:
            nav_html = fetch_page(navigation_url)
            print(f"✅ 成功获取导航页 ({len(nav_html):,} 字符)")
        except Exception as e:
            print(f"❌ 获取导航页失败: {e}")
            return
        
        # 2. 解析导航页，提取详情页链接
        print(f"\n🔍 步骤2: 提取详情页链接...")
        spider = AisixiangSpider()
        nav_response = create_response(navigation_url, nav_html, depth=0)
        
        detail_links = spider.detail_extractor.extract_links(nav_response)
        detail_urls = [link.url for link in detail_links]
        
        print(f"✅ 找到 {len(detail_urls)} 个详情页链接")
        for i, url in enumerate(detail_urls[:5], 1):
            match = DETAIL_RE.match(url)
            article_id = match.group(1) if match else "?"
            print(f"   {i}. [{article_id}] {url}")
        
        if len(detail_urls) > 5:
            print(f"   ... 还有 {len(detail_urls) - 5} 个")
        
        if not detail_urls:
            print(f"❌ 未找到详情页链接，测试终止")
            return
        
        # 3. 设置Pipeline
        print(f"\n⚙️ 步骤3: 设置Pipeline...")
        
        class MockCrawler:
            class Settings(dict):
                def get(self, key, default=None):
                    return super().get(key, default)
                def getbool(self, key, default=False):
                    return bool(super().get(key, default))
            
            def __init__(self, output_dir):
                self.settings = self.Settings({
                    "AISIXIANG_OUTPUT_DIR": output_dir,
                    "AISIXIANG_OVERWRITE": True,
                    "AISIXIANG_WRITE_INDEX": True,
                })
        
        crawler = MockCrawler(temp_dir)
        pipeline = MarkdownPipeline.from_crawler(crawler)
        pipeline.open_spider(spider)
        
        # 4. 逐个抓取详情页
        print(f"\n📖 步骤4: 抓取详情页内容...")
        
        successful_extractions = 0
        total_attempts = min(len(detail_urls), max_detail_pages)
        
        for i, detail_url in enumerate(detail_urls[:max_detail_pages], 1):
            print(f"\n   📄 {i}/{total_attempts}: {detail_url}")
            
            try:
                # 获取详情页
                detail_html = fetch_page(detail_url)
                print(f"      ✅ 获取成功 ({len(detail_html):,} 字符)")
                
                # 解析详情页
                detail_response = create_response(detail_url, detail_html)
                items = list(spider.parse_detail(detail_response))
                
                if items:
                    item = items[0]
                    print(f"      ✅ 解析成功: {item.title[:30]}...")
                    print(f"      📝 正文长度: {len(item.markdown):,} 字符")
                    
                    # 保存到Pipeline
                    pipeline.process_item(item, spider)
                    successful_extractions += 1
                    print(f"      💾 保存成功")
                else:
                    print(f"      ❌ 解析失败: 未生成文章项")
                
                # 避免请求过快
                time.sleep(1)
                
            except Exception as e:
                print(f"      ❌ 处理失败: {e}")
        
        pipeline.close_spider(spider)
        
        # 5. 验证结果
        print(f"\n✅ 步骤5: 验证输出结果...")
        
        output_path = Path(temp_dir)
        md_files = list(output_path.glob("*.md"))
        index_file = output_path / "index.jsonl"
        
        print(f"   📄 生成Markdown文件: {len(md_files)} 个")
        print(f"   📋 索引文件: {'存在' if index_file.exists() else '缺失'}")
        
        if md_files:
            total_size = sum(f.stat().st_size for f in md_files)
            avg_size = total_size / len(md_files)
            print(f"   📊 总大小: {total_size:,} 字节")
            print(f"   📊 平均大小: {avg_size:,.0f} 字节")
            
            print(f"\n   📁 生成的文件:")
            for md_file in md_files:
                size = md_file.stat().st_size
                print(f"      {md_file.name} ({size:,} 字节)")
        
        # 6. 验证文件内容
        if md_files:
            print(f"\n🔍 步骤6: 验证文件质量...")
            sample_file = md_files[0]
            content = sample_file.read_text(encoding='utf-8')
            
            # 检查Front Matter
            has_front_matter = content.startswith('---')
            front_matter_fields = ['title:', 'author:', 'source_url:', 'id:', 'language:']
            valid_fields = sum(1 for field in front_matter_fields if field in content)
            
            print(f"   📋 Front Matter: {'存在' if has_front_matter else '缺失'}")
            print(f"   📋 必要字段: {valid_fields}/{len(front_matter_fields)}")
            
            # 检查正文
            if '---' in content:
                body_start = content.find('---', 3) + 3
                body = content[body_start:].strip()
                print(f"   📝 正文长度: {len(body):,} 字符")
                
                if len(body) > 100:
                    print(f"   ✅ 正文内容充足")
                else:
                    print(f"   ⚠️  正文内容较少")
            
            # 显示内容预览
            print(f"\n   📖 内容预览:")
            lines = content.split('\n')
            for i, line in enumerate(lines[:10]):
                print(f"      {i+1:2d}: {line[:60]}{'...' if len(line) > 60 else ''}")
        
        # 7. 测试总结
        print(f"\n{'='*80}")
        print(f"📊 测试总结:")
        print(f"   🔗 发现详情页链接: {len(detail_urls)} 个")
        print(f"   🎯 尝试抓取: {total_attempts} 个")
        print(f"   ✅ 成功抓取: {successful_extractions} 个")
        print(f"   📄 生成文件: {len(md_files)} 个")
        print(f"   📋 成功率: {successful_extractions/total_attempts*100:.1f}%")
        
        if successful_extractions > 0:
            print(f"   🎉 端到端测试通过!")
        else:
            print(f"   ❌ 端到端测试失败!")
        
        return {
            "navigation_url": navigation_url,
            "detail_links_found": len(detail_urls),
            "attempts": total_attempts,
            "successful": successful_extractions,
            "files_generated": len(md_files),
            "success_rate": successful_extractions/total_attempts if total_attempts > 0 else 0,
        }


if __name__ == "__main__":
    print("🔄 端到端测试工具")
    print("🎯 从导航页发现链接到抓取详情页的完整流程测试")
    print()
    
    # 测试郑振铎专栏页
    navigation_url = "https://www.aisixiang.com/thinktank/ZhengZhenduo.html"
    result = test_end_to_end_workflow(navigation_url, max_detail_pages=3)
    
    print(f"\n🎉 测试完成!")
