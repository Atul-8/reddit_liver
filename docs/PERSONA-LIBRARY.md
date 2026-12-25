# 人才库（独立仓库）

本仓库**不存**人才库本体。人才库在双平台独立仓库：

| 平台 | 地址 |
|---|---|
| GitHub | https://github.com/Atul-8/persona-library （私有） |
| Gitee | https://gitee.com/waterguy/persona-library （私有） |

## 内容

| 文件 | 人数 | 说明 |
|---|---|---|
| `references/persona-library.json` | 20,000 | 主库：foreign 10,000 + domestic 10,000 |
| `references/persona-library-iot.json` | 6,000 | Zigbee / ESPHome / 传感器 / 智能家居 / Thread / 低功耗 |
| `references/persona-library-ai-police.json` | 6,000 | AI 警察（咬文嚼字检测） |

附带：差异化池、焦点/频道/生态图谱、生成器（`rebuild_v3.py` / `gen_ai_police.py`）、
硬验收器（`acceptance_check.py` 13 项 + `cross_library_check.py`）。

## 本仓库怎么关联

```powershell
# 1. 克隆到同级目录（名字保持 persona-library）
git clone https://github.com/Atul-8/persona-library.git ..\persona-library

# 2. 指向它
$env:PERSONA_DIR = "..\persona-library\references"
$env:PERSONA_LIB  = "persona-library.json"     # 可换 -iot / -ai-police
```

或用 `.env`：

```
PERSONA_DIR=../persona-library/references
PERSONA_LIB=persona-library.json
```

评分脚本通过 `PERSONA_DIR` 读取库；不设置时回退到本仓库 `references/`
（本仓库的 `references/persona-library*.json` 已 gitignore，不会提交）。

## 人才库从哪里来 / 怎么验收

- 生成：`scripts/rebuild_v3.py`（保留 domain/ecosystem 分布，替换人味维度）、
  `scripts/gen_ai_police.py`（AI 警察库）。
- 每个库生成后必须跑：
  - `python scripts/acceptance_check.py` → **ALL PASS（13 项）**
  - `python scripts/cross_library_check.py` → **TOTAL twins: 0**
- 细则见 `.agents/skills/persona-lib-gen/SKILL.md`。
