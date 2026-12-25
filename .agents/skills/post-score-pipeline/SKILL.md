---
name: post-score-pipeline
description: 用 20,000 人合成受众库对一篇帖子/内容做受众评分时使用——双维度（click: STOP/SCROLL；upvote: UPVOTE/NOVOTE）+ SSR 5 点引力分布 + 分组人群画像。适用「这篇帖子/内容会不会被点开、会不会被赞、谁赞谁踩」。要求：POST_FILE 输入、PERSONA_DIR 指向独立人才库仓库、JSONL 断点续跑、空 content 抛错不兜底、CHAT_MAX_TOKENS>=2000、汇报必须含赞/无感/差评三组人群画像。
---

# post-score-pipeline — 帖子双维度受众评分

## 何时使用

用户给出一篇帖子（title/body），要「跑一下看看」「评分」「看谁会赞/谁会踩」，
或要对比改稿前后的受众反应时。

## 前置检查（先做，缺一停）

1. **人才库**：`$env:PERSONA_DIR` 指向独立人才库仓库的 `references/`
   （github.com/Atul-8/persona-library，Gitee 镜像 waterguy/persona-library）。
   默认库 `persona-library.json`（20000 = foreign 10000 + domestic 10000）。
   看不见文件 → 先 clone，别猜路径。
2. **嵌入**：`EMBED_BASE` 默认 `http://127.0.0.1:11434/v1`，模型 `bge-m3`；Ollama 必须已启动。
3. **Chat LLM**：`CHAT_BASE` / `CHAT_KEY` / `CHAT_MODEL`；reasoning 模型必须
   `CHAT_MAX_TOKENS >= 2000`。key 只放 `.env` 或环境变量，禁止写进脚本/文档/提交。
4. **全量口径**：`NUM_PERSONAS=20000` + `REGIONS=foreign,domestic`；
   小范围先验可用 `NUM_PERSONAS=5000`（只 foreign），但汇报要注明样本。

## 流程

1. 写 `posts/<name>.json`：`{title, opening, body, gif?}`（opening 用于 click，body 用于 upvote）。
2. 跑入口（一条命令双维度 + 分组）：
   ```powershell
   python scripts/score_post.py --post posts/<name>.json
   ```
   或分步：
   ```powershell
   python scripts/score_single_post.py   # click
   python scripts/score_upvote.py        # upvote
   python scripts/analyze_segments.py out/reactions_upvote_<tag>.jsonl out/upvote_segments_<tag>.json
   ```
   长任务用后台 job，别前台阻塞。
3. **确认完整性**：`errors` 必须为 0、`other` 为 0；不为 0 就再跑一次（只补错误）。
   进度看 `python scripts/status_check.py` 或直接数 JSONL 行数。
4. **出报告**（必须三组人群画像，见 AGENTS.md「评分汇报规范」）：
   - 先分数（stop/scroll、upvote/novote、SSR mean、low%/high%、upvotable%/whoa%）
   - 谁赞（role/ecosystem 最高的一组 + 中意什么，原话引述）
   - 谁不感兴趣（通常品类无关，原话理由）
   - 谁差评（理由分类 + 各类占比 + 原话）
   - 最后可执行结论（改什么能拉动哪组人）

## 硬规则 / 坑（踩过）

- **空 content 不是反应**：`finish_reason=length` 时 `call_chat` 抛错；绝不允许兜底成
  「I would probably scroll past this one.」这类假文本（`ERR-002`）。
- **续跑只认合法开头**：click 只认 `STOP`/`SCROLL`，upvote 只认 `UPVOTE`/`NOVOTE`；
  `Actually STOP`、零宽字符 `NOVOTE` 需先规范化。
- **缓存按内容 hash 隔离**：`post_score_<tag>` / `reactions_*_<tag>.jsonl` 的 tag 由
  title+opening（click）与 title+gif+body（upvote）算出；改稿自动换缓存，不串味。
  `zh`/`image` 键不影响 tag。
- **算术/事实问题**：LLM 受众会自己验算。若多人指出算术矛盾，先核对数字，别急着改措辞。
- **不换模型/供应商**：模型由用户当次指定；用户当次明确授权的**多模型池**（如全量
  跑分要求网关均衡）除外，但池子成员要先实测延迟与合规率。

