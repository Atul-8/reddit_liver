# Persona Library — 筛选与使用指南

人才库：`references/persona-library.json`（**20000 人**：foreign 10000 + domestic 10000）。
按领域拆分：`references/personas/<domain>.json`（58 个文件 = 29 外国 + 29 国内）。

> 生成方式：**维度组合采样 + 生态约束 + 多套随机 bio 模板**（纯 Python，秒级，可复现）。
> bio 唯一率 100%，语义近重复 0，领域×平台不合理组合 0%，非受众泄漏 0。

## 维度（18 个 + bio/prompt_line）

| 维度 | 取值数 | 说明 |
| --- | --- | --- |
| region | 2 | foreign / domestic |
| domain | 58 | 29 外国 + 29 国内细分领域（嵌入式 14 子领域） |
| focus | 231 | 领域内具体关注点（RTOS→`scheduler internals`…） |
| **ecosystem** | **90** | **生态阵营**（esp32 / esp32c6 / esp32p4 / esp32s3 / stm32h7 / nrf53 / rp2350 / zynq / versal / ice40 / lorawan / matter / autosar / esphome / rtic / embassy / platformio …） |
| **channel_tier** | 3 | **频道层级**（hardcore 6960 / mixed 12646 / mass 394），来自 channel-atlas |
| platform | 74 | 由 ecosystem 决定，不是全局随机 |
| role | 22 | 12 外国 + 10 国内 |

> 另有三份由 `persona-buildout` 工作流产出的资产：`ecosystem-catalog.json`（45 个新生态）、
> `focus-atlas.json`（116 个话题的具体痛点/圈内问题/术语）、`channel-atlas.json`（41 个频道的发帖规矩与雷区）。
> 65% 的 bio 会注入一条**话题级具体痛点**（如「重连之后 QoS 1 的重复消息到了，指令处理把门开了两次」）。
| ai_attitude | 10 | 5 档 + 权重（务实 35% / 谨慎 25%…） |
| tech | 8 | 技术接受度 |
| personality | 10 | 大五人格 |
| culture | 18 | 14 国家 + 4 线级 |
| engagement | 9 | 围观 / 评论 / 转发 / 杠精 |
| education · tenure · spending · content_habit · hot_take | 12 · 6 · 6 · 6 · 18 | 教育、资历、消费力、内容习惯、暴论 |

## 最关键的一条：生态决定频道

**功能领域不决定社区归属，生态才决定。** 一个 STC8051 爱好者不会被放进 `r/esp32`，
一个 Xilinx 用户不会出现在 `r/RTLSDR`。实测纯度：

| 频道 | 成员数 | 生态构成 |
| --- | --- | --- |
| r/esp32 | 279 | esp32 121 / esp32p4 50 / esp32s3 37（全乐鑫阵营） |
| r/FPGA | 254 | xilinx 73 / versal 42 / ice40 32 |
| r/stm32 | 257 | stm32 170 / stm32g4 78 / stm32h7 9 |
| r/RTLSDR | — | rtlsdr / hackrf / betaflight |

stc8051 泄漏进 ESP 频道：**0**。

## 用 pipeline 精确筛人

```powershell
$env:USE_LIBRARY      = "1"
$env:TOPIC_REGIONS    = "foreign"
$env:TOPIC_ECOSYSTEMS = "esp32,esp8266"          # 只取 ESP 阵营（关键：防非受众污染）
$env:TOPIC_DOMAINS    = "embedded/wireless PHY,embedded/RTOS & scheduling"
$env:TOPIC_FOCUS      = "IQ capture|scheduler internals"   # 子话题，用 | 分隔
$env:TOPIC_PLATFORMS  = "r/esp32,r/arduino"
$env:NUM_PERSONAS     = "100"
```

## 示例配方

**评测 ESP32-C5 文章（只取真正的 ESP 受众）**
```
TOPIC_ECOSYSTEMS=esp32,esp8266
TOPIC_PLATFORMS=r/esp32,r/arduino,r/embedded
```

**评测 STM32 相关（避免混入 8051/ESP 用户）**
```
TOPIC_ECOSYSTEMS=stm32
```

**SDR/射频评测**
```
TOPIC_ECOSYSTEMS=rtlsdr,hackrf
TOPIC_DOMAINS=SDR/RF,embedded/wireless PHY
```

**国内嵌入式受众**
```
TOPIC_REGIONS=domestic
TOPIC_ECOSYSTEMS=esp32,stm32
TOPIC_PLATFORMS=知乎,B站,CSDN
```

**国内外对比**
```
TOPIC_REGIONS=foreign,domestic
TOPIC_ECOSYSTEMS=esp32
```

## 质量工具

| 工具 | 用途 |
| --- | --- |
| `python scripts/gen_persona_library.py 20000` | 重建库 |
| `python scripts/audit_personas.py` | 差异化审计（熵/骨架/语义去重/合理性/生态纯度） |
| `python scripts/check_persona_quality.py` | 快速体检（唯一率/长度/维度） |
| `python scripts/analyze_paired.py out/ssr_N.json` | 配对胜率分析（**必须用**，池化平均会骗人） |

## 复用规则
- 同一组 `TOPIC_*` + 同一 `NUM_PERSONAS` → 每次同一批人（seed=42），可做严格 A/B。
- 换一批人：改 `load_library(..., seed=...)`。
- 已知局限：最近邻语义相似度 0.80–0.83（同语言短文本底噪，无复制品）；bio 为模板生成而非 LLM 手写。