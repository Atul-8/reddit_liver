---
name: content-angle-rank
description: 给定一个主题/niche（如「用 Rust 重写 CLI 工具」）与可选目标平台时，生成多个内容角度/hook，用 SSR（Semantic Similarity Rating，语义相似度评分）对每个角度打 5 点内容引力分并排序，挑出最可能起量的角度。流程：生成候选角度 → 合成受众 persona → 逐角度×逐 persona 写自由文本反应 → SSR 投影为引力分布 → 跨 persona 聚合 → 按区分度做相对排序。依赖 audience-persona-sim 与 ssr-viral-score 两个技能。
---

# content-angle-rank — 选题/角度排序

> 角色：给定一个主题/niche，产出多个内容角度（hook/标题 + 一句话立意），用 SSR 对每个角度打「内容引力」分，按最可能起量排序，选出最优角度。
> 依赖（下游技能，按名称调用，不重复实现）：
> - `audience-persona-sim` — 为当前 niche 合成受众 persona
> - `ssr-viral-score` — 把一段自由文本反应投影为 5 点引力分布

## 输入

- 必填：一个主题 / niche。示例：`用 Rust 重写 CLI 工具`、`Notion 风格的笔记 App`。
- 可选：目标平台（Reddit 子版块 / X / 小红书 / 抖音等）。平台决定 hook 的语气、长度与受众画像。
- 可选：目标受众假设（如果已知，优先用真实画像，其次才用 `audience-persona-sim` 合成）。

## 输出 schema

对每个候选角度输出一条记录（`rank` 从 1 开始，1 = 最优）：

```json
{
  "angle": "hook/标题 + 一句话立意",
  "mean_score": 4.1,
  "dist": [0.02, 0.06, 0.15, 0.42, 0.35],
  "top_quote": "最有代表性的正面自由文本（原样保留，含 persona 口吻）",
  "objection_quote": "负面/顾虑自由文本（原样保留）",
  "rank": 1
}
```

字段说明：

| 字段 | 含义 |
| --- | --- |
| `angle` | 该角度的 hook + 立意，便于人回看 |
| `mean_score` | 跨 persona 聚合后的引力均值（= `Σ r·p(r)`，r=1..5） |
| `dist` | 跨 persona 平均后的 5 类概率分布（1=跳过 → 5=必读并分享），长度必为 5，和为 1 |
| `top_quote` | 最能代表「会点开/互动/分享」的一条正面自由文本 |
| `objection_quote` | 最能代表「会跳过/不互动」或顾虑的一条负面自由文本 |
| `rank` | 按 `mean_score` 降序、再按区分度微调的相对名次 |

最终交付一份**排序表**（全部角度，含上述字段），并显式标出 Top 1 及推荐理由（定性理由 + 分数）。

## 步骤

### 1. 生成候选角度

为同一主题产出 **5–10 个**不同切入角度。每个角度 = `hook/标题` + 一句话立意。必须覆盖**不同情绪钩子**，且彼此可区分（不要同质换皮）：

| 情绪钩子 | 作用 | 示例（主题：用 Rust 重写 CLI 工具） |
| --- | --- | --- |
| 好奇 curiosity | 制造信息缺口 | `我把 ls 重写成 Rust，启动快了 11 倍——但我差点删库` |
| 实用 utility | 直接给可复用的价值 | `Rust 重写 CLI：5 个让二进制从 40MB 缩到 2MB 的配置` |
| 争议 controversy | 挑动立场对立 | `别再用 Go 写 CLI 了，Rust 才是 2025 的正确答案` |
| 炫耀 show-off | 满足身份/优越感 | `我开源了一个 3 万 Star 的 Rust CLI，附架构图` |
| 省钱 save-money | 利己动机 | `重写 CLI 让我把云账单砍掉 60%，做法全在这` |
| 对比 comparison | 借已知事物建立锚点 | `同一 CLI：Go vs Rust vs Zig 的真实 benchmark 对比` |

> 质量门槛：角度之间要能从「受众是谁 / 触发哪种情绪 / 传播理由」三点上说清差异；若两个角度只是换了词，先合并再继续。

### 2. 合成受众 persona

调用 `audience-persona-sim` 技能，为当前 niche 生成 **8–20 个** persona（覆盖不同平台习惯、兴趣、浏览场景、专业程度等）。

> 依据论文（`references/ssr-method.md` §6）：**persona/人口统计条件是区分度的关键**——去掉受众条件后，模型会一律给高分、失去区分度（correlation attainment 从 ~92% 跌到 ~50%）。所以 persona 的多样性直接决定最终排序是否有意义。

### 3. 逐角度 × 逐 persona：自由文本反应

对**每个角度 × 每个 persona**，让 LLM 以该 persona 视角写一段**自由文本**反应（不要求数字），回答：

> 「看到这个内容，我会不会点开 / 互动 / 分享？为什么？」

要点：

