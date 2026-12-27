# Studio MVP（W3–4）— brief → 3–5 条可看短片

**目标（来自 ARCHITECTURE v0.1 §10）**：一条 brief → 3–5 条 15–30s 视频（脚本 / 分镜 / 生成 / 合成 / 封面），可人工看懂，时长 / 字幕 / 响度达标，单条成本可接受。

**定位**：这是「生成层（L1）」的第一个可运行版本。**评估器（L2）还没接**——W5–6 再把 Predictor 接上来；所以这里先做"能被看懂、能被检查、能被变异"的影片，而不是先追求爆款。

---

## 1. 怎么跑

```bash
# 生成 3 条候选（默认 variant 数取 brief.variants）
python scripts/run_studio.py run \
  --brief examples/briefs/ai_tools_001.json \
  --out runs/sample

# 或
python -m vse.studio.cli run --brief examples/briefs/ai_tools_001.json --out runs/sample --variants 3
```

**依赖**：Python 3.11+、Pillow、NumPy、ffmpeg（需带 libx264 / aac / libass 的 `subtitles` / `zoompan` / `loudnorm`）。无任何 Agent 框架、无外部 API 即可运行（默认 mock providers，离线）。

---

## 2. 流水线（每 variant 一条状态机轨迹）

```
BRIEF → CONCEPTS → SCRIPT → STORYBOARD → ASSETS → ASSEMBLY → PACKAGING → QC → READY_FOR_PREDICTION
```

| 阶段 | 代码 | 做了什么 | 产物 |
|---|---|---|---|
| CONCEPTS | `director.generate_concepts` | 用 4 个 hook 模板生成 N 个 concept（curiosity / conflict / pov / listicle） | concept 列表 |
| SCRIPT | `director.build_script` | hook（≤3s）→ context → payoff（按 key_points 切分）→ CTA；严格对齐 `brief.duration_ms` | beats |
| STORYBOARD | `storyboard.build_storyboard` | beat → scene → shot；每 beat 1–3 个 shot（约 2.6s/shot）；shot 带 `shot_id` / 时长 / 景别 / 运镜 / 画面 / 台词 / 屏显字 | `storyboard` |
| ASSETS | `assets.*` | PIL 生成关键帧与封面；numpy 合成 BGM 床；写 ASS 字幕 | PNG / WAV / ASS |
| ASSEMBLY | `render.*` | 每个 shot：zoompan（Ken Burns）→ h264；concat → 烧字幕 + loudnorm 混音 → MP4 | `final.mp4` |
| PACKAGING | `pipeline.compose_genome` | 组装 `ContentGenome`（对齐 `schemas/content_genome.schema.json`）+ 封面 + 标题 | `genome.json` / `cover.png` |
| QC | `qc.run_qc` | 11 个 gate（见 §5） | `qc.json` / `qc.md` |
| 状态落盘 | `state.PipelineState` | 每步写 `project.json`（历史 + 每 variant 当前 stage） | `project.json` |

```
brief.json
  ├─ g_01_pov/       genome.json  cover.png  final.mp4  qc.json  assets/{shot_*.png,music.wav,subs.ass}
  ├─ g_02_conflict/  ...
  └─ g_03_listicle/  ...
studio_report.md/json  cost_report.json  project.json
```

---

## 3. 从视频 Agent 开源项目借了什么（不依赖其代码）

| 借的点 | 来源 | 在本仓库的落点 |
|---|---|---|
| 唯一状态源 + 状态机 + 步骤留痕 | OpenDirector 的 Project Host / receipts | `project.json`、`PipelineState`、每阶段 event |
| Story → Scene → Shot 结构化 + 镜头级 ID | ViMax | `storyboard.scenes[].shots[]`、`shot_id`、`genome.storyboard` |
| 人机共编同一份 film state（后续接） | OpenFilm | 现在所有状态都在 `genome.json` / `storyboard`，后续 UI 可直接改后 re-render |
| 小工具 + 能力注册表 | video-db/Director | `gateway.py` 的 provider 接口 + `CostLedger` |
| 阶段化 recipe prompt | open-director | 每个 stage 一个独立模块 / 函数，可单独替换 |

**镜头级可组合**：每个 shot 有 `shot_id` + `content_hash` 语义（MVP 里用文件 + prompt 记录），后续 RSI 变异可以只重生成某个 shot（例如只换 hook 的 shot_01/02）。

---

## 4. Mock providers 与真实模型的插槽

默认全部 **mock**（零边际成本、离线、可复现）：

