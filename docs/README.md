# 飞客信用卡日报 — 自动生成工具
## 文档导航

项目说明文档统一归档在本目录：

- `系统规划.md`：系统目标、模块边界与总体规划
- `落地实施方案.md`：实施路径与执行方案
- `落地评估报告.md`：方案落地评估
- `卡片设计蓝图.md`：卡片与视觉设计规范
- `公众号读者价值与引流优化计划.md`：读者价值与引流方案
- `公众号图文优化清单.md`：公众号图文优化清单
- `正文文字化分析.md`：日报正文内容分析
- `LLM_RAG评估.md`：LLM/RAG 效果评估
- `QA_FIX_PLAN.md`：视觉 QA 修复计划
- `WECHAT_PUBLISH_FIXES.md`：公众号发布流程修复记录
- `BAT审查修复优先级_2026-08-03.md`：BAT 审查问题与修复优先级
- `CHANGELOG.md`：项目变更记录

运行时模板 `report_tpl.md`、根目录技能入口 `SKILL.md`、日报底稿和敏感配置不纳入文档归档。

从飞客信用卡论坛自动抓取热帖，按运行模式生成公众号文章、封面图、日报 HTML 和卡片图片。

## 项目结构

| 文件 | 作用 |
|------|------|
| `run.py` | 一键全流程（简易/完整两种模式，默认简易） |
| `run.bat` | Windows 一键执行脚本（支持定时任务） |
| `fetcher.py` | 论坛抓取（单客户端、共享冷却、默认仅第1页） |
| `flyert_access.py` | 共享抓取锁、最小请求间隔、403/429/挑战页检测和冷却状态 |
| `enrich.py` | LLM 富化（摘要 + 公众号标题 + 价值标签） |
| `summary.py` | LLM 分类 + 日报 Markdown/HTML 渲染 |
| `card_gen.py` | 卡片图片生成（Playwright 截图，5 张 + 封面，综合评分排序选头条，右侧蓝条含二维码+数据摘要；Playwright 页面统一 finally 清理，帖子详情/热评抓取避免在线程池中直接调用 sync API） |
| `cover_gen.py` | PIL 轻量封面生成（发文精简模式使用，无需 Playwright） |
| `wechat_image_qa.py` | 卡片 QA 质检（VLM 视觉审查，两阶段扫描，自动生成报告） |
| `wechat_article_gen.py` | 公众号文章组装（支持 `simple/full` 两种发布模式） |
| `docx_to_wechat.py` | 基于精选日报 DOCX 或 Markdown 底稿生成公众号粘贴 HTML（DOCX 使用 pandoc 解析，降级 python-docx） |
| `weekly_to_wechat.py` | 基于周报 Markdown 生成公众号粘贴 HTML（解析结构化周报，复用 docx_to_wechat 视觉模板） |
| `extract_links.py` | 微信发布第一步：解析 `_site` 当天日报 HTML 底部「原帖链接」区块，输出链接列表 `output/links_MMDD.json` |
| `fetch_threads_detail.py` | 按链接列表抓取帖子首楼内容（WAF 限频），支持 Edge/Chromium CDP，输出 `output/threads_detail_MMDD.json` |
| `save_failed_details.py` | 详情失败时复用 Edge/Chromium CDP，按 tid 保存失败帖 DOM 到 `output/manual_html/{tid}.html`；支持 `--limit` 小样本测试 |
| `parse_saved_details.py` | 离线解析 `output/manual_html` 中已保存的帖子 HTML，并回填详情 JSON |
| `llm_daily_gen.py` | 微信发布第三步：链接+帖子原文 → LLM 三段式点评/归类/排版 → 技能格式 md（多组 LLM 配置、低成本优先） |
| `微信发布.bat` | 微信文章整理流程：提取链接 → Edge 抓详情 → LLM 生成 md → `docx_to_wechat.py` 生成 `_site` HTML；最终仍需在公众号编辑器检查并提交 |
| `settings.py` | 统一配置（LLM、代理、论坛参数、代理自动清除） |
| `template*.html` | 卡片/封面/信息图 HTML 模板 |
| `report_tpl.html` / `.md` | 日报 Jinja2 模板 |

## 快速开始

### 1. 配置 LLM

在 `~/.llm_config.json` 中设置：

```
{
  "api_key": "sk-xxx",
  "api_base": "http://127.0.0.1:10808/v1",
  "model": "mimo-v2.5"
}
```

