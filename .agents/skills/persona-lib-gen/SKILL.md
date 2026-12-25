---
name: persona-lib-gen
description: 当用户要「生成/重建某个小领域的人才库」时使用——NAS 玩家、蓝牙耳机发烧友、复古游戏机收藏者、机械键盘玩家、太阳能 DIY 爱好者、无人机竞速选手、AI 警察等任意细分人群，几百到几万人。产出的每个 persona 必须有独立且具体的性格、爱好、品味、语言风格、价值观、生活状态、名字、年龄，bio 结构与文本都不许模板化。生成后必须跑 `scripts/acceptance_check.py`，**ALL PASS 才算完成**。也支持升级已有库（保留领域分布，替换同质化维度）。
---

# persona-lib-gen：小领域人才库生成 + 硬验收

> 本技能操作的是**独立的人才库仓库** `persona-library`（与本仓库并排放在 `../persona-library`）。
> 下面出现的 `scripts/...`、`references/...` 都是**那个人才库仓库里**的路径；
> 本仓库只保留技能说明，不再带生成器与验收脚本。

## 硬门禁（跑不过不许交付）

```powershell
python scripts/acceptance_check.py     # 单库 13 项，必须 ALL PASS
python scripts/cross_library_check.py  # 跨库孪生，必须 TOTAL twins: 0
```

12 项检查（阈值写死在验收器里，改阈值等于改标准，需说明理由）：

| # | 检查项 | 阈值 | 为什么 |
|---|---|---|---|
| 1 | bio 唯一率 | **100%** | 重复 bio = 模板化 |
| 2 | name 池 | ≥ max(300, n×0.1) | 名字池小会大面积同名 |
| 3 | taste 是 dict | 100% | 只存类别名 → 组合数崩塌 |
| 4 | taste 组合 | ≥ n×0.5 | 品味必须具体到条目 |
| 5 | voice 池 | ≥ 40 | 说话方式不能只有 10 种 |
| 6 | values 池 | ≥ 40 | |
| 7 | life 池 | ≥ 40 | |
| 8 | bio 结构指纹 top | ≤ n/100 | 同一开头句式占比上限 |
| 9 | bio 3-gram 相似度中位数 | ≤ 0.05 | 文本不能互相重叠 |
| 10 | 字段完整性 | name/age/hobbies/taste/voice/values/life 全有 | |
| 11 | 域名-爱好匹配 | 技术领域不得出现文物/戏曲类爱好 | 语境错配 |
| 12 | name 异常 | 无「常说/是/，」等提取残留 | 正则 bug |

## 常见失败模式（历史踩坑，必须预检）

1. **taste 只存类别名**（`["music","film"]`）→ 组合只剩 C(5,2)+C(5,3)=20 种。必须存 `{"music": "lo-fi and breakcore", ...}`。
2. **名字池只有几十个**→ 20000 人里 256 人同名。用「姓×名」组合，中文 66×70 ≈ 4600，英文 90×90。
3. **中文名字提取正则松**→ 生成「小何常说」「阿超常说」。模式必须是 `这是(X)常说的话` / `X，NN岁` / `X（NN岁` / `认识一下(X)——`。
4. **爱好池不分领域**→ 嵌入式受众抽到「玩青花/玩当票/看昆曲」。池必须分 `tech / life / culture` 三组，按 domain 选。
5. **bio 用固定模板**→ 8 种模板各 2500 人共享开头。必须**组件拼接**：opener × mid × tail（10×5×5=250 结构）。
6. **关键词过滤太粗**→「锦」命中「锦鲤」，「印」命中「3D 打印」，「戏」命中「游戏」。文化词必须用词组（「印章」「昆曲」「青花」），不用单字。
7. **池子内有重复条目**→ 写池时自动去重。
8. **中英 vcap 大小写**→ 英文句首必须大写；中文不处理。
9. **多库共用固定随机种子**→ 两个库前 N 人抽到完全相同的 hobbies+taste（实测 891 对孪生，占 IoT 14.85%）。每库必须不同 `--seed`，且生成后跑 `cross_library_check.py`。
10. **相信「0 对 ≥0.9」就放心**→ 指标可能结构性封顶（bio 3-gram 上限 ~0.38），必须同时看跨库孪生与分项上限。

## 两种用法

### A. 生成新领域

1. 准备骨架：任意已有库（保留其 domain/ecosystem/platform 分布），或手写 10 条种子。
2. 跑重建器：
```powershell
python scripts/rebuild_v3.py <骨架.json> --out references/persona-library-<领域id>.json
```
3. 验收：`python scripts/acceptance_check.py references/persona-library-<领域id>.json`
4. 不 PASS → 按「常见失败模式」逐项修池子或生成器，再跑。

### B. 升级已有库

```powershell
Copy-Item references/persona-library.json references/persona-library.v1.json
python scripts/rebuild_v3.py references/persona-library.v1.json --out references/persona-library.json
python scripts/acceptance_check.py
```

## 差异化池

- 英文：`references/diversity-pools.json` — personality 61 / hobbies 1776 / taste 5 类（music 83, film 202, books 1188, design 819, food 406）/ voice 60 / values 40 / life 50
- 中文：`references/diversity-pools-cn.json` — personality 40 / hobbies 1363（分 tech 413 / life 444 / culture 499）/ taste 5 类 / voice 60 / values 53 / life 44

扩充规则：只增不改；每条必须具体（「rebuilding a 1980s oscilloscope」可以，「likes tech」不行）；加完跑 `python scripts/validate_pools.py` 验证 JSON。

## 接入评分

```powershell
$env:PERSONA_LIB = "persona-library-<id>.json"
python scripts/score_single_post.py   # 点击维度
python scripts/score_upvote.py        # 点赞维度
python scripts/analyze_segments.py    # 按 role/ecosystem 分组看谁赞谁踩
```

## 注意

- 主库升级会改变 id 内容：历史 `out/reactions_*.jsonl` 基于 v1，保留 `persona-library.v1.json` 备查。
- 中文库必须用中文池，否则 bio 中英混杂。
- 生成后用 `scripts/inventory_libraries.py` 输出全库对照表。
