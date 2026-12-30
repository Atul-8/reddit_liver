# 技术路线总览（TECH-ROUTE）

> 这份文档把散在 `.agents/skills/`、`embed_relay` 仓库、`out/` 报告里的东西收拢成一条线：
> 从「写一篇帖子」到「AI 味门禁」到「20000 人受众评分」到「报告的算力从哪来」。
> 快速上手看 [README](../README.md)；操作细节看对应技能；运维看 embed_relay 的
> [docs/DEPLOY.md](https://github.com/Atul-8/embed_relay/blob/main/docs/DEPLOY.md)。

---

## 1. 一句话

用合成受众库给一篇 Reddit 帖打分：**click（STOP/SCROLL）** 与 **upvote（UPVOTE/NOVOTE）**
两个维度，SSR 把每条自由文本反应投影成 5 点分布；再用一支 6000 人的「AI 警察」队伍
逐句挑 AI 味。写稿 → 门禁 → 评分 → 三组人群画像 → 改稿，闭环。

---

## 2. 仓库地图（4 个）

| 仓库 | 角色 | 状态 |
|---|---|---|
| `reddit_liver`（本仓库） | 评分流水线 + 技能 + 报告 | 活跃 |
| `persona-library`（`../persona-library`，公开） | 20000 主库 / 6000 IoT 库 / **6000 AI 警察库** | 已建好，只读引用 |
| `embed_relay`（私有） | 把 GPU 节点的 embedding 算力挂到公网入口（frp + nginx） | 已上线、已验证 |
| `thread-power-lab`（公开） | 被评分的项目本体（XIAO ESP32-C5 功耗实验） | 只读引用 |

人才库不入本仓库：`PERSONA_DIR=../persona-library/references`。

---

## 3. 技术路线总图

```
项目事实 / 角度
      │
      ▼
① 写稿  reddit-post-gen  ──► posts/<name>.json  { title, body, zh:{...}, image }
      │                        （opening 可选；默认 title+body，emoji 小节标 ≤7 个）
      ▼
② AI 味门禁  scripts/score_ai_flavor.py        6000 AI 警察
      │    VERDICT: AI|HUMAN|UNSURE + EVIDENCE(逐字引用)
      │    指标：按 ai_hate_intensity 加权的 AI 占比，阈值 ≤25%
      │    不通过 → 按 top_evidence 逐句改 → 重跑
      ▼
③ 受众评分  scripts/score_post.py  →  click + upvote 双维度
      │    click  : title + opening(或 body) → STOP/SCROLL  → 4 组锚点 SSR
      │    upvote : title + body          → UPVOTE/NOVOTE → 1 组锚点 SSR + 理由统计
      │    embedding：本机 CPU 或远端 GPU 中转（批量，见 §6）
      ▼
④ 人群画像  scripts/analyze_segments.py
      │    role / ecosystem / ai_attitude / tech 分组 + 原话
      ▼
⑤ 报告（先分数 → 谁赞 / 谁无感 / 谁差评 → 可执行结论）
```

---

## 4. 评分机制（为什么不是让模型直接打 1–5 分）

论文：Maier et al. 2025, *LLMs Reproduce Human Purchase Intent via Semantic Similarity
Elicitation of Likert Ratings*（arXiv:2510.08338）。直接打分回归中心、分布过窄；
正确做法是让 persona 写**自由文本反应**，再用嵌入余弦把文本投影到 5 条锚点上。

- **锚点**：`score_single_post.py` 用 4 组 × 5 条（click 的「我会不会看/会不会分享/有没有价值」），
  `ssr.py` 的 `UPVOTE_ANCHORS` 用 1 组 × 5 条（从「不赞」到「必须让更多人看到」）。
- **pmf**：`raw_i = sim_i − min(sim) + ε`，归一化；mean = Σ(i+1)·p_i。
- **关键口径**：STOP% = 会点开；SCROLL% = 划走；UPVOTE% = 读完会赞；
  SSR mean 1–5；low% = <2.5；high% = >3.5；upvotable% = SSR≥3.5；whoa% = SSR≥4.0。
- **tag 隔离**：click tag = md5(title+opening||body)[:8]；upvote tag = md5(title+gif+body)[:8]。
  改稿自动换缓存；`zh`/`image` 不影响 tag。
- **续跑**：每条反应立即 append JSONL；重跑按 pid 跳过有效记录；`(error: …)` 不算完成。
- **有效开头**：click 只认 `STOP`/`SCROLL`，upvote 只认 `UPVOTE`/`NOVOTE`；
  异常格式（`Actually STOP`、零宽字符）先规范化。
- **空 content 是 bug**：reasoning 模型吃满 `CHAT_MAX_TOKENS` 会返回空 → 抛错不兜底
  （`ERR-002`），因此 `CHAT_MAX_TOKENS ≥ 2000`。

---

## 5. AI 味门禁（第二套人才库）

`scripts/score_ai_flavor.py` 把 AI 警察的 `attack_style` / `check_criteria` /
`verdict_style` / `grammar_stance` / `trigger_line` 全部注入 prompt，输出：

```
VERDICT: AI | HUMAN | UNSURE - 一句话理由
EVIDENCE: 原文里最像 AI 的片段（逐字引用）
```

- 库：`persona-library-ai-police.json`，6000 人，12 种攻击风格，强度 1–5。
- 指标：按 `ai_hate_intensity` 加权的 **AI 占比**（阈值 ≤25%，n=200–300）。
- 用法：`python scripts/score_ai_flavor.py --post posts/x.json --num 300`；
  `--file docs/x.md` 也可审纯文本。产物 `out/aiflavor_<tag>.jsonl` + `_summary.json`。
- 实测教训：**公式化定义句**（`A = B ÷ C`）、`not X, but Y` 对仗、教学式转折、
  清单式收尾最容易被点名；每轮只改被点名的句子，整篇重写会引入新 tell。
- 门禁是抽样估计（n=200 约 ±5 个点），**同一稿子微调措辞后分数会明显波动**——
  它用于结构性改动，不适合当逐词判据。

---

## 6. 算力：本机 CPU vs 远端 GPU 中转（embed_relay）

> 本仓库有意把**向量化从本机显卡依赖里抽离**：用**云算力方案**做**端口投递**（embed_relay：
> GPU 机主动出站建隧道，云端只暴露一个带 Key 的入口），调用方不需要显卡；
> 用户也可按自身电脑情况退回本机 Ollama（CPU/GPU 都行）。两条路只差 `EMBED_BASE` / `EMBED_KEY`。

### 6.1 为什么

- 本机无 NVIDIA GPU，Ollama 走 CPU：bge-m3 约 **77–100 ms/条**，20000 条约 33 分钟。
- 2026-12-23 接通远端 GPU 节点（经阿里云中转，批量 64 实测 **18 ms/条**，20000 条约 6 分钟）。
- 关键前提三条同时满足才快：**GPU 在用 / Ollama ≥0.40 / 客户端批量**。
  实测记录：Ollama 0.32.15 即使 GPU 在用也是 ~264ms/条（无批量优化）；
  单条一请求会被 ~200ms 公网 RTT 吃死。

### 6.2 拓扑

```
[GPU 节点] frpc --出站--> 阿里云 frps :7000 ──► 127.0.0.1:17002 ──► nginx :80 /embed/
                                                                      ▲ Bearer EMBED_KEY
                                                    调用方 EMBED_BASE=http://<relay-host>/embed/v1
```

- 入口：`http://<relay-host>/embed/v1/embeddings`（**不新开端口**，走 nginx 路径）。
  `<relay-host>` = 你部署 `embed_relay` 的服务器地址（部署文档见 embed_relay 仓库）。
- 注册：`/enroll/<一次性码>/frpc.toml`（`scripts/bootstrap.py --enroll <code>` 一条命令装好客户端）。
- 诊断：`/diag/version` `/diag/ps`（看 `size_vram` 判 GPU）/`/diag/tags`、`/report/`；
  调用方一条命令：`python scripts/diag.py`（在 embed_relay 仓库）。
- 服务器侧部署：`server/deploy_relay.py status|deploy|rollback`（自动备份 + `nginx -t` 失败回滚）。
- 安全：frp 代理只绑回环 `proxyBindAddr=127.0.0.1`；独立 EMBED_KEY 与 frp token 分离；
  `secrets/` 与 `.env` 均 gitignored。

### 6.3 调用方环境变量（本仓库脚本已支持）

| 变量 | 值 | 说明 |
|---|---|---|
| `EMBED_BASE` | `http://<relay-host>/embed/v1` 或 `http://127.0.0.1:11434/v1` | 中转 / 本机 |
| `EMBED_KEY` | relay key（`secrets/embed-key.txt`） | 缺省为 `ollama`（本机无需鉴权） |
| `EMBED_BATCH` | **256** | 2000×4 并发会把节点 llama runner 打死（400 tokenize refused） |
| `EMBED_CONCURRENCY` | **2** | 同上；256×2 实测稳定 |
| `EMBED_TIMEOUT` | **600** | `ssr.py` 默认 120s，大批量不够 |
| `EMBED_CACHE_FILE` | `out/emb_<tag>.jsonl` | 向量落盘缓存，崩溃重跑不重付嵌入账 |

> `scripts/ssr.py` 里 `api_key="ollama"` 是占位；有 `EMBED_KEY` 时用它做 Bearer。
> `modes`: `score_single_post.py` / `score_upvote.py` 在 `warm_embed_cache()` 里批量预嵌，
> 打分循环命中内存缓存；`--skip-segments` 等参数见 `score_post.py`。

---

## 7. 全量 20000 人怎么跑（2026-12-23 实战沉淀）

单进程 20 并发约 3 小时；下面这套约 **1 小时**：

1. **分片并行生成**：`SHARD_IDX=i`, `SHARD_COUNT=4` → 每片只做 `todos[i::4]`，写
   `out/reactions_<dim>_<tag>__s{i}.jsonl`。**分片只生成不嵌入**；嵌入与统计只由
   汇总进程（不带 SHARD env）做，否则 4 个分片各嵌一遍全量会把远端节点打死。
2. **多模型池**：`CHAT_MODEL` 支持逗号分隔，`call_chat` 每次随机挑一个。先实测再入池
   （2026-12-23：`deepseek-v4-flash-0731` 2.5s、`deepseek-v4.1-flash-1214` 2.5s、
   `deepseek-v4.1-flash-1017` 2.9s、`MiniMax-M2.5` 4.0s、`qwen3.8-flash` 4.7s 合规）；
   聚合吞吐 ~17 条/秒（4 分片 × 24 workers）。
3. **嵌入**：远端批量 256×2 + 向量缓存 + 6 次重试（网关/隧道偶发 502）。
4. **合并 + 分组**：汇总进程直接出分；`analyze_segments.py` 不读 `.env`，
   需显式 `$env:PERSONA_DIR="..\persona-library\references"`。

编排器参考：`.tools/orchestrate_c5_par.py`（不在库内，逻辑见技能
`post-score-pipeline`「全量 20000 人跑法」一节）。

---

## 8. 已跑过的帖子与实测结果

| 帖子 | 日期 | 口径 | click | upvote |
|---|---|---|---|---|
| `posts/thread-power.json`（仓库样例） | 早前 | 20000 | STOP 61% / SSR 2.748 | 75% / SSR 2.912 / upvotable 29% |
| `posts/my-post.json`（第一版测试帖，未入库） | 2026-12-22 | 20000 | STOP 54.2% / SSR 2.675 | 70.7% / SSR 3.054 / upvotable 43.9% |
| `posts/thread-power-c5.json`（讨论式重写版） | 2026-12-23 | 20000 | **STOP 60.7%** / SSR 2.756 | **76.4%** / SSR 3.074 / upvotable 39.8% / whoa 2.1% |

> 注：thread-power-c5 的分数对应 2026-12-23 定稿（`tag` `e207a681` / `b1cee745`）；
> 之后删 opening、加 emoji 的版本 `tag` 变更（`zh`/`image` 不影响 tag，但 body 变了），
> 尚未重跑全量——正文语义相同，仅版式变化。
> 报告：`out/post_report_thread_power_c5.md`。AI 味门禁：该定稿 n=300 加权 AI **19.4%**（≤25% 通过）。

三组人群（thread-power-c5 实测）：谁赞 = 正在选型的人（tech journalist 81%、种草党 77%、
hardware tinkerer 77%）；谁无感 = 手上跑别的项目的人（ROS2/QMK/monorepo）；
谁差评 = 「这类玩意儿是玩具」品类偏见（高频原话）。

---

## 9. 踩过的坑（错误卡）

| 编号 | 现象 | 根因 | 处置 |
|---|---|---|---|
| ERR-002 | upvote 一批被写成 "I would probably scroll past..." | `finish_reason=length` + 空 content 被兜底成假文本 | 抛错不兜底；`CHAT_MAX_TOKENS≥2000` |
| ERR-003 | 全量连跑三次无新数据 | 漏传 `POST_FILE` 跑错对象（落回内置示例帖并覆盖 out 产物）；漏 `SHARD_IDX`；函数内 `import random` 造成 `UnboundLocalError`；孤儿 python 进程；远端 runner 被大批量打死 | 显式 env dict 编排器；分片只生成；`EMBED_BATCH=256/并发 2`；清场子进程 |
| — | 正确 Key 返回 403 空 body | nginx 透传公网 Host，Ollama 拒绝非 localhost Host | 固定 `proxy_set_header Host 127.0.0.1:11434` |
| — | nginx 报 duplicate default server | 备份 `.bak` 落在 `sites-enabled/` | 备份移到 `/root/embed-relay-backups/` |
| — | frps 起不来 | 打码后的 `***` 被写回 frps.toml | 读取待写回配置时 `mask=False` |
| — | `frpc.exe` 启动即退出 `-1` | 本机杀软拦截 | 客户端包内加白名单说明 + `检查GPU.bat` |
| — | 算力机 0.32.15 只有 264ms/条 | 老版本无批量优化 | 升 Ollama 0.40.x + 客户端批量 |

---

## 10. 文档地图

| 想找什么 | 去哪看 |
|---|---|
| 快速开始 / 评分怎么读 | [README](../README.md) |
| 全量 20000 人跑法、分片、多模型、嵌入参数 | `.agents/skills/post-score-pipeline/SKILL.md` |
| 写稿规则、双语契约、AI 味迭代 | `.agents/skills/reddit-post-gen/SKILL.md` |
| 审稿汇报格式（三组人群） | `.agents/skills/post-audit-personas/SKILL.md` |
| 中转架构、部署、验证、排障 | `embed_relay` 仓库 `README.md` + `docs/DEPLOY.md` |
| 实际评分报告 | 本地 `out/post_report_thread_power_c5.md`（`out/` 不入库；分数汇总见 §8） |
| 踩坑与错误卡 | 本文 §9（含 ERR-002 / ERR-003 摘要） |

---

许可：本仓库自有代码与文档为 **Apache License 2.0**（[LICENSE](../LICENSE)、[NOTICE](../NOTICE)）；
`persona-library` 同为 Apache-2.0；论文文本归原作者所有（arXiv 许可），不在 Apache-2.0 覆盖范围内。