### 2. 一键运行（简易模式，默认）

只产出面向发文的封面图 + 公众号内容，跳过 LLM 富化、日报渲染、卡片截图、QA 和部署，直接使用抓取结果：

```
python run.py                  # 简易模式（默认）
python run.py --mode simple    # 同上
```

### 3. 完整模式（含卡片 + QA + 部署）

产出日报、卡片图、QA 报告、历史归档 index.html：

```
python run.py --mode full
python run.py --mode full --edition 晚报
```

### 4. Windows 快捷执行

```
run.bat                        # 简易模式（默认）
run.bat 晚报                   # 指定版次
run.bat 晚报 --resume          # 复用当天本版次列表快照，只补抓缺失详情
```

**日常运行与微信发文：**先双击 `启动飞客浏览器.bat`，确认 Edge 中论坛页面正常打开；再按顺序运行 `run.bat` 和 `微信发布.bat`。启动脚本使用独立的 `%LOCALAPPDATA%\FlyertEdgeProfile` 配置，并在本机 `127.0.0.1:9333` 提供 CDP。两个批处理的帖子列表和详情抓取均复用此 Edge 会话；详情请求按站点限频串行执行。`run.bat` 生成日报源 HTML/封面，`微信发布.bat` 从源 HTML 提取原帖并生成整理后的微信 HTML。脚本不会自动登录或提交公众号，需在微信编辑器中检查生成内容并手动发布。

**Windows 定时任务：** 用任务计划程序设置 `run.bat`，可设每天两次（如 9:00 早报、18:00 晚报）。详见任务计划程序配置。

**无效帖子与续跑（2026-11-28）：**详情抓取遇到论坛提示页或无有效正文时，输出“剔除”日志，在 `output/threads_detail_MMDD.json` 中保留 `excluded: true` 记录，继续处理后续帖子。续跑自动跳过这些记录，也兼容旧版“论坛返回提示信息页，未取得帖子正文或统计”错误；生成文章时按 tid 排除，`run.bat` 的详情覆盖率只计算剩余帖子。网络故障、WAF 或其他未取得正文的失败仍按原保护流程暂停。若全部帖子被剔除，本轮结束，不调用 LLM；微信发布状态保留在生成步骤。

**公众号 HTML 概览：**预览版和粘贴版只显示讨论总数与分类统计，已删除“数据源：flyert.com.cn 信用卡版块”。已有 HTML 不会自动改写，需重新生成。

### 5. QA 质检配置（可选）

卡片生成后自动运行 QA 质检。在项目根目录创建 `qa_config_qwen.json`：

```json
{
  "provider": "qwen",
  "qwen_api_key": "sk-xxx",
  "model": "qwen-vl-max",
  "base_url": "https://dashscope.aliyuncs.com/compatible-mode/v1",
  "output_dir": "_cards"
}
```

- 配置文件不存在或 API key 未填写时，QA 步骤自动跳过
- QA 报告输出到 `_cards/image_qa_MMDD.md`
- 也可单独运行：`python wechat_image_qa.py`

### 4. 单步运行

```
python fetcher.py                     # 仅抓取第1页，不自动扩容
python fetcher.py --pages 3           # 抓取前3页
python fetcher.py --all               # 抓取所有页
python enrich.py --edition 晚报       # 仅 LLM 富化
python summary.py                     # 仅分类+日报
python cover_gen.py                   # 仅封面图（轻量；优先用 enriched，缺失时回退 filtered）
python card_gen.py                    # 完整卡片生成（需 Playwright，耗时较长）
python wechat_image_qa.py             # 仅 QA 质检
python wechat_article_gen.py --publish-mode simple             # 发文模式：封面 + 精简粘贴版（可直接使用 filtered）
python wechat_article_gen.py --publish-mode full               # 完整模式文章（含卡片位）
python wechat_article_gen.py --publish-mode simple  # 仅文章，不触发卡片生成
```

### 6. 基于 DOCX/Markdown 底稿生成公众号粘贴 HTML

从精选日报 `.docx`、`.md` 或 `.markdown`（结构化底稿）直接生成公众号粘贴版，绕过 JSON 数据流：

```
python docx_to_wechat.py 精选日报_0709_*.docx                  # DOCX，默认输出到 _site
python docx_to_wechat.py 精选日报_0731_*.md                   # Markdown，默认输出到 _site
python docx_to_wechat.py 精选日报_0731_*.md --paste-only      # 只出粘贴版
python docx_to_wechat.py 精选日报_0709_*.docx --out-dir _site # 指定输出目录
```

