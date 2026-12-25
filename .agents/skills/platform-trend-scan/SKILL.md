---
name: platform-trend-scan
description: 当需要扫描 Reddit / Hacker News / Product Hunt / X(推特) / Indie Hackers 等平台当前热点、采集热门帖子/主题并输出结构化热点列表时使用。输入：平台 + subreddit/关键词清单；输出：{platform,title,url,score,comment_count,time,extracted_theme,why_hot} 结构、按平台分组的 Markdown 列表。
---

# platform-trend-scan — 平台热点扫描（数据采集层）

> 角色：**数据采集层**。从 Reddit 与创客平台抓取当前热点，输出结构化热点列表，供下游「内容引力 / 病毒传播潜力」分析复用（见项目根 `references/ssr-method.md`、`references/viral-anchor-sets.md`）。
>
> 数据源完整清单见 [`references/platform-sources.md`](../../../references/platform-sources.md)（端点 / 代理 / key / 频率限制 / 返回字段 / 注意）。

## 1. 前置条件（所有平台通用）

- **外网代理**：抓外部站点走 SOCKS5 代理 `127.0.0.1:7890` 或 `127.0.0.1:1234`。
  - curl：`curl -x socks5h://127.0.0.1:7890 ...`（`socks5h` 让域名也在代理侧解析）。
  - python 标准库 / requests 对 socks5 支持有限：优先用 curl；或把 `https_proxy` 指向可用的 http 代理；无可用 http 代理时用 `web_fetch` / `web_search` 兜底。
- **User-Agent**：Reddit 等站点要求非默认 UA，否则 429/403。统一设浏览器 UA：

  ```
  Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36
  ```

- **限速**：所有无鉴权端点都有频率限制（详见 references 表），抓取间至少间隔 1–2 秒；被 429 拦下就指数退避重试，不要并发轰炸。

## 2. 分平台采集方法

### 2.1 Reddit

> ⚠️ **2026 实测更新**：无鉴权 `.json` 已失效——`www`/`api` 返回 403、`old.reddit.com` 强制登录（`reason=lor2`）。**主路径改用 Reddit OAuth script app**：注册免费应用拿 `client_id`/`client_secret`，用 `client_credentials` 换 token 后访问 `oauth.reddit.com`（应用级 100 req/min）。无鉴权 `.json` 仅作降级尝试，失败即 `web_search` 兜底。

（以下为无鉴权 `.json` 端点，已失效，保留作历史参考）：对任意 Reddit URL 追加 `.json`。

- 热门：`https://www.reddit.com/r/<subreddit>/hot.json?limit=25`
- 周榜：`https://old.reddit.com/r/<subreddit>/top.json?t=week&limit=25`
- 参数：
  - `limit`：返回条数（1–100，默认 25）。
  - sort 路径：`hot` / `new` / `top` / `rising` / `controversial`。
  - `t`（仅 `top` / `controversial` 生效）：`hour` / `day` / `week` / `month` / `year` / `all`。
- **必须带 User-Agent**（`curl -A`），否则 429。

命令示例：

```bash
curl -s -A "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36" \
  -x socks5h://127.0.0.1:7890 \
  "https://www.reddit.com/r/programming/hot.json?limit=25"
```

解析：`data.children[].data` 下取 `title` / `permalink` / `score` / `num_comments` / `created_utc` / `selftext`；URL 拼接为 `https://www.reddit.com<permalink>`。

常用 subreddit 示例：`r/programming`、`r/SideProject`、`r/Entrepreneur`、`r/InternetIsBeautiful`、`r/webdev`、`r/startups`。

### 2.2 Hacker News

官方 Firebase 端点（免鉴权）：

- 热门 ID 列表：`https://hacker-news.firebaseio.com/v0/topstories.json`（返回前 500 个 story id；另有 `newstories` / `beststories` / `askstories` / `showstories`）。
- 单条详情：`https://hacker-news.firebaseio.com/v0/item/<id>.json`（N+1 拉取）。

或 Algolia 搜索（免鉴权、支持过滤）：

- 首页：`https://hn.algolia.com/api/v1/search?tags=front_page`
- 按关键词：`https://hn.algolia.com/api/v1/search?query=side%20project&tags=story`

