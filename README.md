# reddit_liver — 合成受众内容评分（SSR）

用一套 20,000 人的合成受众库（persona library）给一篇帖子打两个维度的分：
**点不点开（click: STOP/SCROLL）** 和 **赞不赞（upvote: UPVOTE/NOVOTE）**，并用 SSR
（Semantic Similarity Rating）把每条自由文本反应投影成 5 点 Likert 分布。

- 输入：一篇帖子的 `title` / `body`（`opening` 可选，缺省用 body）
- 输出：两个维度的比例 + SSR 均值 + 分组人群画像（谁赞 / 谁无感 / 谁差评）
- 本仓库 = 评分流水线 + 方法 + 技能；**人才库本体是独立仓库**（见下）

> **技术路线总览：[docs/TECH-ROUTE.md](docs/TECH-ROUTE.md)** —— 写稿 → AI 味门禁 →
> 双维度评分 → 人群画像；含远端 GPU 嵌入中转（embed_relay）、全量 20000 人跑法、
> 实测结果、踩坑与文档地图。
>
> **License: Apache-2.0** · 人才库 [persona-library](https://github.com/Atul-8/persona-library) 同为 Apache-2.0。

---

## 1. 基于什么

方法来自论文：

> Maier et al., *"LLMs Reproduce Human Purchase Intent via Semantic Similarity Elicitation of Likert Ratings"*, [arXiv:2510.08338](https://arxiv.org/abs/2510.08338)（PyMC Labs / Colgate-Palmolive, 2025）

论文的关键洞察：让 LLM **直接打 1–5 分会「回归中心、分布过窄」**（打分失效）。正确做法是：

1. 在 persona 条件下让 LLM 写**自由文本**反应（不要求数字）；
2. 用**嵌入余弦相似度**把自由文本投影到 **5 条锚点**上，得到 5 点分布（pmf）。

本仓库把「购买意向」换成「内容引力 / 点赞意愿」，把「人口统计 persona」换成
**合成社区人物库**（20,000 人：硬件玩家、固件工程师、学生、潜水党、杠精……）。

## 2. 要做什么（产出）

| 维度 | 刺激内容 | 每个 persona 的输出 | 统计 |
|---|---|---|---|
| click | `title` + `opening` | `STOP — …` 或 `SCROLL — …` + 理由 | STOP/SCROLL 比例、SSR mean、low%/high% |
| upvote | `title` + `body`（+ 可选 gif 描述） | `UPVOTE — …` 或 `NOVOTE — …` + 理由 | UPVOTE/NOVOTE 比例、SSR mean、upvotable%≥3.5、whoa%≥4.0 |

**汇报纪律**：只报分数不算完成，必须带三组人群画像（`AGENTS.md`）

1. 谁在赞（role / ecosystem 维度 + 他们中意的具体点，原话引述）
2. 谁不感兴趣（通常是品类无关，原话理由）
3. 谁差评（理由分类 + 各类占比）

## 3. 怎么做（关键节点）

```
post JSON
   │
   ├─ Node 0  环境检查：Ollama bge-m3 可用 | CHAT_KEY 可用 | PERSONA_DIR 指向人才库
   │
   ├─ Node 1  click 维度
   │          scripts/score_single_post.py
   │          逐 persona 调 chat → 立即 append 到 out/reactions_click_<tag>.jsonl
   │          → 过滤/续跑（只认 STOP/SCROLL 开头）→ SSR 嵌入 → out/post_score_<tag>.json
   │
   ├─ Node 2  upvote 维度
   │          scripts/score_upvote.py
   │          逐 persona 调 chat → append out/reactions_upvote_<tag>.jsonl
   │          → SSR(UPVOTE_ANCHORS) → out/post_upvote_<tag>_text.json
   │
   ├─ Node 3  分组人群画像
   │          scripts/analyze_segments.py <reactions.jsonl> <segments.json>
   │          按 role / ecosystem / ai_attitude / tech 分组，带原话理由
   │
   └─ Node 4  报告：先分数 → 三组人群 → 可执行结论
```

**关键节点（细节）**

- **tag 隔离**：每个帖子的 `<tag>` = 帖子内容（title+opening / title+gif+body）的 md5 前 8 位。
  换帖子/改内容 ⇒ 自动换缓存文件，不会串味。
- **断点续跑**：每条反应**立即**写 JSONL；重跑时先读回已完成部分，只补未完成的 pid。
- **错误不算完成**：`(error: …)` 记入 JSONL，续跑时视为未完成并自动重试；有效记录只认
  `STOP/SCROLL`（click）或 `UPVOTE/NOVOTE`（upvote）开头。
- **空 content 是 bug 不是反应**：reasoning 模型（`deepseek-flash` / `glm-5.x`）会把 token
  花在思考上；`finish_reason=length` + 空 content 时必须抛错（`ERR-002`），
  **不能兜底成一句文本**。因此 `CHAT_MAX_TOKENS >= 2000`。
- **续跑检查**：跑完确认 `errors=0`、`other=0`；否则再跑一次（只补错误）。
- **评分不是点数**：SSR mean 来自每条自由文本对 5 条锚点的余弦相似度分布（见 `scripts/ssr.py`）。
- **AI 味门禁（第二套库）**：`scripts/score_ai_flavor.py` 用 6000 人 AI 警察库逐句挑 AI 痕迹；
  写稿后、发布前跑，加权 AI 占比 ≤25% 为过（细节见 `docs/TECH-ROUTE.md` §5）。
- **全量算力**：20000 人单进程约 3 小时；分片并行 + 多模型池 + 远端 GPU 批量嵌入可压到约 1 小时
  （见 `docs/TECH-ROUTE.md` §6–7 与 `post-score-pipeline` 技能）。

## 4. 依赖

| 依赖 | 说明 |
|---|---|
| Python 3.10+ | 只用标准库（`urllib` / `json` 等），**不需要 pip install** |
| 嵌入（bge-m3） | **向量化已从「本机显卡依赖」解耦**：本仓库采用**云算力方案**——GPU 机出站隧道 + 云端端口投递（`embed_relay`，见 [TECH-ROUTE §6](docs/TECH-ROUTE.md)），调用方只填 `EMBED_BASE` / `EMBED_KEY`，本机不需要显卡。也可以退回本机 Ollama（`http://127.0.0.1:11434/v1`，`ollama serve` + `ollama pull bge-m3`）。**用户按自身电脑情况二选一** |
| Chat LLM | OpenAI 兼容 `/chat/completions`：`CHAT_BASE` / `CHAT_KEY` / `CHAT_MODEL`（推荐 DeepSeek 官方 `deepseek-flash`；`CHAT_MAX_TOKENS>=2000`） |
| 人才库 | **内置样例随仓库走**：`references/persona-sample.json`（200 人）+ `persona-sample-ai-police.json`（80 警察），开箱即跑；**全量库在独立仓库** [`persona-library`](https://github.com/Atul-8/persona-library)（已开源）→ 克隆到 `../persona-library`，`PERSONA_DIR` 指向它的 `references/` |
| 网络 | LLM API 需要外网；GitHub 拉取可用代理（见排障） |

**人才库**（不放进本仓库，体积大且独立演进）：

| 库 | 人数 |
|---|---|
| `persona-library.json` 主库 | 20,000（foreign 10,000 + domestic 10,000） |
| `persona-library-iot.json` | 6,000（Zigbee / ESPHome / 传感器 / 智能家居 / Thread / 低功耗） |
| `persona-library-ai-police.json` | 6,000（AI 警察：12 种攻击风格 + 咬文嚼字检查项） |

人才库仓库自带生成器与硬验收器（`scripts/acceptance_check.py` 13 项 + `scripts/cross_library_check.py` twins=0）。

## 5. 快速开始（新机器，5 步跑通）

```bash
# 1) 克隆本仓库
git clone https://github.com/Atul-8/reddit_liver.git
cd reddit_liver

# 2) 嵌入：按电脑情况二选一（向量化不绑定本机显卡）
#   A. 云算力方案（推荐，无需本地显卡）：embed_relay 中转，在 .env 里设
#      EMBED_BASE=http://<relay-host>/embed/v1    EMBED_KEY=<relay key>
#      部署与接入见 docs/TECH-ROUTE.md §6
#   B. 本机 Ollama（有显卡或只想本地跑）
ollama pull bge-m3
ollama serve            # 常驻，默认 127.0.0.1:11434

# 3) 配置（默认用内置样例库，开箱即跑）
cp .env.example .env    # Windows: Copy-Item .env.example .env
# 只需编辑 .env 里的 CHAT_KEY / CHAT_BASE / CHAT_MODEL
# （样例库 references/persona-sample.json 已随仓库带上，200 人 + 80 AI 警察）

# 4) 自检
python scripts/test_ssr.py     # 期望：8 tests passed
python scripts/smoke_e2e.py    # 期望：SMOKE TEST PASSED

# 5) 评分（示例帖子）
python scripts/score_post.py --post posts/thread-power.json
```

`score_post.py` 会依次跑 click → upvote → 分组，并打印输出文件名。
样例库规模小，分数只够验证链路；换全量库见下。

### 跑全量 20,000 人（可选）

全量人才库在**独立仓库**（已开源）：`git clone https://github.com/Atul-8/persona-library.git ../persona-library`，
然后 `.env` 里改三行：

```dotenv
PERSONA_DIR=../persona-library/references
PERSONA_LIB=persona-library.json
NUM_PERSONAS=20000
```

AI 警察库（`persona-library-ai-police.json`，6000 人）也在该仓库；
没有它时 `score_ai_flavor.py` 自动回退内置 80 人样例。

### 新帖子的输入格式

`posts/<name>.json`：

```json
{
  "title": "帖子标题",
  "body": "完整正文",
  "zh": {"title": "中文标题", "body": "中文语义对照稿（仅供讨论，不参与评分）"},
  "image": "（可选）配图描述",
  "gif": "（可选）gif 描述，仅 GIF_MODE=1 时使用"
}
```

`opening` 可选：Reddit 实际只有标题+正文，默认不写（click 维度自动回退用 body）。
写稿规范见 `.agents/skills/reddit-post-gen/SKILL.md`。

然后：`python scripts/score_post.py --post posts/<name>.json`

## 6. 配置项（环境变量 / `.env`）

| 变量 | 默认 | 说明 |
|---|---|---|
| `CHAT_BASE` | zhipu | OpenAI 兼容 base；DeepSeek 官方 = `https://api.deepseek.com` |
| `CHAT_KEY` | — | LLM key（**只放 .env / 环境变量，不入库**） |
| `CHAT_MODEL` | `glm-5.3-flash` | 推荐 `deepseek-flash`；支持**逗号分隔多模型池**（每次调用随机挑一个，网关侧负载均衡） |
| `CHAT_MAX_TOKENS` | 1200 | reasoning 模型用 **2000**（否则空 content） |
| `CHAT_WORKERS` | 32 | 并发（单进程 20 稳定；4 分片 × 24 需网关有余量） |
| `CHAT_TIMEOUT` | 60 | 单次请求超时秒（建议 180） |
| `EMBED_BASE` / `EMBED_MODEL` | Ollama / `bge-m3` | 嵌入服务；可指向远端中转 `http://<relay-host>/embed/v1` |
| `EMBED_KEY` | `ollama` | 远端中转的 Bearer key（本机 Ollama 无需鉴权，保持默认） |
| `EMBED_BATCH` | 64 | 预嵌入每批条数（中转用 **256**；2000×4 会打死远端 runner） |
| `EMBED_CONCURRENCY` | 4 | 预嵌入并发批数（中转用 **2**） |
| `EMBED_TIMEOUT` | 600 | 单次嵌入请求超时秒（`ssr.py` 默认 120 不够大批量） |
| `EMBED_CACHE_FILE` | — | 向量落盘缓存 `out/emb_<tag>.jsonl`（崩溃重跑不重付嵌入账） |
| `SHARD_IDX` / `SHARD_COUNT` | — | 分片并行生成：只做 `todos[i::N]`，写 `__s{i}.jsonl`；**不设=汇总进程** |
| `PERSONA_DIR` | 本仓库 `references/` | 用内置样例时保持默认；全量库设为 `../persona-library/references` |
| `PERSONA_LIB` | `persona-library.json` | 样例 `persona-sample.json` / 全量 `persona-library.json` / `-iot` / `-ai-police` |
| `NUM_PERSONAS` | 1000 | 全量 = 20000（主库） |
| `REGIONS` | foreign | 全量 = `foreign,domestic` |
| `POST_FILE` | — | 帖子 JSON（`score_post.py` 自动设置；**单独跑子脚本时必须显式传**） |
| `POST_TAG` | 内容 md5 | 手动覆盖缓存 tag（一般不用） |

`.env` 由脚本自动读取；真实环境变量优先于 `.env`。
注意：`analyze_segments.py` **不读 `.env`**，单独跑要显式 `$env:PERSONA_DIR`。

## 7. 评分怎么读

| 文件 | 内容 |
|---|---|
| `out/post_score_<click_tag>.json` | stop / scroll / other / errors / ssr_mean / low_pct / high_pct |
| `out/post_upvote_<up_tag>_text.json` | upvote / novote / errors / ssr_mean / upvotable(≥3.5) / whoa(≥4.0) + top reasons |
| `out/upvote_segments_<up_tag>.json` | role / ecosystem / ai_attitude / tech 分组投票率 + 原话 |
| `out/reactions_*.jsonl` | 每条原始反应（可审计、可续跑） |
| `out/*report*.md` | 本地生成的报告（`out/` 不入库） |

- **STOP%** = 信息流里会点开；**SCROLL%** = 划走；**UPVOTE%** = 读完会赞
- **SSR mean**：1–5，5 点锚点分布均值；**low%** = <2.5，**high%** = >3.5
- **upvotable%** = SSR≥3.5；**whoa%** = SSR≥4.0
- 示例公开结果（`posts/thread-power.json`，20000 人）：click STOP 61% / SSR 2.748；
  upvote 75% / SSR 2.912 / upvotable 29%

## 8. 仓库结构

```
scripts/            评分引擎与流程
  score_post.py             入口：一条命令跑完双维度 + 分组
  score_single_post.py      click 维度（分片 / 批量嵌入 / 缓存 / 重试）
  score_upvote.py           upvote 维度（同上）
  score_ai_flavor.py        AI 味门禁（AI 警察库，缺全量库时回退样例）
  pipeline_1000.py          load_library / call_chat（多模型池）/ stance / dotenv
  ssr.py                    SSR 引擎（锚点、余弦、pmf、EMBED_TIMEOUT）
  analyze_segments.py       分组人群画像
  status_check.py           进度查看
  test_ssr.py / smoke_e2e.py  自检
references/         方法论与配套池 + 内置样例库（persona-sample.json 200 人 /
                    persona-sample-ai-police.json 80 警察）
posts/              帖子输入（thread-power.json 样例、thread-power-c5.json 实战稿）
docs/               TECH-ROUTE.md（技术路线总览）、PERSONA-LIBRARY.md
.agents/skills/     技能（10 个，见下）
out/                评分产物（本地生成，已 gitignore；emb_* / reactions_* 勿删）
```

人才库生成与验收脚本（`rebuild_v3.py` / `gen_ai_police.py` / `acceptance_check.py` /
`cross_library_check.py`）在 `persona-library` 仓库。

## 9. 技能（`.agents/skills/`）

| 技能 | 用途 |
|---|---|
| `reddit-post-gen` | **写 Reddit 帖**：按「文案写作铁律」成稿，过 AI 警察门禁（加权 AI 占比 ≤25%） |
| `post-audit-personas` | **人才库注入审稿**：20000 人出三组人群、6000 警察出 AI 味判定与被点名的句子 |
| `post-score-pipeline` | **本流水线**：输入帖子 → 双维度评分 → 人群画像报告 |
| `persona-lib-gen` | 生成/重建/验收人才库（独立仓库） |
| `hot-trend-pipeline` | 热点 → 选题 → 成稿端到端 |
| `platform-trend-scan` | 平台热点采集 |
| `audience-persona-sim` | 合成受众画像 |
| `content-angle-rank` | 角度/选题排序 |
| `ssr-viral-score` | SSR 引力评分引擎 |
| `article-composer` | 按角度成稿 |

技能目录 `.agents/skills/` 是 Agent Skills 通用约定：DeepSeek Harness（同时扫描
`.dsh/skills` 与 `.agents/skills`）、Codex、Cursor、Gemini CLI 等都按 `skills/<name>/SKILL.md` 发现。

## 10. 排障（常见）

| 现象 | 原因 / 处理 |
|---|---|
| `empty content (finish_reason=length)` | `CHAT_MAX_TOKENS` 太小；改为 **2000**，重跑只补错误 |
| 一批 `HTTP 402 Payment Required` | 时段性/账户侧问题；先查余额 `GET /user/balance`，等恢复后重跑（错误会自动重试） |
| 429 | 自动指数退避重试；仍失败则降 `CHAT_WORKERS` |
| `Connection refused 11434` | `ollama serve` 未跑 |
| 找不到 `persona-library.json` | 没有全量库时脚本自动回退内置样例；要全量：克隆 `../persona-library` 并设 `PERSONA_DIR` |
| `git push` 连不上 GitHub | 网络/代理 |
| 结果里 `other` 不为 0 | 少数模型输出格式异常（如 `Actually STOP`）已被规范化；检查是否有效开头 |

## 11. 自检命令

```bash
python scripts/test_ssr.py     # 8 tests passed
python scripts/smoke_e2e.py    # SMOKE TEST PASSED
```

## 12. 致谢与第三方

- 方法论：Maier et al. 2025（arXiv:2510.08338）
- 官方 SSR 参考实现：https://github.com/pymc-labs/semantic-similarity-rating （Apache-2.0）；
  本仓库 `scripts/ssr.py` 按论文公开公式独立重实现，**未复制其代码**
- 人才库仓库：https://github.com/Atul-8/persona-library
- 合成人物库格式与验收器见 `.agents/skills/persona-lib-gen/`、`docs/PERSONA-LIBRARY.md`

## 13. 许可

本仓库自有代码与文档采用 **Apache License 2.0**（[LICENSE](LICENSE)、[NOTICE](NOTICE)）。

- 论文文本 `LLMs Reproduce … .md`：归原作者所有、遵循 arXiv 许可，不在本仓库 Apache-2.0 覆盖范围内；
- 官方 SSR 参考实现（Apache-2.0）：`scripts/ssr.py` 按论文公开公式独立重实现，**未复制其代码**；
- 人才库 [`persona-library`](https://github.com/Atul-8/persona-library)：同为 Apache-2.0；本仓库
  `references/persona-sample*.json` 为其中的抽样样例。