- **输入处理**：Markdown 直接读取并解析，不需要先转换为 DOCX；DOCX 使用 pandoc 抽取 Markdown，pandoc 不可用时降级到 python-docx
- **编码兼容**：Markdown 支持 UTF-8 和 UTF-8 BOM
- **解析**：按底稿稳定规律结构化（一级板块 / 三级帖子卡片头 / 三行卡体 / 榜单有序列表 / 空板块占位 / AI 合规声明）
- **格式兼容**：兼容 Word 原生列表经 Pandoc 输出的 `-`、`*`、`•` 前缀，`1.`/`1\.` 榜单，以及 `标题（N回/N阅）[银行]` 纯文本热门榜、引用块元信息和 `共20条讨论` / `共 20 条讨论` 统计行；分类标签支持 `🔴`、`🟡`、`🐷`、`⚪`
- **降级**：pandoc 不可用时回退 python-docx；批注缺失时 fallback 到 `publishing_helpers.gen_editor_note`
- **视觉模板**：左边色条区分银行（工行红/比丰橙/中信蓝/农行绿/交行紫/邮储金）+ 银行标签 + 分类副标 + 数据行（回复+阅读数）+ 点评气泡 + 按钮式原帖链接
- **约束**：粘贴版纯内联样式，无 `<style>`/JS/外部资源/class，兼容微信公众号编辑器过滤
- **产物**：`公众号文章_{date}.html` + `公众号粘贴版_{date}.html`（纯内联）+ `公众号元数据_{date}.json`；元数据 `source` 会标记为 `docx` 或 `markdown`

### 7. 微信发布：日报 HTML 反向提取 → LLM 点评 → 回写

基于 `_site` 当天已发布的日报 HTML，自动完成「提取底部原帖链接 → 抓帖子原文 → LLM 三段式点评 → 回写当天日报」：

```
微信发布.bat                    # 一键全流程（Windows）
微信发布.bat --resume           # 从当天保存的失败步骤继续
```

或分步执行：

```
python extract_links.py                            # 1) HTML 底部原帖链接 → output/links_MMDD.json
python fetch_threads_detail.py                    # 2) 抓帖子首楼内容（WAF 限频）→ output/threads_detail_MMDD.json
python llm_daily_gen.py --html _site/公众号文章_YYYY-MM-DD.html   # 3) LLM 点评/归类/排版 → 精选日报_MMDD-副标题.md
python docx_to_wechat.py output/精选日报_MMDD-*.md --out-dir _site # 4) 回写当天日报 HTML
```

- **提取范围**：只取日报 HTML 底部「🔗 原帖链接」区块（标题+URL+tid），不解析上方卡片区
- **三段式点评**：每条按「现象 / 判断 / 依据」组织，引用帖子原文细节（`fetch_threads_detail.py` 抓取的首楼内容）作支撑，风格对齐人工点评样例
- **LLM 配置**：`apikey.txt` 支持多组 api_key/api_base 备用（每组两行，可多组）；自动探测 `/models` 并按低成本优先排序（flash/mini 等轻量模型在前），失败自动切换下一组
- **代理**：默认走 `http://127.0.0.1:10808`，`--proxy none` 禁用
- **回填**：按 tid 从预览版 HTML 回填回复/阅读数（含热门榜单行），避免 `? 条回复`
- **银行名权威校正**：`llm_daily_gen.py` 按 tid 从 `threads_enriched.json` / `threads_filtered.json` 读出权威论坛版块（`category`，如「招商银行」「交通银行」），在两个环节消除「经典白金卡属招行却误写交通银行」一类误判：
  - **喂给 LLM**：`build_prompt()` 每条链接后追加 `[板块：招商银行]`，`SYSTEM_PROMPT` 要求 `### 行首` 与热门榜 `[银行]` 必须与 `[板块：]` 一致，让 LLM「用而不猜」
  - **后处理强校正**：`fix_bank_from_category()` 按 tid 用权威 category 覆盖 `### 银行名 摘要` 行首和热门榜 `[银行]`，保留 LLM 的点评/摘要/分类；非银行版块（求助问答、见闻闲聊等）不参与覆盖，避免把求助帖误改成银行名
  - **交集检测**：`links` 的 tid 与权威板块 tid 匹配率 < 50% 时打印 `[!]` 警告，避免残留旧 `threads_filtered/enriched.json` 时静默回退到 LLM 从标题推断。正常流程里 `fetcher.py` 当天抓取写入 `threads_filtered.json`、`extract_links.py` 当天提取 `links_MMDD.json`，两者 tid 同源可匹配
