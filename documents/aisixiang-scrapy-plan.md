## 方案规划：Scrapy + trafilatura 抓取 aisixiang.com 到 Markdown

### 1. 目标与范围
- **目标**：从 `aisixiang.com` 的文章详情页抽取正文与关键元数据，清洗并输出为本地 Markdown 文件，带 YAML Front Matter，便于后续索引与知识库接入。
- **示例目标页**：[`https://www.aisixiang.com/data/21616.html`](https://www.aisixiang.com/data/21616.html)
- **范围**：
  - 优先采集路径前缀为 `/data/` 的文章页（形如 `/data/\d+\.html`）。
  - 种子可来自栏目页、文章页底部“相同作者/主题阅读”等内链，做有界 BFS。
  - 初期不处理需要 JS 渲染的复杂页面（站点大多为静态）。

### 2. 技术栈与关键依赖
- **Scrapy**：工程化抓取、并发控制、去重、重试、断点与管线化处理。
- **trafilatura**：鲁棒的正文抽取器，直接输出 Markdown 或 JSON 元数据。
- **python-slugify/自定义 slug**：安全文件名生成。
- 可选：`scrapy-redis`（分布式/断点扩展），`scrapy-splash/playwright`（若未来遇动态页）。

### 3. 抓取策略与礼貌性设置
- **域名限制**：仅 `www.aisixiang.com`。
- **URL 过滤**：正则 `^https://www\.aisixiang\.com/data/\d+\.html$` 作为详情页白名单。
- **限速与自适应**：开启 `AUTOTHROTTLE=True`，初始并发 1–2，`DOWNLOAD_DELAY=1.5–3.5s` 随机抖动；失败指数退避重试最多 3 次。
- **请求头**：合理 UA、Accept-Language 等；遵守 `robots.txt`。
- **去重与断点**：
  - 使用 Scrapy 原生去重（指纹）+ 本地持久化“已抓取”URL 集合（例如 SQLite/JSONL）。
  - 对文件命名使用文章 ID，天然去重与幂等覆盖。

### 4. 工程目录规划（遵循本项目文件组织规则）
- 源码放置在 `src/aisixiang_crawler/` 下，建议结构：
  - `src/aisixiang_crawler/__init__.py`
  - `src/aisixiang_crawler/items.py`（若需要结构化 Item）
  - `src/aisixiang_crawler/spiders/aisixiang_spider.py`
  - `src/aisixiang_crawler/pipelines.py`（Markdown 渲染与落盘）
  - `src/aisixiang_crawler/settings.py`（Scrapy 设置）
  - `src/aisixiang_crawler/utils.py`（slug、前后处理工具）
- 文档：`documents/`（本计划文档即放此处）。
- 测试：后续在 `tests/` 下新增单元与集成测试。
- 输出内容：`output/aisixiang/`（生成的 Markdown 文件，非源码）。

### 5. 关键流程（高层时序）
1) Spider 获取种子 URL（可从配置文件或命令行参数传入）。
2) 解析列表/详情页：
   - 对于详情页（匹配 `/data/\d+\.html`）：直接将 `response.text` 交给 trafilatura。
   - 对于列表页：抽取指向详情页和更多列表页的链接，进入队列（宽度与深度限制）。
3) 利用 `trafilatura.extract`：
   - `output_format="json"` 获取标题、作者、时间等元数据。
   - `output_format="markdown"` 获取正文 Markdown（必要时回退到 `txt` 再做轻度 markdownify）。
4) Pipeline 生成 YAML Front Matter + 正文，安全命名文件并写入 `output/aisixiang/`。
5) 记录抓取日志、失败与重试、已抓取索引。

### 6. Markdown 输出规范
- 文件内容结构：
  - YAML Front Matter 字段：
    - `title`：文章标题
    - `author`：作者（字符串或 `, ` 连接）
    - `date`：原文发布日期（如可解析）
    - `source_url`：原文链接
    - `site`：`aisixiang.com`
    - `language`：`zh-CN`
    - `retrieved_at`：抓取时间（ISO8601）
    - `id`：站内文章 ID（来自 URL）
    - 可选：`category/tags`（若能从页面提取）
  - 正文：trafilatura 输出的 Markdown；维持基本标题层级与段落。
- 文件命名：`{id}_{title-slug}.md`（`title-slug` 限长并移除非法字符）。

