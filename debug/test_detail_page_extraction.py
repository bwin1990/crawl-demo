#!/usr/bin/env python3
"""详情页抓取测试：验证文章内容提取和Markdown生成"""
import os
import sys
import tempfile
import json
from pathlib import Path

# 确保能导入我们的包
ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

import httpx
from scrapy.http import HtmlResponse, Request
from aisixiang_crawler.spiders.aisixiang_spider import AisixiangSpider
from aisixiang_crawler.pipelines import MarkdownPipeline
from aisixiang_crawler.items import ArticleItem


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


def create_scrapy_response(url: str, html_content: str) -> HtmlResponse:
    """创建Scrapy Response对象"""
    request = Request(url=url, meta={"depth": 0})
    return HtmlResponse(
        url=url,
        request=request,
        body=html_content.encode("utf-8"),
        encoding="utf-8"
    )


def test_detail_page_extraction(detail_url: str, output_dir: str = None):
    """测试单个详情页的内容提取"""
    print(f"🧪 详情页抓取测试")
    print("=" * 70)
    print(f"🎯 目标: {detail_url}")
    
    # 1. 获取页面
    print(f"\n📥 获取页面内容...")
    try:
        html_content = fetch_page(detail_url)
        print(f"✅ 成功获取 {len(html_content):,} 字符")
    except Exception as e:
        print(f"❌ 获取失败: {e}")
        return None
    
    # 2. 创建Spider并解析
    print(f"\n🕷️ 开始内容解析...")
    spider = AisixiangSpider()
    response = create_scrapy_response(detail_url, html_content)
    
    # 解析详情页
    items = list(spider.parse_detail(response))
    
    if not items:
        print(f"❌ 未能解析出任何文章项")
        return None
    
    if len(items) > 1:
        print(f"⚠️  解析出 {len(items)} 个文章项，预期为1个")
    
    item = items[0]
    print(f"✅ 成功解析文章项")
    
    # 3. 显示解析结果
    print(f"\n📄 文章信息:")
    print(f"   ID: {item.article_id}")
    print(f"   标题: {item.title}")
    print(f"   作者: {', '.join(item.authors) if item.authors else '未知'}")
    print(f"   日期: {item.date or '未知'}")
    print(f"   URL: {item.url}")
    print(f"   正文长度: {len(item.markdown):,} 字符")
    
    # 显示正文预览
    if item.markdown:
        preview = item.markdown[:300].replace('\n', ' ')
        print(f"   正文预览: {preview}...")
    else:
        print(f"   ⚠️  正文为空")
    
    # 4. 测试Pipeline保存
    if output_dir:
        print(f"\n💾 测试Pipeline保存...")
        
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
        
        crawler = MockCrawler(output_dir)
        pipeline = MarkdownPipeline.from_crawler(crawler)
        pipeline.open_spider(spider)
        
        try:
            pipeline.process_item(item, spider)
            pipeline.close_spider(spider)
            
            # 检查生成的文件
            output_path = Path(output_dir)
            md_files = list(output_path.glob("*.md"))
            index_file = output_path / "index.jsonl"
            
            print(f"✅ Pipeline保存成功")
            print(f"   生成文件: {len(md_files)} 个.md文件")
            print(f"   索引文件: {'存在' if index_file.exists() else '不存在'}")
            
            if md_files:
                md_file = md_files[0]
                file_size = md_file.stat().st_size
                print(f"   文件路径: {md_file}")
                print(f"   文件大小: {file_size:,} 字节")
                
                # 读取并验证文件内容
                content = md_file.read_text(encoding='utf-8')
                lines = content.split('\n')
                
                # 检查Front Matter
                if content.startswith('---'):
                    front_matter_end = content.find('---', 3)
                    if front_matter_end > 0:
                        front_matter = content[4:front_matter_end]
                        print(f"   ✅ 包含Front Matter ({len(front_matter)} 字符)")
                        
                        # 检查关键字段
                        for field in ['title:', 'author:', 'source_url:', 'id:']:
                            if field in front_matter:
                                print(f"      ✓ {field}")
                            else:
                                print(f"      ✗ {field}")
                    else:
                        print(f"   ⚠️  Front Matter格式异常")
                else:
                    print(f"   ❌ 缺少Front Matter")
                
                return {
                    "success": True,
                    "item": item,
                    "file_path": str(md_file),
                    "file_size": file_size,
                    "has_front_matter": content.startswith('---'),
                }
        
        except Exception as e:
            print(f"❌ Pipeline保存失败: {e}")
            return None
    
    return {
        "success": True,
        "item": item,
        "file_path": None,
        "file_size": len(item.markdown),
        "has_front_matter": False,
    }


def test_multiple_detail_pages():
    """测试多个详情页"""
    test_urls = [
        "https://www.aisixiang.com/data/21616.html",  # 张五常：中国的经济制度（上）
        # 可以添加更多测试URL
    ]
    
    with tempfile.TemporaryDirectory() as temp_dir:
        print(f"🗂️  临时输出目录: {temp_dir}")
        results = []
        
        for i, url in enumerate(test_urls, 1):
            print(f"\n{'='*70}")
            print(f"📄 测试 {i}/{len(test_urls)}: {url}")
            
            try:
                result = test_detail_page_extraction(url, temp_dir)
                if result:
                    results.append(result)
                    print(f"✅ 测试通过")
                else:
                    print(f"❌ 测试失败")
            except Exception as e:
                print(f"❌ 测试异常: {e}")
        
        # 总结
        print(f"\n{'='*70}")
        print(f"📊 测试总结:")
        print(f"   总测试数: {len(test_urls)}")
        print(f"   成功数: {len(results)}")
        print(f"   失败数: {len(test_urls) - len(results)}")
        
        if results:
            total_size = sum(r['file_size'] for r in results)
            avg_size = total_size / len(results)
            print(f"   平均文件大小: {avg_size:,.0f} 字节")
        
        # 显示生成的文件
        output_path = Path(temp_dir)
        md_files = list(output_path.glob("*.md"))
        if md_files:
            print(f"\n📁 生成的文件:")
            for md_file in md_files:
                size = md_file.stat().st_size
                print(f"   {md_file.name} ({size:,} 字节)")
        
        return results


if __name__ == "__main__":
    print("🧪 详情页抓取测试工具")
    print("🎯 验证文章内容提取和Markdown生成功能")
    print()
    
    import sys
    
    if len(sys.argv) > 1:
        # 单页面测试
        detail_url = sys.argv[1]
        with tempfile.TemporaryDirectory() as temp_dir:
            result = test_detail_page_extraction(detail_url, temp_dir)
            if result and result['file_path']:
                print(f"\n📖 查看生成的文件:")
                print(f"   {result['file_path']}")
    else:
        # 多页面测试
        results = test_multiple_detail_pages()
    
    print(f"\n🎉 测试完成!")