| 能力 | 当前实现 | 接真实模型的方式 |
|---|---|---|
| LLM（概念/标题/hook） | `director` 模板（4 种 pattern） | `--llm http` + 环境变量 `VSE_LLM_BASE_URL` / `VSE_LLM_API_KEY` / `VSE_LLM_MODEL`（OpenAI-compatible `/chat/completions`）；失败自动回退模板 |
| 图像（关键帧/封面） | `assets.render_keyframe` / `render_cover`（PIL 渐变 + 大字） | 在 `assets` 里加 RealImageProvider.generate(prompt,...)→png，用同签名替换渲染调用 |
| 视频（镜头） | ffmpeg zoompan（静态图 + 推拉） | 换 `render.make_shot_clip` 为 T2V/I2V 调用（返回 clip mp4，保持同参数） |
| 配音 TTS | 无（用字幕承载台词） | 加 `voice.py` 产出 `voice.wav`，在 `mux_final` 里混入人声轨 |
| 音乐 | `assets.synth_music`（numpy 和弦 + kick + hat） | 换 MusicProvider（Suno / 本地模型）产出 wav |
| 成本 | `CostLedger` 全部 0.0 USD（mock） | 每个 provider 调用时 `ledger.add(..., usd=...)` |

> 设计原则：**确定性内核 + LLM 边缘**；所有 provider 的产物都落成文件 + 哈希，方便缓存/重放（W9–10 RSI 需要）。

---

## 5. QC gates（`src/vse/studio/qc.py`）

| gate | 规则 |
|---|---|
| `file_exists` | mp4 存在且 > 10KB |
| `duration_ok` | 与 `brief.duration_ms` 误差 ≤ 800ms |
| `resolution_720x1280` | 9:16 竖屏 |
| `video_h264` / `audio_present` | h264 + aac |
| `loudness_ok` | mean ∈ [-22, -11] dB，max ≤ -0.3 dB（loudnorm I=-15） |
| `cover_exists` | 封面 PNG > 5KB |
| `subtitles_present` | ASS 台词行数 > 0 |
| `hook_present` | 首 beat ≤ 3s 且有台词 |
| `shots_sum_to_target` | shot 时长之和 == brief.duration_ms（逐毫秒） |
| `structure_ok` | ≥3 shots、≥3 beats |

样本跑（`examples/briefs/ai_tools_001.json`，20s，3 variants）全部 PASS，典型事实：

| 指标 | 值 |
|---|---|
| duration | 20.000 s（720×1280，24fps，h264+aac） |
| shots / subtitle lines | 6 / 6 |
| loudness | mean −16.2 dB · max −1.0 dB |
| 文件大小 | ≈0.98 MB / 条 |
| 单条耗时 | ≈20 s（本机 CPU，容器内） |
| 成本 | $0（mock providers） |

样本报告在 `reports/studio_sample/`（文本）；MP4/PNG 不入库（`runs/` 已 git-ignore），跑一次 CLI 即可复现。

---

## 6. 已知限制 / 明确的 TODO

1. **没有真实模型调用**：默认 mock；`--llm http` 只接 LLM，不接图像/视频/TTS（这些接进来是 W3–4 之后的增量）。
2. **没有配音**：只有 BGM + 字幕；后续加 TTS 并把人声设为 -16 LUFS 主轨。
3. **模板脚本**：4 个 hook 模板 + 固定 beat 结构；真正多样化的文案要等 LLM provider 或 W5–6 的 concept 搜索。
4. **封面/关键帧是图形化卡片**：不是生成式画面；视觉质量受限于 PIL 排版。
5. **无 human-in-the-loop UI**：改产物 = 改 json / 参数重新跑；审核页留到后面。
6. **QC 的 loudness 门限较松**（短片段单遍 loudnorm 会有偏差）；W7–8 再做精确响度/R128 校验。
7. **未接 Predictor**：QC 通过 ≠ 会爆；下一步 W5–6 把 Surrogate / 模拟器接在 `READY_FOR_PREDICTION` 之后。

---

## 7. 下一步（W5–6 预告）

- `predict` 子命令：读 `genome.json` + 关键帧/封面 → 视觉/文本特征（embedding）→ Surrogate 输出 `views_72h` 分位数 + `tips_gross_72h` 点预测
- Persona 先验 + 1k–10k agent 模拟（先离线）
- RSI 变异：只改 `hook`/`title`/`cover` 等字段 → 只重渲染受影响的 shot