### 7. 站点字段与解析要点（以示例页为参考）
- 详情页可能包含：标题、作者、更新时间、栏目、正文、注释、版权说明、相关阅读等模块。
- 解析策略：
  - 首选 trafilatura 自动抽取（对中文表现良好）。
  - 若个别页面抽取不完整，再针对性补充 XPath/CSS 选择器提取（可在 Pipeline 中做合并）。
  - 非正文模块（评论、站内推荐、版权尾注等）尽量排除。

### 8. 配置与可运行参数
- `settings.py`：
  - `BOT_NAME`, `ROBOTSTXT_OBEY=True`
  - `DOWNLOAD_DELAY`, `AUTOTHROTTLE_*`, `RETRY_TIMES=3`
  - `DEFAULT_REQUEST_HEADERS`：自定义 UA/语言
  - `ITEM_PIPELINES`：启用 MarkdownPipeline
- 运行参数：
  - `start_urls`：起始页（栏目页或若干文章页）
  - `allowed_depth`：最大深度（例如 2–3）
  - `concurrency`：并发度（例如 2）

### 9. 去重、断点与容错
- URL 指纹去重 + 本地索引（JSONL/SQLite）记录 `id -> 文件路径`。
- 已存在的 `{id}.md` 默认跳过或在文件头加入 `retrieved_at` 更新策略（可通过参数控制覆盖/跳过）。
- 对于抽取失败的页面：
  - 标记到 `output/failed.jsonl`，包含 URL、HTTP 状态码、失败原因。
  - 后续可单独重试。

### 10. 法律与合规
- 遵守站点 `robots.txt` 与使用条款；限速与低并发，避免对网站造成负担。
- Markdown 中保留来源链接与作者信息，不用于商业传播。

### 11. 里程碑与交付物
- M1 最小可用：
  - 建立 Scrapy 工程骨架（位于 `src/aisixiang_crawler/`）。
  - 完成 Spider 能抓取指定单页并输出对应 Markdown 文件（含 Front Matter）。
  - 交付：示例运行说明与 1–3 篇样例 Markdown。
- M2 小规模遍历：
  - 支持从若干栏目页做有界 BFS（深度 2），并行 2，限速与重试生效。
  - 交付：100–300 篇 Markdown，失败清单与抽取质量观察报告。
- M3 质量与稳健性：
  - 针对抽取不完整的模板做补充解析；完善文件命名、元数据与异常统计。
  - 交付：改进后的抽取质量样例与配置参数说明。

### 12. 测试计划（后续在 `tests/` 实现）
- 单元测试：
  - `slugify` 边界（中文、标点、超长、重复）。
  - Front Matter 生成的字段完整性与时间格式。
- 集成测试：
  - 给定固定 HTML 样本，校验 trafilatura 输出与最终 Markdown 的一致性。
  - 爬虫在小型 URL 列表上的端到端运行（使用本地 `responses`/`vcrpy` 录制）。

### 13. 运行与配置示例（预期）
- 依赖安装：
```bash
pip install scrapy trafilatura python-slugify
```
- 运行（示例）：
```bash
scrapy runspider src/aisixiang_crawler/spiders/aisixiang_spider.py \
  -a start_urls=https://www.aisixiang.com/data/21616.html \
  -s DOWNLOAD_DELAY=2.0 -s AUTOTHROTTLE_ENABLED=True
```

### 14. 风险与回退方案
- 个别页面模板差异导致抽取不完整：
  - 回退策略：针对性 XPath/CSS 补抓关键字段；正文不足时降级到 `txt` 输出。
- 站点限流或封禁：
  - 降低并发、增加随机延迟；必要时添加代理池（仅在合规前提下）。
- 编码问题（历史页面）：
  - Scrapy 自动探测；若异常，手动设 `response.encoding` 或用 `w3lib.encoding` 强制解码。

### 15. 验收标准（M1）
- 对输入的 3 个示例详情页，生成的 Markdown：
  - Front Matter 字段齐全（至少包含 `title/author/date/source_url/site/language/retrieved_at/id`）。
  - 正文段落完整，无明显站内导航噪音。
  - 文件名可用、可重复执行仍幂等覆盖或跳过（按参数选择）。

---

备注：目标站点示例链接为 [`https://www.aisixiang.com/data/21616.html`](https://www.aisixiang.com/data/21616.html)，仅用于抽取质量验证与格式样例，不作为商业用途。