命令示例：

```bash
# 取 topstories 前若干 id
curl -s "https://hacker-news.firebaseio.com/v0/topstories.json"
# 逐个拉详情
curl -s "https://hacker-news.firebaseio.com/v0/item/<id>.json"
```

解析（Firebase item）：`title` / `url` / `score` / `descendants`（评论数）/ `time`（Unix 秒）/ `by`。无 `url` 的为 Ask HN/自帖，`url` 填 `https://news.ycombinator.com/item?id=<id>`。

### 2.3 Product Hunt

无稳定公开 API（官方 API 需 OAuth token），用 `web_fetch` 抓页面：

- 首页：`https://www.producthunt.com/`
- 话题：`https://www.producthunt.com/topics/<topic>`

token 限制规避：

- 一次 `web_fetch` 只抓一页，从 HTML 标题 / meta 标签提取热门产品与 upvotes，避免一次塞入过多 HTML 撑爆上下文。
- 拿不到完整列表时降级：`web_search "site:producthunt.com <topic>"`。

解析字段：产品名、tagline、upvotes（页面投票数）、评论数（若可见）、URL。

### 2.4 X / Twitter

无官方免鉴权 API。两条路（按顺序降级）：

1. **web_search**：搜 `site:x.com trending` 或 `"<topic>" twitter` 等关键词，从结果页提取近期热门讨论。
2. **公开 nitter 镜像**：`web_fetch https://nitter.net/...`（镜像**不稳定**，随时失效，只作兜底，不长期依赖）。

注意：结果多为二手聚合，拿不到精确转发/点赞数；`score` / `comment_count` 填 `null` 或标注「估算，来源=web_search」。

### 2.5 Indie Hackers

无公开 API，用 `web_fetch`：

- 首页：`https://www.indiehackers.com/`
- 产品/话题：`https://www.indiehackers.com/products`

解析：产品名、一句话描述、revenue/MRR（若公开）、URL、社区讨论。

## 3. 输出 schema

每条热点：

```json
{
  "platform": "reddit | hackernews | producthunt | x | indiehackers",
  "title": "帖子/产品标题",
  "url": "原文链接",
  "score": 1234,
  "comment_count": 56,
  "time": "2026-11-26T14:00:00Z",
  "extracted_theme": "一句话主题",
  "why_hot": "为何热（基于分数/评论/增速/共性判断，一句）"
}
```

- `score`：upvotes / points / PH upvotes，无则 `null`。
- `comment_count`：评论数，无则 `null`。
- `time`：ISO8601 UTC；Reddit/HN 的 `created_utc`/`time` 是 Unix 秒，先转 ISO8601 再填，避免时区歧义。
- `extracted_theme`：概括「这条在讲什么」的一句主题。
- `why_hot`：一句话说明热度来源（如「24h 内 +1800 分、300 评论，讨论 X 工具」）。

最终汇总为**按平台分组**的 Markdown 列表，每组内按 `score` 降序（无 score 的按可观测热度指标降序，并标注）。

## 4. 验收标准

- [ ] 每个目标平台至少返回 5 条热点（X/nitter 失败时可少，但必须说明原因）。
- [ ] 每条热点的 `platform` / `title` / `url` 三字段非空；`extracted_theme`、`why_hot` 各为一句、无空值。
- [ ] 输出为按平台分组的列表，组内按 score 降序。
- [ ] 命令可复现：curl 命令带 `-x socks5h://...` 与 `-A <UA>`，web_fetch 给出完整 URL。

## 5. 风险与规避

- **无鉴权端点有频率限制**：Reddit 未设 UA 会 429，约每分钟数十次/ IP；HN Firebase 无硬限但保持 1s 间隔。被 429 就指数退避重试，不并发轰炸。
- **反爬拦截**：Product Hunt / Indie Hackers 的 HTML 可能被 Cloudflare 拦，按 `web_fetch → web_search` 顺序降级。
- **nitter 镜像不稳定**：失效即回退 `web_search`，不作长期依赖。
- **评分口径不一**：不同平台 `score` 含义不同（Reddit upvotes / HN points / PH upvotes），汇总时仅用于组内排序，不跨平台直接比较。