- **产物**：`output/links_MMDD.json`、`output/threads_detail_MMDD.json`、`output/精选日报_MMDD-副标题.md`，并回写 `_site` 当天三件套

## 环境要求

### WAF 限频与续跑

当前浏览器配置：`settings.py` 的列表 `BASE_URL` 为 `https://www.flyert.com`，Edge/Chromium CDP 为
`http://127.0.0.1:9333`；`启动飞客浏览器.bat` 使用独立 Edge 配置打开
`https://www.flyert.com.cn/forum.php?mod=forumdisplay&fid=59`。启动后确认端口：

```powershell
curl.exe --noproxy "*" http://127.0.0.1:9333/json/version
```

论坛不稳定时按以下顺序执行，每一级只尝试一次：

1. 先启动 `启动飞客浏览器.bat`，再运行 `run.bat 晚报`，用 Edge CDP 完成列表和详情抓取。
2. 列表成功但详情失败时，运行 `run.bat 晚报 --resume`；流程会自动生成失败清单、调用 `save_failed_details.py` 保存 HTML、离线解析并合并详情。
3. 若需要手动小样本验证，可运行 `python save_failed_details.py output\links_MMDD_failed.json --limit 1`；HTML 统一放在 `output\manual_html\`，文件名为数字 tid。
4. 自动补抓后详情仍不足 80% 才停止；不要继续轮换 `.com`、`.cn` 和 HTTP 客户端，也不要重复运行绕过冷却。

遇到 403、429 或挑战页后，程序会写入共享 8 小时冷却；网络超时会写入 30 分钟冷却。不要通过重复运行绕过冷却。

简易模式也抓帖子详情：先抓列表，冻结本轮 `output/links_MMDD.json`，再通过 Edge CDP 按本轮 `tid` 抓详情。`微信发布.bat` 的详情抓取同样显式使用浏览器模式。
列表与详情抓取共享 `output/flyert_request.lock`、`output/flyert_last_request.json` 和
`output/flyert_cooldown.json`。默认最小请求间隔为 12 秒；详情另保留 15–25 秒随机间隔。
遇到 403、429、Access Denied 或已识别的浏览器挑战页会停止请求。WAF 默认冷却 8 小时，
网络故障默认冷却 30 分钟；`Retry-After` 可以延长冷却。这些是客户端保护策略，不保证届时站点恢复。

`fetcher.py --method` 可显式选择客户端，默认 `auto` 通过 Playwright 连接 Edge/Chromium CDP，不再失败后自动切换客户端。
列表默认只抓第 1 页；详情按 `tid` 缓存并合并保存。全部缓存命中时可在冷却期间离线继续。
一键流程会按上次成功时间筛选帖子；论坛列表若只提供活动日期而没有时分，则按自然日比较，避免同一天的帖子被误判为早于运行窗口。

`run.bat 晚报 --resume` 复用当天晚报快照 `output/run_posts_YYYYMMDD_晚报.json`，
不重新请求列表；不指定版次时按运行时间选择早报/晚报。没有对应快照则停止。
详情失败时该命令会自动补抓失败 tid 的 HTML，并在覆盖率达到 80% 后继续日报生成；无需手工执行保存和解析脚本。
跨天补抓时用 `--source-date` 固定来源日期，确保链接、详情和文章校验使用同一批文件：

```powershell
python run.py --resume --source-date 2026-10-28
```

省略 `--source-date` 且当天没有快照时，程序会询问是否沿用最近的历史快照；选择 `y` 后使用该快照日期，例如 `threads_detail_1028.json`。
`微信发布.bat --resume` 使用当天发布状态；详情失败停在第 2 步，LLM/排版失败从对应步骤继续。
详情不完整会阻止微信生成流程进入 LLM，带标题的错误记录不算有效正文，也不自动补入旧帖子。
`--force` 是兼容旧命令的参数，不能绕过共享站点冷却。

默认链接提取只处理当天 HTML；处理历史日报时必须显式指定 HTML 文件路径。
两个入口不会并发抓取；抓取锁不覆盖整个排版流程，仍应依次运行两个批处理以避免共享产物被覆盖。

离线回归测试：`python -m unittest discover -s tests -v`。

### 依赖

- Python 3.10+
- 依赖：`httpx`, `beautifulsoup4`, `Pillow`, `jinja2`, `playwright`（可选）
- 一键安装：`pip install httpx beautifulsoup4 Pillow jinja2 playwright`
- Playwright 浏览器：`python -m playwright install chromium`

### Windows Store Python 注意事项

Windows Store 版 Python 受沙箱限制，Playwright 无法启动子进程（WinError 5 拒绝访问）。

解决方案：
1. 使用非 Store 版 Python（推荐 python.org 安装包）
2. 或使用 `run_outside_sandbox.py` 在沙箱外运行卡片生成：

```
python run_outside_sandbox.py
```

## 输出文件

| 文件 | 说明 |
|------|------|
| `日报_YYYY-MM-DD.html` | 当日日报（浏览器打开） |
| `日报_YYYY-MM-DD.md` | Markdown 版日报 |
| `_cards/` | 卡片图片（card_01~05.png, cover, top3；`preview` 已禁用，不再作为常规输出） |
| `_cards/image_qa_MMDD.md` | QA 质检报告（自动生成） |
| `qr_code.jpg` | 公众号二维码（卡片侧边栏用，建议 344px+） |
| `_site/公众号文章_*.html` | 公众号预览版 |
| `_site/公众号粘贴版_*.html` | 公众号粘贴版（全选复制粘贴到编辑器） |
| `_site/公众号元数据_*.json` | 文章元数据 |
| `threads_raw.json` | 原始抓取数据 |
| `threads_filtered.json` | 过滤后数据 |
| `threads_enriched.json` | LLM 富化后数据（完整模式/单独运行 enrich 时生成） |
| `seen_tids.json` | 已见帖子 ID（去重用） |

## 配置项（settings.py）

| 参数 | 默认值 | 说明 |
|------|--------|------|
| `PROXY` | `http://127.0.0.1:10808` | curl 抓取用代理 |
| `BASE_URL` | `https://www.flyert.com` | 论坛地址（会规范跳转到 `.cn`） |
| `MIN_REP` | 3 | 最低回复数过滤 |
| `MIN_VIEW` | 3000 | 最低浏览数过滤 |
| `CARD_W` / `CARD_H` | 750 / 1000 | 卡片尺寸（3:4） |
| `BRANDING` | `@moat成长` | 卡片水印 |

