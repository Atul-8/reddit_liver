---
name: post-audit-personas
description: 把人才库注入进去审一篇帖子或文章——20000 人受众库出「谁赞 / 谁无感 / 谁差评」三组画像与 STOP/UPVOTE 分数，6000 人 AI 警察库出「AI 味判定率 + 被点名的具体句子」。适用「这篇帖子会被谁赞」「有没有 AI 味」「发之前审一下」「改稿前后对比」。
---

# post-audit-personas — 人才库注入式审稿

> 角色：审计。**只审不改**——先出证据，改稿交给 `reddit-post-gen` 或作者。
> 两个库各司其职，不能互相替代：
> - `persona-library.json`（20000 人）→ 受众反应（click / upvote / 三组人群）
> - `persona-library-ai-police.json`（6000 人）→ AI 味判定（逐句 tell）
>
> 只跑一个 = 只审了一半。

---

## 1. 前置检查（缺一停）

| 项 | 检查 | 缺失处理 |
| --- | --- | --- |
| 人才库 | `$env:PERSONA_DIR` 指向 `../persona-library/references` | 先 clone persona-library |
| 主库 | `persona-library.json`（20000） | 同上 |
| AI 警察库 | `persona-library-ai-police.json`（6000） | 同上 |
| 嵌入 | `EMBED_BASE` 可达；本地 Ollama 或中转 | 见 §5 |
| Chat | `CHAT_BASE` / `CHAT_KEY` / `CHAT_MODEL`，`CHAT_MAX_TOKENS ≥ 2000` | 填 `.env` |

---

## 2. 两条审查线

### 2.1 受众线（20000 人）

```bash
python scripts/score_post.py --post posts/<name>.json
```

产物：

| 文件 | 内容 |
| --- | --- |
| `out/post_score_<click_tag>.json` | STOP / SCROLL / other / errors / SSR mean / low% / high% |
| `out/post_upvote_<up_tag>_text.json` | UPVOTE / NOVOTE / errors / SSR / upvotable% / whoa% |
| `out/upvote_segments_<up_tag>.json` | role / ecosystem / ai_attitude / tech 分组投票率 + 原话 |

**必须确认 `errors=0` 且 `other=0`**；不为 0 就重跑同一条命令（脚本按 pid 续跑，只补缺口）。

分组脚本是独立一步、**不读 `.env`**，一条龙命令里会因 `PERSONA_DIR` 回落而报
`FileNotFoundError: references\persona-library.json`；补跑：

```powershell
$env:PERSONA_DIR="..\persona-library\references"
python scripts/analyze_segments.py out/reactions_upvote_<up_tag>.jsonl out/upvote_segments_<up_tag>.json
```

### 2.2 AI 味线（6000 警察）

```bash
python scripts/score_ai_flavor.py --post posts/<name>.json --num 300
# 或纯文本文章
python scripts/score_ai_flavor.py --file docs/<article>.md --num 300
```

产物：

| 文件 | 内容 |
| --- | --- |
| `out/aiflavor_<tag>.jsonl` | 每条 `{pid, verdict, evidence, raw}`，可续跑 |
| `out/aiflavor_<tag>_summary.json` | 判定分布、仇恨强度加权占比、按攻击风格的 AI 率、高频 tell |

**关键指标**：
- `weighted_pct.AI` —— 按 `ai_hate_intensity` 加权的 AI 判定占比（**≤25% 视为通过**）；
- `top_evidence` —— 被逐字引用的 AI 味片段，**这就是要改的句子**；
- `per_style` —— hostile / historian / cold_analysis 最苛刻，line_by_line 最宽。

`verdict=UNKNOWN` 的条目是 `(error: empty content (finish_reason=length))`，
重跑同一条命令即可补齐；**不要把它当作「未判定」统计进去**。

---

## 3. 环境口径（可调，但汇报必须注明）

| 变量 | 全量口径 | 快速预审 |
| --- | --- | --- |
| `NUM_PERSONAS` | 20000 | 500–2000 |
| `REGIONS` | `foreign,domestic` | `foreign` |
| `PERSONA_LIB` | `persona-library.json` | 同左（AI 味线用脚本内置 ai-police） |
| `CHAT_WORKERS` | 20 | 20 |

**汇报必须写清样本量**：20000 与 500 的结论不能混着说。

---

## 4. 汇报结构（缺一节不算交付）

1. **分数**：STOP% / SCROLL%、UPVOTE% / NOVOTE%、SSR mean、low%/high%、upvotable%/whoa%。
2. **谁赞**：role / ecosystem 中投票率最高的组 + 他们中意的具体点（**原话引用**）。
3. **谁无感**：与品类无关的那组（典型是手上在跑别的项目的人）+ 原话理由。
4. **谁差评**：理由归类 + 各类占比（如「单板单次=玩具」「不解决我的具体问题」「缺 repo/数据」）+ 原话。
5. **AI 味结论**：加权 AI 占比 + `top_evidence` 里被点名的具体句子 + 改哪一句。
6. **可执行结论**：改什么能拉动哪组人；**不要**写「内容很好继续保持」这类空话。

---

## 5. 加速路径（可选）

嵌入阶段可走远端中转（GPU 节点），批量后实测 **18.0 ms/条**（本地 CPU 100.3 ms/条）：

```dotenv
EMBED_BASE=http://<relay-ip>/embed/v1
EMBED_KEY=<key>
EMBED_BATCH=64
```

`score_single_post.py` / `score_upvote.py` 已支持 `EMBED_KEY` 与批量预嵌入
（`warm_embed_cache`）；**单条一请求的旧路径在中转上会被 200ms RTT 吃死**（267ms/条）。

---

## 6. 硬规则 / 坑（都踩过）

- **只报分数不算汇报**：必须带三组人群画像，这是仓库 AGENTS.md 的硬规定。
- **AI 警察库必须用 `score_ai_flavor.py`**：`score_post.py` 只注入 `desc`+`stance`，
  `attack_style`/`check_criteria` 全部被忽略，跑出来只是普通观众反应。
- **`errors` 不算完成**：`(error: …)` 会写进 JSONL 但续跑时视为未完成并自动重试。
- **改了稿就换 tag**：`<tag>` 由内容 md5 前 8 位算出，改一个字符即换缓存文件，
  不会串味——所以改稿前后可以并排比对。
- **不要删 `out/reactions_*.jsonl` 与 `out/aiflavor_*.jsonl`**：那是断点续跑与审计凭证。
- **不换模型/供应商**：模型由用户当次指定，失败时排队重试，不自动切换。

---

## 7. 验收清单

- [ ] 受众线 `errors=0`、`other=0`；AI 味线无 `UNKNOWN`。
- [ ] 三组人群画像齐全（谁赞 / 谁无感 / 谁差评），每组至少 1 条原话。
- [ ] AI 味线给出加权占比与被点名的具体句子（不是泛泛而谈"有点 AI 味"）。
- [ ] 汇报写明样本量（20000 还是 500）与口径（REGIONS / PERSONA_LIB）。
- [ ] 结论可执行：指明改哪一句 / 补哪类证据能拉动哪组人。
