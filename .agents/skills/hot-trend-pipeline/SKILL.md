---
name: hot-trend-pipeline
description: 当用户要「发现 Reddit/目标平台热点，并端到端自动产出可起量的选题与成稿」时使用。编排 5 个子技能：platform-trend-scan（采集热点）→ audience-persona-sim（生成受众画像）→ content-angle-rank（生成角度并调 ssr-viral-score 做 SSR 引力评分排序）→ article-composer（成稿）。用户一句话即可触发整条流水线。
---

# hot-trend-pipeline — 热点到成稿端到端编排器

> 本技能是插件的**主入口 / 编排器**。用户一句自然语言请求即可触发整条流水线；模型在走到每一步时，按名称加载对应子技能的 `SKILL.md` 并执行其步骤。

## 何时使用

- 用户说「帮我看看这周 Reddit 上什么值得写」「帮我找热点并直接写成文章」「给我产出几个可起量的选题」等——即**「发现热点 + 自动产出可起量的选题 / 文章」**的端到端诉求。
- 若用户只做其中一段，不要全链跑：只采热点 → 单独调 `platform-trend-scan`；只评分 → 单独调 `ssr-viral-score`；只写文章 → 单独调 `article-composer`。本技能负责把它们串成完整流水线。

## 总览：多阶段流水线

串联 5 个子技能（按名称引用，模型按需加载其 SKILL.md）：

| 阶段 | 子技能 | 作用 |
| --- | --- | --- |
| 1. 采集 | `platform-trend-scan` | 抓取当前热点，得到结构化热点列表 |
| 2. 画像 | `audience-persona-sim` | 为 niche + 平台生成 8–20 个受众 persona |
| 3. 评分引擎 | `ssr-viral-score` | SSR 引力评分（把自由文本投影到 5 点锚点，得 pmf/引力分） |
| 4. 角度 | `content-angle-rank` | 生成多个角度，逐个 × persona 自由文本 → 调 `ssr-viral-score` 打分 → 排序 |
| 5. 成稿 | `article-composer` | 用胜出角度 + 定性反馈写最终文章 |

> 注意：`ssr-viral-score` 是**服务型子技能**，不独立成段；它在 `content-angle-rank` 内部被调用（每个「角度 × persona」的自由文本都要过一遍 SSR）。评分引擎的实现为 `scripts/ssr.py`，锚点语句在 `references/viral-anchor-sets.md`，方法论在 `references/ssr-method.md`。

## 端到端步骤（7 步）

1. **明确输入**：从用户请求中确认
   - `niche`（领域/细分话题，如 AI 工具、个人成长、投资理财）
   - `platform`（目标平台：Reddit / Hacker News / Product Hunt）
   - `time_window`（时间窗，可选，如「本周」「近 7 天」「过去 24h」）
   - 任一缺省时**向用户追问一句**再继续，不要臆测领域。

2. **采集热点** — 调 `platform-trend-scan`：按 `niche + platform + time_window` 抓当前热点，产出结构化热点列表 `trends`。

3. **选题**：从 `trends` 中挑 **1 个主题**（默认取热度/相关性最高者），或让用户从清单里点选/直接指定。产出 `selected_topic`（含标题、url、热度信号、摘要、来源）。

4. **生成画像** — 调 `audience-persona-sim`：以 `niche + platform`（可叠加 `selected_topic`）生成 **8–20 个 persona**，产出 `personas`。

5. **角度生成 + SSR 排序** — 调 `content-angle-rank`：
   - 为 `selected_topic` 生成多个候选角度；
   - 每个角度 × 每个 persona 产出自由文本响应；
   - 对每条自由文本调 `ssr-viral-score`（用 `scripts/ssr.py` + `references/viral-anchor-sets.md` 的锚点集）算 5 点引力 pmf；
   - 聚合为每个角度的平均引力分，连同定性反馈一起排序。产出 `angle_ranking`（角度排序表）。

6. **成稿** — 调 `article-composer`：以**胜出角度**（`angle_ranking` 第一名）+ 其定性反馈（persona 自由文本里的亮点/顾虑）+ `selected_topic` 背景，写最终文章。产出 `article`。

7. **汇总输出**：向用户交付三段式结果 —— `trends`（热点清单）→ `angle_ranking`（角度排序表）→ `article`（最终文章）。