## fetcher.py 抓取策略

默认只抓论坛信用卡版块的**第1页**（按最新回复排序），已能覆盖每日活跃热帖。

当第1页帖子数 **≥ 18 帖**（接近论坛每页容量）且论坛有第2页时，自动扩容到第2页，避免高峰日漏帖，可通过 `--pages N` 或 `--all` 手动覆盖。

| 场景 | 行为 |
|------|------|
| 日常（< 18 帖） | 只抓第1页 |
| 高峰日（≥ 18 帖） | 自动扩容到第2页 |
| `--pages 3` 或 `--all` | 按用户指定，不触发扩容 |

## 故障排除

### httpx 连接被拒绝（WinError 10061）

系统设置了不可达的代理（如 127.0.0.1:9）。`settings.py` 已内置自动清除机制：
导入时检测并移除指向 127.0.0.1:* 的代理环境变量，所有下游模块自动生效。

### LLM 分类返回格式错误

`classify_llm` 要求 LLM 返回 `[{"tid":"...","category":"..."}]` 格式。
如果模型返回纯字符串数组，会自动降级到规则分类。

### Playwright 权限错误

参见「Windows Store Python 注意事项」。

### Playwright callback exception / greenlet 跨线程错误

`card_gen.py` 已统一把 Playwright page/context 清理放入 `finally`，并避免在 `ThreadPoolExecutor` 中直接调用 Playwright sync API 抓取帖子详情/热评。
如果日志曾出现 `SyncBase._sync.<locals>.<lambda>()` 或 `greenlet.error: cannot switch to a different thread`，请确认使用的是当前版本代码并重新运行 `python card_gen.py` 验证。

### run.py 中文/emoji 编码错误

`run.py` 顶部已设置 `sys.stdout.reconfigure(encoding="utf-8")`，
Windows GBK 控制台下 emoji 字符不再导致崩溃。

## 更新日志

### 2026-07-31

- **`docx_to_wechat.py` 支持 Markdown 输入**：新增 `.md` / `.markdown` 输入，直接复用日报解析和公众号 HTML 生成链路
- **输入校验与编码兼容**：增加扩展名校验、统一错误提示，并兼容 UTF-8 BOM Markdown 文件

