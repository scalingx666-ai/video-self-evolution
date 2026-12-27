# video-self-evolution

> 从 0 到 1 的短视频「生成 → 预测 → 改进」自进化系统：自研内核，不依赖现成 Agent 框架；用百万-agent 社会模拟 + 打赏经济做评估器，用 RSI（变异-选择-反思）持续改进内容。

本仓库当前包含：**完整架构方案 v0.1**（docs/）+ **W1–2 的数据契约与回测 harness**（可运行、带测试）。

![architecture](docs/architecture.svg)

---

## 现在有什么（W1–2 已完成）

| 产物 | 位置 |
|---|---|
| 架构方案 v0.1（611 行：五层架构 / 数据契约 / 预测瀑布 / 打赏模型 / RSI 回路 / 12 周路线图） | `docs/ARCHITECTURE_v0.1.md` |
| 6 个视频 Agent 开源项目拆解（OpenDirector / ViMax / OpenFilm / Director / open-director / VideoAgent） | `docs/VIDEO_AGENT_REPO_NOTES.md` |
| 数据字典（`videos` 表：标识 / 内容特征 / 账号特征 / 24h-72h 标签 / 校验规则） | `docs/DATA_DICTIONARY.md` |
| 评测协议（time_holdout / unseen_creators 切分、指标、基线、通过线、泄漏清单） | `docs/EVAL_PROTOCOL.md` |
| 对象契约 JSON Schema ×5（ContentGenome / PredictionRun / FeedbackRecord / Persona / Experiment）+ 示例 | `schemas/` `examples/` |
| 回测 harness：B0 中位数、B1 ridge（log1p + 残差区间）、指标、报告 | `src/vse/` `scripts/` |
| 合成样本（900 行，可复现）+ 样本报告 | `data/sample/` `reports/sample/` |
| 13 个测试 + GitHub Actions CI | `tests/` `.github/workflows/ci.yml` |

> ⚠️ `data/sample/videos_sample.csv` 是**合成数据**（seed=20261227），仅用于跑通 harness 与测试；不能当作真实世界效应。

## 快速开始

```bash
python -m pip install -e ".[dev]"        # 需要 Python 3.11+
pytest -q                                # 13 passed
python scripts/validate_contracts.py     # schema / example 校验
python scripts/run_backtest.py --data data/sample/videos_sample.csv --out-dir reports/sample
```

重新生成合成样本（确定性）：

```bash
python scripts/make_sample_data.py --n 900 --seed 20261227
```

接入真实数据：把同结构 CSV 放到 `data/private/videos.csv`（已 git-ignore），再跑：

```bash
python scripts/run_backtest.py --data data/private/videos.csv --out-dir reports/private
```

## 样本回测结果（合成数据，仅演示）

| split | model | Spearman(views) | logMAE(views) | Top10% hit | Top10% lift | P10–P90 coverage | Tips MAE | Spearman(tips) |
|---|---|---|---|---|---|---|---|---|
| time_holdout | B0_median | n/a | 0.861 | 0.091 | 0.941 | 0.831 | 3240.8 | n/a |
| time_holdout | B1_ridge | 0.814 | 0.554 | 0.318 | 2.568 | 0.756 | 3178.1 | 0.729 |
| unseen_creators | B0_median | n/a | 0.989 | 0.150 | 1.004 | 0.738 | 3567.9 | n/a |
| unseen_creators | B1_ridge | 0.719 | 0.762 | 0.400 | 2.345 | 0.621 | 5700.4 | 0.637 |

完整报告：`reports/sample/backtest_report.md` / `.json`；解读见 `docs/EVAL_PROTOCOL.md` §8。

## 仓库结构

```
docs/                架构方案、架构图、数据字典、评测协议、视频 Agent 拆解
schemas/             5 个 JSON Schema（对象契约）
examples/            2 个示例（ContentGenome / PredictionRun）
src/vse/
  data/              加载与校验（io.py）、切分（split.py）、合成数据（synthetic.py）
  features/          DesignBuilder：列对齐的 one-hot 设计矩阵
  baselines/         B0 MedianModel、B1 RidgeModel
  eval/              指标（metrics.py）、回测（backtest.py）、报告（report.py）
scripts/             make_sample_data.py / run_backtest.py / validate_contracts.py
data/sample/         合成样本 CSV
reports/sample/      sample 回测报告（md + json）
tests/               13 个测试
```

## 路线图

- [x] W1–2 数据与回测骨架（本仓库）
- [ ] W3–4 Studio MVP：brief → 3–5 条 15–30s 视频（脚本/分镜/生成/合成/封面）
- [ ] W5–6 预测 v0：Surrogate + Persona v1 + 1k agent 模拟 + 打赏 v1
- [ ] W7–8 校准 + 10k/100k 混合
- [ ] W9–10 RSI v0（shadow）：变异 → 评估 → 选择 → 归档
- [ ] W11–12 真实 A/B + 24h/72h 回流再校准

## 核心文档

- [架构方案 v0.1](docs/ARCHITECTURE_v0.1.md)
- [数据字典](docs/DATA_DICTIONARY.md)
- [评测协议](docs/EVAL_PROTOCOL.md)
- [视频 Agent 开源拆解](docs/VIDEO_AGENT_REPO_NOTES.md)

## License

MIT © 2026 scalingx666-ai
