# video-self-evolution

> 从 0 到 1 的短视频「生成 → 预测 → 改进」自进化系统：自研内核，不依赖现成 Agent 框架；用百万-agent 社会模拟 + 打赏经济做评估器，用 RSI（变异-选择-反思）持续改进内容。

本仓库当前包含：**架构方案 v0.1**、**W1–2 的数据契约 + 回测 harness**、**W3–4 的 Studio MVP**（brief → 3 条可看短片：脚本 / 分镜 / 关键帧 / 合成 / 封面 / QC）。

![architecture](docs/architecture.svg)

---

## 现在有什么

| 阶段 | 产物 | 位置 |
|---|---|---|
| 架构 | v0.1（611 行：五层架构 / 数据契约 / 预测瀑布 / 打赏模型 / RSI 回路 / 12 周路线图） | `docs/ARCHITECTURE_v0.1.md` |
| 架构 | 6 个视频 Agent 开源项目拆解（OpenDirector / ViMax / OpenFilm / Director / open-director / VideoAgent） | `docs/VIDEO_AGENT_REPO_NOTES.md` |
| W1–2 | 数据字典（`videos` 表：标识 / 内容特征 / 账号特征 / 24h-72h 标签 / 校验规则） | `docs/DATA_DICTIONARY.md` |
| W1–2 | 评测协议（time_holdout / unseen_creators 切分、指标、基线、通过线、泄漏清单） | `docs/EVAL_PROTOCOL.md` |
| W1–2 | 对象契约 JSON Schema ×5（ContentGenome / PredictionRun / FeedbackRecord / Persona / Experiment）+ 示例 | `schemas/` `examples/` |
| W1–2 | 回测 harness：B0 中位数、B1 ridge（log1p + 残差区间）、指标、报告 | `src/vse/{data,features,baselines,eval}` `scripts/` |
| **W3–4** | **Studio MVP**：brief → concepts → script → storyboard → assets（PIL 关键帧 / ASS 字幕 / numpy BGM）→ ffmpeg 合成 → 封面 → 11 项 QC | `src/vse/studio/` `docs/STUDIO_MVP.md` |
| W3–4 | 样本 brief + 样本报告（3 variants，全部 QC PASS） | `examples/briefs/` `reports/studio_sample/` |
| 测试 | 20 个测试（单元 + 回测 + Studio 端到端）+ GitHub Actions CI | `tests/` `.github/workflows/ci.yml` |

> ⚠️ `data/sample/videos_sample.csv` 是**合成数据**；Studio 默认 **mock providers**（PIL / numpy / ffmpeg，零外部 API、离线）。两者都只用于跑通管线与测试，不能当作真实世界效果。

## 快速开始

```bash
python -m pip install -e ".[dev]"        # Python 3.11+；Studio 另需 ffmpeg（含 libx264/aac/libass）
pytest -q                                # 20 passed
python scripts/validate_contracts.py     # schema / example 校验
python scripts/run_backtest.py --data data/sample/videos_sample.csv --out-dir reports/sample
python scripts/run_studio.py run --brief examples/briefs/ai_tools_001.json --out runs/sample
```

Studio 产物（`runs/sample/`，已 git-ignore，可随时重建）：

```
runs/sample/
  studio_report.md / .json      # 3 个 variant 的 QC 汇总
  project.json                  # 状态机历史（BRIEF→…→READY_FOR_PREDICTION）
  variants/g_01_pov/
    genome.json                 # ContentGenome（对齐 schemas/content_genome.schema.json）
    final.mp4  cover.png        # 20s / 720x1280 / h264+aac / 字幕烧录 / BGM
    qc.json  qc.md  assets/...
```

## 样本回测结果（合成数据，仅演示）

| split | model | Spearman(views) | logMAE(views) | Top10% hit | Top10% lift | P10–P90 coverage | Tips MAE | Spearman(tips) |
|---|---|---|---|---|---|---|---|---|
| time_holdout | B0_median | n/a | 0.861 | 0.091 | 0.941 | 0.831 | 3240.8 | n/a |
| time_holdout | B1_ridge | 0.814 | 0.554 | 0.318 | 2.568 | 0.756 | 3178.1 | 0.729 |
| unseen_creators | B0_median | n/a | 0.989 | 0.150 | 1.004 | 0.738 | 3567.9 | n/a |
| unseen_creators | B1_ridge | 0.719 | 0.762 | 0.400 | 2.345 | 0.621 | 5700.4 | 0.637 |

完整报告：`reports/sample/backtest_report.md` / `.json`；解读见 `docs/EVAL_PROTOCOL.md` §8。

## Studio MVP（W3–4）一页速览

- **一条 brief → 3 条候选**（hook 模式：pov / conflict / listicle），每条 20s、720×1280、24fps、h264+aac、烧录字幕、BGM（loudnorm ≈ -15 LUFS）。
- **状态机**：`CONCEPTS → SCRIPT → STORYBOARD → ASSETS → ASSEMBLY → PACKAGING → QC → READY_FOR_PREDICTION`；每步落盘 `project.json`。
- **像一段真正的片子**：6 个镜头（zoompan 推拉）、每镜 1 条字幕、封面含大字 + 标题 + CTA。
- **QC（11 gate 全 PASS）**：时长 ±800ms、分辨率 720×1280、h264、音频存在、响度 [-22,-11] dB、封面存在、字幕存在、hook ≤ 3s、镜头总时长 == 20s、结构完整。
- **成本**：mock providers = $0；单条本机渲染 ≈ 20s，≈ 1MB。
- **接真实模型**：`--llm http` + `VSE_LLM_BASE_URL` / `VSE_LLM_API_KEY` / `VSE_LLM_MODEL`；图像/视频/TTS/音乐 均留了 provider 插槽（见 `docs/STUDIO_MVP.md` §4）。

## 仓库结构

```
docs/                架构方案、架构图、数据字典、评测协议、视频 Agent 拆解、STUDIO_MVP
schemas/             5 个 JSON Schema（对象契约）
examples/            2 个对象示例 + briefs/ai_tools_001.json
src/vse/
  data/ features/ baselines/ eval/    W1-2：加载校验、切分、合成数据、特征、B0/B1、指标、回测、报告
  studio/                              W3-4：models / state / gateway / director / storyboard / assets / render / qc / pipeline / cli
scripts/             make_sample_data.py / run_backtest.py / validate_contracts.py / run_studio.py
data/sample/         合成样本 CSV
reports/sample/      backtest 样本报告（md + json）
reports/studio_sample/   Studio 样本报告 + QC（trivially re-generatable）
tests/               20 个测试
```

## 路线图

- [x] W1–2 数据与回测骨架
- [x] W3–4 Studio MVP：brief → 3–5 条 15–30s 视频（脚本/分镜/生成/合成/封面）+ QC
- [ ] W5–6 预测 v0：Surrogate + Persona v1 + 1k agent 模拟 + 打赏 v1
- [ ] W7–8 校准 + 10k/100k 混合
- [ ] W9–10 RSI v0（shadow）：变异 → 评估 → 选择 → 归档
- [ ] W11–12 真实 A/B + 24h/72h 回流再校准

## 核心文档

- [架构方案 v0.1](docs/ARCHITECTURE_v0.1.md)
- [Studio MVP（W3–4）](docs/STUDIO_MVP.md)
- [数据字典](docs/DATA_DICTIONARY.md)
- [评测协议](docs/EVAL_PROTOCOL.md)
- [视频 Agent 开源拆解](docs/VIDEO_AGENT_REPO_NOTES.md)

## License

MIT © 2026 scalingx666-ai