### 2026-06-20 新增

- **fetcher.py 智能扩容**：第1页帖子数 ≥ 18 时自动抓取第2页兜底，日常保持1页高效，高峰日不漏帖
- **精简模式收口为发文模式**：`run.py --mode simple` 现在只执行 抓取 → 封面 → 公众号文章，跳过 LLM 富化，不再生成日报
- **简洁模式离线更稳**：Step 1 抓取失败或无有效帖子时立即停止，不再继续后续空跑步骤
- **发布辅助模块**：新增 `publishing_helpers.py`，把评分、银行识别、模板点评从 `card_gen.py` 中拆出，供封面和发文链路复用
- **公众号文章双发布模式**：`wechat_article_gen.py` 新增 `--publish-mode simple|full`，`simple` 仅保留封面、概览、精选、提醒、Top3、少量扩展帖和链接汇总，更适合直接发文
- **`run.py` 控制台兼容性**：修复当前终端环境下流式输出 `flush()` 触发的 `OSError: [Errno 22] Invalid argument`

### 2026-06-12 优化

- **简易模式大幅提速**：summary.py 新增 `--rule-only`（跳过 LLM 分类，改用规则分类，~40s→0s）和 `--skip-png`（跳过 Playwright PNG 截图，~8s→0s）
- **`cover_gen.py` 改用 PIL**：彻底去除 Playwright 依赖，轻量封面 ~0.9s 生成（原 ~8s），零浏览器开销
- **简易模式总耗时**：从 ~60-80s 降至 ~5-10s（不含 enrich），真正轻量
- **`summary.py` CLI**：新增 `--rule-only` / `--skip-png` 参数

### 2026-06-06 新增

- **简易/完整双模式**：`run.py` 新增 `--mode` 参数（默认 `simple`），简易模式跳过卡片截图+QA+部署，仅产出封面图和公众号文章，运行时间大幅缩短
- **`cover_gen.py`**：轻量封面生成器，复用 `card_gen.render_cover` 但跳过所有卡片渲染和 LLM 点评
- **`wechat_article_gen.py`**：`gen_article(check_cards=False)` 支持卡片缺失降级为纯文字版；CLI 新增 `--no-cards` 参数
- **`run.py`** 文档和参数提示信息同步更新

### 2026-06-07

- **card_05 信息图**：修复布局，热评和编辑点评改为纵向排列，不再挤到右侧
- **card_top3**：每帖热评 3 条（100 字截断），优化间距确保编辑点评可见；修复顶部 VOL 重复；顶部改为白底
- **封面**：cover_43 比例改为 3:4（750×1000），与主卡片一致；封面配色改为蓝白科技风
- **银行名检测**：新增 _detect_bank 函数，优先从标题检测银行名，避免「中国银行」被截断为「银行」
- **编辑点评**：top3 和 info 卡片的 LLM 点评正确传入银行名，避免误判


### LLM 通道与超时策略（2026-08-30）

`apikey.txt` 可配置多组 key 和 API 地址。程序会分别读取所有 `sk-`/`sk_` key 与所有 `http(s)` 地址，按出现顺序配对，避免空行或错位导致备用通道被跳过。日志应显示 `组1/3`、`组2/3`、`组3/3`。

默认调用策略：单次请求超时 60 秒；每个通道最多使用 1 个模型；默认不重试，失败立即切换下一通道。可用环境变量调整：`FLYERT_LLM_TIMEOUT`、`FLYERT_LLM_ATTEMPTS`、`FLYERT_LLM_MODELS_PER_CHANNEL`。

### Hot ranking and category counts

The hot-discussion section is a cross-category ranking, not an additional content category. It renders the five most engaged posts as full detail cards with original links. Those five posts are removed from their category sections to avoid duplicate cards and links.

The overview total counts unique posts: hot 5 plus remaining category posts. Category counts exclude posts already shown in the hot ranking.

### Offline HTML detail recovery

When the forum blocks or times out, run `run.bat 晚报 --resume`. The workflow creates that day's `links_MMDD_failed.json`, reuses the Edge CDP session to save failed pages as `output/manual_html/<tid>.html`, parses and merges them into `threads_detail_MMDD.json`, and continues when detail coverage reaches 80%. For a smoke test, use `python save_failed_details.py output/links_MMDD_failed.json --limit 1`.