## 输入 / 输出 Schema 与衔接

> 铁律：**上一个阶段的输出是下一个阶段的输入**。每步产出后按下列字段名落盘/传递，避免子技能之间对不上字段。

```
用户输入 ──► INPUT
  niche          : string            # 领域，必填
  platform       : string            # reddit | hackernews | producthunt，必填
  time_window    : string?           # 可选，如 "7d"

Step2  platform-trend-scan ──► TRENDS
  trends         : [ { platform, title, url, score, comment_count, time,
                       extracted_theme, why_hot } ]
  # 字段与 platform-trend-scan 技能的 output schema 完全一致

Step3  选题 ──► SELECTED_TOPIC
  selected_topic : { platform, title, url, score, extracted_theme, why_hot }

Step4  audience-persona-sim ──► PERSONAS
  personas       : [ { id, platform, role, interests, engagement_style,
                       skepticism_level, attention_span,
                       native_subreddits_or_communities, pain_points,
                       prompt_line } ]
  # 数量 8–20；prompt_line = 可注入 prompt 的一句人设描述

Step5  content-angle-rank（内部调 ssr-viral-score）──► ANGLE_RANKING
  angles         : [ { id, headline, hook, target_persona_ids, free_text_per_persona } ]
  angle_ranking  : [ { angle_id, mean_gravity_score, gravity_pmf,
                       top_quote, objection_quote, rank } ]
  # mean_gravity_score = E[r] over pmf（r=1..5）
  # top_quote = 正面亮点摘录；objection_quote = 负面顾虑摘录

Step6  article-composer ──► ARTICLE
  article        : { title, hook, body, cta, angle_id, top_quote, objection_quote }

Step7 汇总 ──► DELIVERABLE
  { trends, angle_ranking, article }   # 三段式
```

衔接要点：

- `Step4` 的 `personas` 直接喂给 `Step5` 的 `content-angle-rank`（它按 persona 逐个生成自由文本）。
- `Step5` 的 `angle_ranking[0]`（胜出角度）+ `top_quotes` 是 `Step6` `article-composer` 的唯一「角度输入」。
- `ssr-viral-score` 的接口：`(response_text, anchor_sets, embed_fn) → pmf`；`embed_fn` 由 `scripts/ssr.py` 的 `openai_embed()` 注入（需要 `OPENAI_API_KEY`）。锚点集来自 `references/viral-anchor-sets.md` 的 Set A/B/C/D，建议多套求平均（`ssr_pmf_multi_set`）。

## 失败降级

1. **无 embedding API key**（`OPENAI_API_KEY` 未设置，或 embeddings 端点不可达）：
   - 评分环节**降级为「流程验证 / 定性排序」**：仍然生成「角度 × persona」的自由文本，但改用**第二个 LLM 实例做 Likert 专家映射**（FLR，见 `references/ssr-method.md`）或纯定性归因（统计正/负亮点），据此排序。
   - **必须明确告知用户**：「未启用 SSR 量化评分（缺 embedding key），当前为流程验证/定性排序，非论文级 SSR 引力分」——不要伪装成量化分数。

2. **外网抓取失败**（Reddit `.json` / HN / PH 不可达或被墙，SOCKS5 代理 127.0.0.1:7890 / 1234 也连不上）：
   - 用 `web_search` **兜底**采集当前热点，替换 `platform-trend-scan` 的原始抓取输出；
   - 在 `trends` 里标注 `source: "web_search_fallback"` 且降低置信度，并如实告知用户数据来源与时效。

## 验收

端到端能跑通，最终产出 **「热点清单 → 角度排序表 → 最终文章」** 三段式结果，且满足：

- [ ] 用一个样例话题（如 `niche="AI 工具"`, `platform="reddit"`, `time_window="7d"`）跑完全链，7 步无缺步。
- [ ] 每段输出字段与上方 Schema 对齐，`personas` 数量在 8–20。
- [ ] `angle_ranking` 有明确的平均引力分与排序，胜出角度被 `article-composer` 采用。
- [ ] 无 embedding key 时走降级路径且**明确提示**；抓取失败时走 `web_search` 兜底且标注来源。
- [ ] 最终交付物为 `{ trends, angle_ranking, article }` 三段，缺一不可。
