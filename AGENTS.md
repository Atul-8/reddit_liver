# AGENTS.md — reddit_liver 项目约定

> 给在这个仓库里工作的 AI agent（DSH / Codex / Cursor 等）看的项目级规则。
> 技能在 `.agents/skills/`（Agent Skills 通用目录，`skills/<name>/SKILL.md`）。
> 技术路线见 `docs/TECH-ROUTE.md`。

## 文案写作铁律（对外帖子 / README 宣传段）

1. **禁止 AI 味**：禁用句式——破折号金句（X — Y 作收尾）、重要性预告
   （The X part is Y / The actually useful part:）、等式金句（X = Y）、三连排比、
   here's what/why 开头、most X quietly Y、not X but Y 对仗、宣言式收尾。
   禁词：leverage / seamless / robust / unlock / journey / thrilled / game-changing / dive into。
2. **禁止啰嗦**：判据是删句测试（删掉任何一句会丢信息才留），不是硬字数；
   一个信息只说一次；规格用列表，叙述用段落，两者不混。
3. **禁止流水账**：开场即具体场景/冲突/悬念，不是「首先…然后…最后…」；
   每段都要有存在理由。
4. **标题和内容要有吸引力**：标题 ≤12 词、含具体名词或反差事实、无 AI 句式；
   正文吸引力来自只有建造者才知道的具体细节（踩坑、数字、器材），不是形容词。
5. **按项目本身功能发掘话题**：它是什么就说什么，不美化包装、不换名字伪装品类、
   不发明项目没有的卖点。
6. **不生成违规违法、违反社区规范的内容**；涉及安全测试工具时，授权测试声明与
   法律提示是必要组成部分。

生成后自检：读给「一个讨厌营销腔的工程师朋友」听，皱眉的句子重写。

**双语契约**：交稿必须成对给英文（发布用）+ 中文（语义对照，仅供讨论）；
改动按英文语义回填，每轮都给完整内容。详见 `.agents/skills/reddit-post-gen/SKILL.md`。

## 长任务执行纪律

**任何工作必须非阻塞式逐条留存本地缓存，禁止把中间结果只放在内存、子代理上下文或进程变量里。**

1. **逐条落盘**：批量任务每完成一条立即 append 到本地 JSONL（`out/*.jsonl`）。
2. **断点续跑**：启动时先读本地 JSONL，跳过已完成条目。
3. **出错不算完成**：error 条目续跑时视为未完成并自动重试；有效记录只认合法开头。
4. **非阻塞执行**：长任务放后台 job 跑；进度看 `scripts/status_check.py` 或 JSONL 行数。
5. **禁止依赖子代理保存状态**：子代理只做有界任务；跨步骤数据一律写本地文件。
6. **验证留存**：长任务启动后先确认 JSONL 行数在增长，再让它跑到结束。

## 评分汇报规范

**任何评分汇报必须包含三组人群画像，只报分数不算汇报。**

1. **点赞人群**：哪类人（role / ecosystem / tech 维度）赞得最多，中意什么具体点（原话引述）。
2. **不感兴趣人群**：哪类人不感兴趣（通常品类无关），原话理由是什么。
3. **差评人群**：哪类人明确不赞，理由归为哪几类，各占多少。
4. 用 `scripts/analyze_segments.py` 跑分组（需要 `PERSONA_DIR`），产出 segments JSON。
5. 汇报格式：先分数，再「谁赞 / 谁无感 / 谁差评」三小节，最后给可执行结论。

## 数据与凭据

- `.env` 只放本地、已被 `.gitignore` 忽略；绝不把 key / token / 服务器公网 IP 写进仓库。
- `out/` 是运行产物，不入库；`reactions_*.jsonl` / `emb_*.jsonl` 是断点续跑缓存，别删。
- 人才库在独立仓库 `../persona-library`（`PERSONA_DIR=../persona-library/references`）。