- 用该 persona 的第一人称口吻，写自然、具体、带情绪的理由，不要「It's good」式空话。
- 明确禁止输出 1–5 的整数分（直接要数字会回归中心、破坏区分度）。
- 采样温度 `T_LLM` 取 **0.5**（论文主流值），每个 (角度, persona) 组合可采样 `n≥1` 次（论文 `n=2`）取平均以稳定结果。
- 记录自由文本原文：它们是后续排序的**定性理由**，也是 `top_quote` / `objection_quote` 的来源。

### 4. SSR 打分（引用 ssr-viral-score）

调用 `ssr-viral-score` 技能，把每段自由文本投影为 **5 点引力分布**（pmf）。

落地做法（本项目已有实现，勿重写）：

- 锚点语句：`references/viral-anchor-sets.md` 的 Set A/B/C/D（每套 5 条，梯度语义 1=跳过 → 5=必读并分享）。
- 引擎：`scripts/ssr.py` 的 `ssr_pmf` / `ssr_pmf_multi_set`（余弦相似度 → 减最小相似度 → 归一化，`ε=0`、`T=1` 默认）。
- 嵌入：`text-embedding-3-small`（`scripts/ssr.py::openai_embed`）。
- 每段自由文本对 Set A/B/C/D 分别算 pmf，再**求平均**，得到该段文本最终的 5 点分布。

### 5. 聚合（跨 persona）

对每个角度，把它的全部 persona 的 pmf 聚合：

1. `dist` = 各 persona 的 5 点分布逐元素求平均（仍为概率向量，和=1）。
2. `mean_score` = 该平均分布的期望值 `Σ_{r=1..5} r · p(r)`。
3. `高分 persona 占比` = 单人期望分 `≥ 4` 的 persona 占比（衡量「有多少受众真正被打动」，而不仅是平均分）。
4. `是否中心化` = 看 `dist` 是**单峰集中**（共识强）还是**扁平/双峰**（争议大或反应分裂）。两者都是信号：高分 + 集中 = 稳；高分 + 扁平 = 可能靠争议起量但风险高；低分 + 集中 = 一致不感兴趣。

### 6. 排序（按区分度做相对排序，而非只看绝对分）

- 先按 `mean_score` **降序**排出初榜。
- 用论文 **correlation attainment（ρ）** 的思路做相对排序——核心教训是：**不要只看绝对分，要看角度之间的区分度**。论文指出真实数据里平均意向窄到 `4.0±0.1`，若你的结果也全挤在 4.0 附近，说明排序没有信息量。具体做三件事：
  1. **算区分度**：所有角度 `mean_score` 的标准差 `σ_between`。若 `σ_between` 极小（例如 < 0.2），视为「无区分度」，返回第 2 步加 persona 多样性、或第 1 步换更差异化的角度重跑，而不是硬排。
  2. **看相邻名次间隔**：报告相邻 `mean_score` 的差值；差值 < 0.05 的名次视为「并列」，标注为不稳定，不强行分出高低。
  3. **比对方差与噪音**：用「角度间方差 vs 角度内（跨 persona）方差」的比值作为区分度参考——角度间方差显著大于角度内方差，才说明排序是「内容差异」驱动而非 persona 抽样噪音。
- 结合 `top_quote` / `objection_quote` 做人工复核：分数相近时，定性理由更强的角度优先（SSR 的价值就在自由文本提供了可解释性）。

## 命令 / 参考文件

| 用途 | 命令 / 文件 |
| --- | --- |
| 跑 SSR 引擎自测（改引擎后必跑） | `python scripts/test_ssr.py`（应输出 `N tests passed`） |
| SSR 方法精馏（公式 Eq.7–9、ρ、KS） | `references/ssr-method.md` |
| 5 点引力锚点语句（Set A/B/C/D） | `references/viral-anchor-sets.md` |
| SSR 引擎实现（`ssr_pmf` / `ssr_pmf_multi_set` / `openai_embed`） | `scripts/ssr.py` |
| 合成受众 | 调用技能 `audience-persona-sim` |
| 文本 → 5 点引力分布 | 调用技能 `ssr-viral-score` |

## 验收

- [ ] **排序有区分度**：所有角度 `mean_score` **不完全相等**（`σ_between > 0`，理想 `≥ 0.2`）；存在明确 Top 1，且相邻名次间隔已标注（< 0.05 标「并列」）。
- [ ] **每个角度都附定性理由**：每条记录的 `top_quote` 与 `objection_quote` 来自第 3 步的自由文本原文，而非裸分或模型事后编造的「理由」。
- [ ] **persona 数量达标**：本次排序基于 8–20 个 persona，且 persona 属性在平台/兴趣/浏览场景上有差异（保证区分度）。
- [ ] **情绪钩子覆盖**：候选角度覆盖了至少 4 种情绪钩子（好奇/实用/争议/炫耀/省钱/对比）。
- [ ] **输出格式正确**：每个角度有 `angle / mean_score / dist(长度5且和≈1) / top_quote / objection_quote / rank`。
