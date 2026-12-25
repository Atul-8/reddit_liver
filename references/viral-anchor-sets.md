# 内容引力 / 病毒传播潜力 — SSR 锚点语句集

> 用途：作为 SSR 流水线（见 `ssr-method.md`）的语义锚点。每条锚点对应 5 点 Likert 的一个分值，用于在嵌入空间（`text-embedding-3-small`）中把自由文本响应投影为概率质量函数（pmf）。
>
> 设计原则（继承自论文 App. C.1）：**短、通用、领域无关、构成梯度**。
>
> 梯度语义（本项目「内容引力 / 病毒传播潜力」量表）：
> - **1 分**：没兴趣 / 会跳过 / 不会互动
> - **2 分**：有点兴趣但很可能跳过
> - **3 分**：中性 / 不确定是否会互动
> - **4 分**：感兴趣 / 可能会 upvote、读完、互动
> - **5 分**：极有吸引力 / 必须读完并分享 / 很可能爆

> 每套恰好 5 条锚点，按分值 1 → 5 排列。语句为英文（它们是待嵌入的锚点）。建议在实际使用时对多套求平均（论文 `m=6`，本项目可用 3–4 套）。

---

## Set A — 吸引力 / 兴趣梯度（attraction / interest）

| 分值 | 锚点语句 |
| --- | --- |
| 1 | "I would skip this and not engage with it." |
| 2 | "This is mildly interesting but I would probably scroll past." |
| 3 | "I am not sure whether this is worth engaging with." |
| 4 | "This is interesting and I would likely read and upvote it." |
| 5 | "This is unmissable and I must read and share it." |

---

## Set B — 注意力 / 互动梯度（attention / engagement）

| 分值 | 锚点语句 |
| --- | --- |
| 1 | "This does not grab my attention and I would ignore it." |
| 2 | "This catches my eye a little but I would move on." |
| 3 | "This might hold my attention but I am undecided." |
| 4 | "This holds my attention and I would engage with it." |
| 5 | "This is compelling and I would eagerly share it with others." |

---

## Set C — 分享 / 病毒传播梯度（share / virality）

| 分值 | 锚点语句 |
| --- | --- |
| 1 | "This is forgettable and I would not share it." |
| 2 | "This is somewhat notable but not worth sharing." |
| 3 | "This is okay but I am unsure if I would share it." |
| 4 | "This is worth sharing and likely to get attention." |
| 5 | "This has huge viral potential and I must spread it." |

---

## Set D — 价值 / 影响力梯度（value / impact）

| 分值 | 锚点语句 |
| --- | --- |
| 1 | "This offers me nothing and I would skip it." |
| 2 | "This is of little value to me and I would likely skip it." |
| 3 | "This is of uncertain value and I might ignore it." |
| 4 | "This is valuable and I would read and upvote it." |
| 5 | "This is extremely valuable and I would definitely share it." |

---

## 使用说明

1. 每条锚点语句连同「内容自由文本响应」一起送入 `text-embedding-3-small` 得到向量。
2. 按 `ssr-method.md` 的 Eq. 7–9 计算每套锚点下的 pmf（`ε=0`、`T=1` 默认）。
3. 对 Set A/B/C/D（或更多）求平均，得到最终 pmf。
4. 若未来有真实「传播数据」可回标，可按论文建议在 `T=1` 附近对 `ε`、`T` 做优化，并/或动态生成锚点以最大化 KS similarity 与 correlation attainment `ρ`。
