---
name: ssr-viral-score
description: 当需要把一段关于内容/选题的受众自由文本反应，映射为 5 点「内容引力/病毒传播潜力」Likert 分布并打分时使用。SSR 方法不直接要 1–5 分（会回归中心），而是让 LLM 写自由文本，再用嵌入余弦相似度把文本投影到锚点梯度上，输出概率质量函数（pmf）、均值分与分布形态。
---

# SSR 病毒传播潜力评分引擎 — 使用说明书

## 1. 角色与适用场景

本技能是核心评分引擎的**使用说明书**。输入：

- **候选内容 / 角度**（一条内容、帖子、选题或项目介绍方向）；
- **合成受众的自由文本反应**（`response_text`，一段自然语言，通常来自上游 `content-angle-rank` / 合成受众对这条角度的定性反应，也可以是 `top_quote` 正面亮点 + `objection_quote` 负面顾虑拼合而成）。

输出：把这段自由文本投影到 5 点「内容引力 / 病毒传播潜力」Likert 量表上，得到：

1. **概率分布 `pmf`**（长度 5，`pmf[i-1]` = 分值 `i` 的概率）；
2. **均值分** `mean = Σ i·p_i`；
3. **top 类别**与**分布形态**（是否窄峰 / 是否中心化）。

> 关键原则：**不要直接让 LLM 打 1–5 分**。直接要数字会回归中心（DLR 问题，见 `references/ssr-method.md`）。SSR 的正确做法是：LLM 只写自由文本，用嵌入余弦相似度把文本投影到锚点梯度上。

## 2. 原理（简）

SSR（Semantic Similarity Rating，Maier et al. 2025）五步流水线：

1. 合成受访者 + persona 条件，让 LLM 输出**自由文本**反应（不要求数字）；
2. 用 `text-embedding-3-small` 把「自由文本 + 5 条锚点语句」都嵌入为向量；
3. 计算自由文本向量与每条锚点向量的**余弦相似度** `γ`；
4. 映射为 pmf：`p(r) ∝ γ(σ_r, t) − γ(σ_ℓ, t) + ε·δ_{ℓ,r}`，其中 `σ_ℓ` 为该集合中相似度最小的锚点，`ε` 默认 0，再归一化；
5. 温度平滑 `p(r,T) ∝ p(r)^(1/T)`，`T` 默认 1；多套锚点求平均得到最终 pmf。

完整推导与公式、成功指标（KS similarity、correlation attainment ρ）、局限性见 `references/ssr-method.md`。

## 3. 依赖的共享资产（只读引用）

| 资产 | 路径 | 作用 |
| --- | --- | --- |
| SSR 引擎 | `scripts/ssr.py` | `cosine_similarity` / `ssr_pmf` / `ssr_pmf_multi_set` / `openai_embed` |
| 锚点集 | `references/viral-anchor-sets.md` | Set A/B/C/D 四套锚点，每套 5 条，对应分值 1→5 |
| 方法论 | `references/ssr-method.md` | SSR 公式、原理、指标、局限 |

这些是**共享只读资产**：本技能只引用、不修改。锚点语句以 `viral-anchor-sets.md` 为准；若脚本或锚点有更新，以文件实际内容为准，不要凭记忆改写。

## 4. 精确调用流程

1. **读锚点**：读 `references/viral-anchor-sets.md`，取 Set A/B/C/D 四套锚点，每套恰好 5 条，按分值 1→5 排列。构造 `anchor_sets = [set_a, set_b, set_c, set_d]`。
2. **嵌入**：用 `scripts/ssr.py` 的 `openai_embed` 把「自由文本 + 全部锚点」嵌入。需要环境变量 `OPENAI_API_KEY`；用 `model="text-embedding-3-small"`；若走代理 / 兼容端点，用 `base_url` 参数（例如 `"https://api.openai.com/v1"`，`/embeddings` 由函数自动拼接）。
   - 注意：`openai_embed(texts, ...)` 接收**文本列表**并返回**向量列表**（按输入顺序），因此 `embed_fn` 必须把「单条文本 → 单个向量」包一层：取返回列表的第 `[0]` 项。
3. **算 pmf**：调用 `ssr_pmf_multi_set(response_text, [set_a, set_b, set_c, set_d], embed_fn, epsilon=0.0, temperature=1.0)`，得到长度 5 的概率分布。
4. **算均值与形态**：`mean = Σ (i+1)·pmf[i]`（分值 1..5）；`top = argmax`；观察分布形态（是否窄峰 / 中心化 / 平坦）。

## 5. 可直接运行的代码片段

在项目根目录运行（或把项目根加入 `PYTHONPATH`）。`scripts/` 无 `__init__.py`，但 Python 3 的 namespace package 可直接 `import scripts.ssr`。

