# 平台数据源清单 — platform-trend-scan

> 供 `.agents/skills/platform-trend-scan/SKILL.md` 引用。汇总各热点平台的采集端点、代理/鉴权需求、频率限制、返回字段与注意事项。
>
> 通用前提：外网走 SOCKS5 代理 `127.0.0.1:7890` 或 `127.0.0.1:1234`（curl `-x socks5h://127.0.0.1:7890`）；无可用 http 代理时用 `web_fetch` / `web_search` 兜底。

## 0. 总览表

| 平台 | 端点 | 需代理 | 需 API key | 频率限制 | 主要返回字段 | 注意事项 |
| --- | --- | --- | --- | --- | --- | --- |
| Reddit | 任意 URL 追加 `.json` | 是 | 否 | ~每分钟数十次/IP，未设 UA 会 429 | `title, permalink, score, num_comments, created_utc, selftext` | 必须带 UA；`sort`/`t` 参数 |
| Hacker News | Firebase `v0/...` 或 Algolia | 否（受限时走代理） | 否 | 无硬限，保持 1s 间隔；Algolia ~10k req/h | `title, url, score, descendants, time, by` | Firebase item 需按 id 逐个拉（N+1） |
| Product Hunt | 首页 / topics HTML | 是 | 否（公开页） | Cloudflare/反爬，低频 | 产品名、tagline、upvotes | 无稳定公开 API，web_fetch 抓页面 |
| X / Twitter | web_search 或 nitter 镜像 | 是 | 否（无官方免鉴权） | 无 | 二手聚合摘要 | 无精确互动数 |
| Indie Hackers | 首页 / products HTML | 是 | 否 | 反爬/机器人检测 | 产品名、描述、revenue | 无公开 API，web_fetch 抓页面 |

## 1. Reddit

| 项 | 值 |
| --- | --- |
| 端点 | `https://www.reddit.com/r/<sub>/hot.json?limit=25`；`https://old.reddit.com/r/<sub>/top.json?t=week&limit=25`；任意 Reddit URL 追加 `.json` |
| 需代理 | 是（数据中心 IP 常被限） |
| 需 API key | **是（OAuth script app）**——2026 起无鉴权 `.json` 已失效（www/api 403、old 强制登录 reason=lor2） |
| 频率限制 | 未设 User-Agent 会 429；无鉴权约每分钟数十次/IP，请 1–2s 间隔 |
| 参数 | `limit`(1–100，默认 25)；sort 路径 `hot/new/top/rising/controversial`；`t`(仅 top/controversial) = `hour/day/week/month/year/all` |
| 返回字段 | `data.children[].data`：`title, permalink, score, num_comments, created_utc, selftext, url, author, subreddit` |
| 注意事项 | 必须带浏览器 UA（`curl -A`）；URL 拼为 `https://www.reddit.com<permalink>`；`created_utc` 为 Unix 秒；**实测 `.rss` / `web_fetch` / `r.jina.ai` 代理均 403 或空壳（Reddit 返回 "log in or use your developer token"），仅 `web_search` 与 OAuth 两条路可用** |

## 2. Hacker News

| 项 | 值 |
| --- | --- |
| 端点 | Firebase：`https://hacker-news.firebaseio.com/v0/topstories.json`（另 `newstories/beststories/askstories/showstories`）、`https://hacker-news.firebaseio.com/v0/item/<id>.json`；Algolia：`https://hn.algolia.com/api/v1/search?tags=front_page`、`...?query=<kw>&tags=story`、`search_by_date` |
| 需代理 | 否（一般可直连），受限时走代理 |
| 需 API key | 否 |
| 频率限制 | 无硬限；保持 ≥1s 间隔；Algolia 公开端点约 10k req/h |
| 返回字段 | Firebase item：`title, url, score, descendants(评论数), time(Unix 秒), by, id, text, type` |
| 注意事项 | `topstories.json` 返回最多 500 个 id，需逐个拉 item（N+1）；Ask/Show HN 无 `url`，用 `https://news.ycombinator.com/item?id=<id>` |

## 3. Product Hunt

| 项 | 值 |
| --- | --- |
| 端点 | `https://www.producthunt.com/`（首页）；`https://www.producthunt.com/topics/<topic>` |
| 需代理 | 是 |
| 需 API key | 否（公开页）；官方 API 需 OAuth token，本项目不用 |
| 频率限制 | Cloudflare / 反爬检测，保持低频、单页抓取 |
| 返回字段 | 产品名、tagline、upvotes（投票数）、评论数（若可见）、URL（从 HTML/meta 提取） |
| 注意事项 | 无稳定公开 API；一次 web_fetch 只抓一页避免 token 爆；降级 `web_search "site:producthunt.com <topic>"` |

## 4. X / Twitter

| 项 | 值 |
| --- | --- |
| 端点 | 无官方免鉴权端点；公开 nitter 镜像 `https://nitter.net/...`（不稳定）；`web_search "site:x.com trending"` |
| 需代理 | 是 |
| 需 API key | 否（官方 API 需付费/鉴权，本项目不用） |
| 频率限制 | 无（web_search / 镜像口径） |
| 返回字段 | 二手聚合摘要（标题、链接、片段） |
| 注意事项 | 无精确转发/点赞/评论数，`score`/`comment_count` 填 `null` 或标注估算来源；nitter 失效即回退 web_search，不作长期依赖 |

## 5. Indie Hackers

| 项 | 值 |
| --- | --- |
| 端点 | `https://www.indiehackers.com/`；`https://www.indiehackers.com/products` |
| 需代理 | 是 |
| 需 API key | 否 |
| 频率限制 | 反爬 / 机器人检测，低频 |
| 返回字段 | 产品名、一句话描述、revenue/MRR（若公开）、URL、社区讨论 |
| 注意事项 | 无公开 API；web_fetch 抓 HTML 提取；被拦降级 `web_search "site:indiehackers.com <kw>"` |