## 全量 20000 人跑法（2026-12-23 实战沉淀，单进程 20 并发 ≈ 3h，下面 ≈ 1h）

### 1. 分片并行生成（`SHARD_IDX`/`SHARD_COUNT`）

- 启动 N 个进程，各自 `SHARD_IDX=i`、`SHARD_COUNT=N`：只做 `todos[i::N]`，
  写独立分片文件 `out/reactions_<dim>_<tag>__s{i}.jsonl`。
- **分片只生成，不嵌入不评分**：生成完立即退出。嵌入与统计只由
  **汇总进程（不带 SHARD env）**做——否则 N 个分片各嵌一遍全量会把远端节点打死。
- 汇总进程 glob 读回全部分片（按 pid 去重、error 视为未完成），todo=0 直接出分。

### 2. 多模型池（网关侧负载均衡）

- `CHAT_MODEL` 支持逗号分隔多模型，`call_chat` 每次调用随机挑一个。
- **先实测再入池**（1 条真实 prompt × 6 并发，看延迟与 `STOP/SCROLL` 合规率）。
  2026-12-23 实测：`deepseek-v4-flash-0731` 2.5s、`deepseek-v4.1-flash-1214` 2.5s、
  `deepseek-v4.1-flash-1017` 2.9s、`MiniMax-M2.5` 4.0s、`qwen3.8-flash` 4.7s 合规 6/6；
  glm-5.2/5.3（9-13s）与 ZHIPU GLM-5.3-Flash（429 频发）不入池。
- 聚合吞吐实测 ~17 条/秒（4 分片 × 24 workers × 5 模型）。

### 3. 远端批量嵌入（GPU 节点经中转）

| 参数 | 值 | 原因 |
|---|---|---|
| `EMBED_BATCH` | **256** | 2000×4 并发会把节点 llama runner 打死（400 tokenize refused）；256×2 实测稳定 |
| `EMBED_CONCURRENCY` | **2** | 同上 |
| `EMBED_TIMEOUT` | **600** | `ssr.py` 默认 120s，大批量会超 |
| `EMBED_KEY` | 中转 key | `ssr.py` 兜底读此 env，否则发 `Bearer ollama` |
| `EMBED_CACHE_FILE` | `out/emb_<tag>.jsonl` | **向量落盘缓存**：崩溃重跑不重付 20000 条嵌入账 |

- 单条一请求在公网中转上被 ~200ms RTT 吃死（267ms/条）；批量 64 实测 18ms/条。
- 网关/隧道会偶发 502（frpc 闪断）：`run_chunk` 内置 6 次重试、8s×attempt 退避。

### 4. 编排器写法（血泪，逐条都是真实事故）

- **必须用显式 env dict 的编排脚本**（`subprocess.run` + `env=`），不要用 pwsh
  逐条 `$env:` 再 Start-Process——漏传 `POST_FILE` 会让脚本回退到内置示例帖，
  **静默跑错对象并覆盖仓库产物**；漏传 `SHARD_IDX` 则不分片。
- **不要用 import 方式"测一下"编排脚本**：模块级代码会直接执行整个流水线。
- **杀 pwsh 后台任务不杀 python 子进程**：孤儿继续跑、抢网关、写文件。切换前
  `Get-CimInstance Win32_Process` 清场。
- **函数内 `import random` + 函数外使用** = `UnboundLocalError` 全军覆没
  （`call_chat` 429 分支踩过，已修：import 提升到模块级）。
- 分片文件行数不均是正常的（切片基于"当前剩余"，先跑的片占便宜）。

## 落地产物

| 文件 | 内容 |
|---|---|
| `out/post_score_<tag>.json` | click 统计 |
| `out/post_upvote_<tag>_text.json` | upvote 统计 + top reasons |
| `out/upvote_segments_<tag>.json` | 分组投票率 + 原话 |
| `out/reactions_<dim>_<tag>.jsonl` 与 `__s{i}.jsonl` | 每条原始反应（分片可续跑） |
| `out/emb_<tag>.jsonl` | 嵌入向量缓存（崩溃恢复） |
| `out/*report*.md` | 报告 |