```python
import os
import math
from functools import partial

# 项目根在 sys.path 上（在项目根目录运行即可），namespace package 可直接导入
import scripts.ssr as ssr

# ---- 1) 锚点：与 references/viral-anchor-sets.md 保持一致（每套 5 条，分值 1→5）----
set_a = [
    "I would skip this and not engage with it.",
    "This is mildly interesting but I would probably scroll past.",
    "I am not sure whether this is worth engaging with.",
    "This is interesting and I would likely read and upvote it.",
    "This is unmissable and I must read and share it.",
]
set_b = [
    "This does not grab my attention and I would ignore it.",
    "This catches my eye a little but I would move on.",
    "This might hold my attention but I am undecided.",
    "This holds my attention and I would engage with it.",
    "This is compelling and I would eagerly share it with others.",
]
set_c = [
    "This is forgettable and I would not share it.",
    "This is somewhat notable but not worth sharing.",
    "This is okay but I am unsure if I would share it.",
    "This is worth sharing and likely to get attention.",
    "This has huge viral potential and I must spread it.",
]
set_d = [
    "This offers me nothing and I would skip it.",
    "This is of little value to me and I would likely skip it.",
    "This is of uncertain value and I might ignore it.",
    "This is valuable and I would read and upvote it.",
    "This is extremely valuable and I would definitely share it.",
]
anchor_sets = [set_a, set_b, set_c, set_d]

# ---- 2) embed_fn：单条文本 → 单个向量 ----
# openai_embed 接收列表、返回列表，这里取 [0] 得到单条向量。
# 走代理/兼容端点时把 base_url 改为对应端点（默认 https://api.openai.com/v1）。
def embed_fn(text: str):
    return ssr.openai_embed(
        [text],
        api_key=os.environ["OPENAI_API_KEY"],
        model="text-embedding-3-small",
        base_url=None,          # 例如 "https://api.openai.com/v1"
    )[0]

# 等价写法（functools.partial 再包一层取 [0]）：
# _raw = partial(ssr.openai_embed,
#                api_key=os.environ["OPENAI_API_KEY"],
#                model="text-embedding-3-small",
#                base_url=None)
# embed_fn = lambda t: _raw([t])[0]

# ---- 3) 算 pmf ----
response_text = "<这里放入 LLM 生成的自由文本反应>"
pmf = ssr.ssr_pmf_multi_set(
    response_text,
    anchor_sets,
    embed_fn,
    epsilon=0.0,
    temperature=1.0,
)

# ---- 4) 均值分 / top 类别 / 分布形态 ----
mean = sum((i + 1) * p for i, p in enumerate(pmf))          # 分值 1..5
top = max(range(1, 6), key=lambda i: pmf[i - 1])
peak = max(pmf)

print("pmf (1..5):", [round(p, 4) for p in pmf])
print("sum  =", round(sum(pmf), 6))                          # 验收：应等于 1
print("mean =", round(mean, 3))                              # 验收：应落在 1..5
print("top category =", top)
print("shape:", "peaked" if peak >= 0.4 else
                "centered/neutral" if top == 3 else "flat")
```

## 6. 解读与验收

- **概率和为 1**：`sum(pmf)` 应等于 `1.0`（容差 `1e-6`，`ssr.py` 内部已保证）。
- **均值分落在 1–5**：`mean ∈ [1, 5]`，且方向应与自由文本的情感倾向一致（正面反应 → 高分，负面/跳过 → 低分）。
- **top 类别**：`argmax` 得到的分值，应与文本语义吻合。例如文本含「must read and share」→ top 应为 4 或 5。
- **分布形态（锚点是否有效）**：
  - 分布**明显偏离中心化/平坦**（top 概率显著高于均匀值 `0.2`，且峰值不在 3）→ 锚点有效地区分了该反应。
  - 分布**几乎均匀**（≈ `[0.2]*5`）或**始终峰值在 3** → 该文本本身中性/模糊，或嵌入/锚点未拉开差异；需检查文本是否有实质内容、嵌入是否成功。
  - 注意 `ε=0` 的副作用：单套锚点内相似度最小的那条概率恒为 0；多套平均后仍可能偏低但不一定为 0。这是公式特性，非 bug。

## 7. 无 API key 时的降级

无 `OPENAI_API_KEY` 时，允许用**本地确定性 `embed_fn` 占位**，但**只用于流程验证**（确认 pipeline 能跑通、sum=1、mean∈[1,5]），**不用于真实评分**（它只捕捉字面相似度，无语义）。

```python
import hashlib

def deterministic_embed(text: str, dim: int = 256):
    """流程验证占位：字符 3-gram 词袋 + 哈希投影，确定性、无语义。"""
    vec = [0.0] * dim
    grams = [text[i:i + 3] for i in range(len(text) - 2)]
    for g in grams:
        h = int(hashlib.md5(g.encode("utf-8")).hexdigest(), 16)
        vec[h % dim] += 1.0
    norm = math.sqrt(sum(v * v for v in vec))
    return [v / norm for v in vec] if norm else [0.0] * dim

embed_fn = deterministic_embed  # 仅流程验证；真实评分必须换 openai_embed
```

真实评分时，务必切回第 5 节的 `embed_fn`（`openai_embed` + `text-embedding-3-small`）。
