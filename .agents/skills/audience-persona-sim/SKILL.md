---
name: audience-persona-sim
description: 当需要为一组内容/选题生成有区分度的合成受众画像（persona），以便让 LLM 以不同受众视角产出自由文本反应、供后续 SSR（Semantic Similarity Rating）内容引力评分使用时，加载本技能。把论文「人口统计 persona 条件化」移植为「平台受众画像条件化」：persona 条件化是 SSR 有效的关键——去掉 persona 后 correlation attainment 从 ~92% 跌到 ~50%，模型失去区分度、一律打高分。本技能输出 N 个（建议 8-20）彼此有区分度的平台受众画像，每条含 platform/role/interests/engagement_style/skepticism_level/attention_span/native_subreddits_or_communities/pain_points 字段，并浓缩为一句可注入 prompt 的人设描述。
---

# audience-persona-sim — 合成受众画像生成

> 角色：把论文「人口统计 persona 条件化」移植为「平台受众画像条件化」，为后续 SSR 评分生成 N 个有区分度的合成受众（synthetic persona）。
>
> 本技能是 SSR 流水线（见 `references/ssr-method.md`）的**第 1 步「合成受访者」**的上游：先造出有区分度的受众，再让 LLM 以每个受众视角写自由文本。

---

## 1. 原理（为什么必须做 persona 条件化）

论文结论（Maier et al. 2025，见 `references/ssr-method.md` §6）：

- **persona / 人口统计条件至关重要**。去掉全部人口统计特征后，SSR 的分布相似度 `K^xy` 反而更接近真实（可达 0.91），但 **correlation attainment 从 `ρ ≈ 92%` 跌到 `ρ ≈ 50%`**。
- 原因：没有 persona 的 LLM 会退化为「无差别受访者」，失去区分度，对任何内容**一律给出正向高分**，无法利用内容/选题中的实际信息，最终排序相关性崩掉。
- 推论（移植到本项目）：必须给**每个**合成受众注入具体、有区分度的画像，而不是让同一个「平均人」回答 N 次。

**一句话验收目标**：任何两个 persona 之间，必须能让 LLM 对同一内容给出**方向不同的自由文本**（有人想点、有人想喷、有人直接划走）。

---

## 2. persona 字段 schema

每个合成受众一个对象，字段固定如下（缺字段即视为未完成）：

| 字段 | 类型 | 说明 | 示例 |
| --- | --- | --- | --- |
| `platform` | string | 目标平台 | `Reddit` / `Hacker News` / `Product Hunt` / `X (Twitter)` / `Indie Hackers` |
| `role` | string | 该受众在平台上的身份/角色 | `资深潜水员` / `连续创业者` / `早期采用者` |
| `interests` | string[] | 关注的话题/领域（与目标 niche 对齐） | `["ML infra", "devtools", "量化交易"]` |
| `engagement_style` | enum | 互动风格 | `lurker` / `active commenter` / `sharer` / `skeptic` |
| `skepticism_level` | enum | 怀疑程度 | `low` / `medium` / `high` |
| `attention_span` | enum | 注意力时长 | `short` / `medium` / `long` |
| `native_subreddits_or_communities` | string[] | 常逛的板块/社区（按平台语义：Reddit=subreddit，HN=板块/thread 类型，PH=category，X=圈子/列表，IH=论坛分区） | `["r/LocalLLaMA", "r/MachineLearning"]` |
| `pain_points` | string[] | 痛点/兴奋点（决定其点赞、点踩、分享的触发点） | `["厌恶标题党", "对 benchmark 造假敏感", "爱收藏可复用工具"]` |

> 字段名 `native_subreddits_or_communities` 跨平台复用；非 Reddit 平台填入对应的原生社区即可（见 `references/persona-library.md` 各平台示例）。

---

## 3. 生成步骤

**输入**：目标平台 `P` + 目标 niche `N`（例如「Reddit + AI 编程助手」）。

1. **确定受众数量**：生成 **N 个（建议 8-20）** persona。数量过少（<4）区分度不足、pmf 平均不稳；过多（>20）冗余、LLM 反复产出相似文本。
2. **铺开角色 + 互动风格组合**：为每个 persona 分配**不重复**的 `role` 与 `engagement_style`。同一平台至少覆盖 `lurker` / `active commenter` / `sharer` / `skeptic` 四类风格各 1 个，并让 `skepticism_level` 在 low/medium/high 三档都有分布。
3. **对齐 niche**：`interests`、`pain_points`、`native_subreddits_or_communities` 必须围绕 niche `N` 写实，避免泛化（「喜欢科技」不是合格字段）。
4. **写一句人设**：把每个 persona 浓缩为**一句可注入 prompt 的「人设」描述**，供 SSR 评分时作为 system/user prompt 的前缀。格式：

   > `你是 {platform} 上的 {role}，常逛 {native_subreddits_or_communities}，关注 {interests}。你的互动风格是 {engagement_style}，怀疑度 {skepticism_level}，注意力 {attention_span}。你最在意/最反感：{pain_points}。`

5. **自检区分度**（见 §5 验收），不通过则回到步骤 2 调整 role/风格组合，禁止「换个名字重写一遍」。

> 可复用画像可直接从 `references/persona-library.md` 选取，再按 niche 改写 `interests` / `pain_points` / 社区字段。

---

## 4. 使用方式（如何喂给 SSR）

生成的 persona 是后续 SSR 评分环节（`ssr-method.md` 流水线）的输入：

1. 对每份内容/选题，为**每个** persona 独立构造 prompt：`<一句人设> + <内容/选题>`。
2. 让 LLM 以该 persona 的**第一人称视角**写自由文本，回答：「我会不会点开 / 互动 / 分享？为什么？」——**不要求数字**。
3. 对每条自由文本走 SSR：嵌入 → 余弦相似度 → pmf（锚点见 `references/viral-anchor-sets.md`）。
4. 汇总 N 个 persona 的 pmf，得到「引力分布」，再算 `K^xy` 与 correlation attainment `ρ`。

**关键纪律**：每个 persona 都是独立受访者，采样时不得共享同一份「平均人设」；否则等价于去掉 persona 条件化，`ρ` 会跌到 ~50%。

---

## 5. 验收（acceptance）

生成完成后逐项核对：

- [ ] persona 数量在 8-20 之间。
- [ ] 每条都具备 schema 全部 8 个字段，且字段值具体、与目标 niche 对齐（无「喜欢科技」类空话）。
- [ ] `role` 两两不重复；`interests` 两两不高度重叠。
- [ ] `engagement_style` 四类（lurker/active commenter/sharer/skeptic）至少各出现 1 次。
- [ ] `skepticism_level` 在 low/medium/high 三档均有分布，不全是 medium。
- [ ] 每条的「一句人设」可直接作为 prompt 前缀注入，读起来像「一个活人」而非「通用用户」。
- [ ] **区分度冒烟测试**：任取同一份内容，逐条 persona 让 LLM 口头说一句「会不会点开」；至少 3 个 persona 给出方向明显不同的反应（点/喷/划走/分享）。若几乎一致 → 打回，重铺 role/风格组合。

---

## 6. 命令与产物

- 产物位置：persona 集合建议落盘到项目 `references/` 或 `.ai/` 下，供 SSR 环节引用；本技能自身不产出代码。
- 复用库：`references/persona-library.md` 提供 Reddit / HN / PH / X / Indie Hackers 共 15 个可复用画像（含完整字段示例），按 niche 改写即可。
- 无独立测试命令；验收以 §5 的 checklist + 冒烟测试为准。
