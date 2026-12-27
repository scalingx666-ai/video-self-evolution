# Evaluation Protocol — W1–2 回测协议 v1

目标：在**不泄漏未来信息**的前提下，定义可复现的切分、指标、基线与通过线，为 W5–6 的 Surrogate / 模拟器提供统一裁判。

代码：`src/vse/eval/metrics.py`、`src/vse/eval/backtest.py`；命令行：`scripts/run_backtest.py`。

---

## 1. 任务定义

- **输入**：视频发布时已知的特征（`docs/DATA_DICTIONARY.md` §2–§3）
- **主目标**：预测 `views_72h`（排序 + 误差 + 区间）
- **次目标**：预测 `tips_gross_72h`（金额误差 + 排序）
- **不预测**：单用户级结果；以聚合结果为准（隐私与稳定性）

## 2. 切分（两种，必须都报告）

| 名称 | 规则 | 回答的问题 |
|---|---|---|
| `time_holdout` | 按 `published_at` 排序，后 25% 作测试（默认 cutoff = 第 75 百分位） | 对**未来**视频的预测（同批创作者） |
| `unseen_creators` | 随机 25% 创作者整体留出（seed=42） | 对**新创作者**的泛化 |

- 切分只基于 `published_at` / `creator_id`；禁止用标签参与任何切分。
- 同一创作者不会同时出现在 `unseen_creators` 的 train 与 test。
- 默认 cutoff 由数据决定（`make_splits`），报告里写入 ISO 时间戳，保证可复现。

## 3. 泄漏检查清单

- [ ] 特征只用 t0 已知信息（不得含 24h/72h 结果、派生比率）
- [ ] 类别 one-hot 的列在 train 上拟合后对 test 做 reindex（`DesignBuilder`）
- [ ] 标准化/中位数填充只用 train 统计
- [ ] 不做跨切分的时间序列填充或滑窗
- [ ] 随机种子固定（`--seed 42`）

## 4. 指标定义

| 指标 | 定义 | 方向 | 说明 |
|---|---|---|---|
| `spearman_views` | Spearman(预测, 实际 `views_72h`) | ↑ | 排序能力；对单调变换不敏感（与分析目标一致） |
| `log_mae_views` | mean(\|log1p(ŷ) − log1p(y)\|) | ↓ | 跨量级误差；避免大号主导 |
| `top10_hit` | 预测 Top-10% 与真实 Top-10% 的交集 / k | ↑ | 爆款识别 Precision@K |
| `top10_lift` | 预测 Top-10% 的真实均值 / 全体均值 | ↑ | 选品决策价值（>1 才有意义） |
| `coverage_p10_p90` | 真实值落在预测 [p10, p90] 的比例 | ≈0.80 | 区间校准（名义 80%） |
| `median_interval_width_log` | 区间宽度（log 尺度）中位数 | — | 区间是否过宽（作弊式全宽） |
| `tips_revenue_mae` | mean(\|预测 − 实际`tips_gross_72h`\|) | ↓ | 打赏金额error（元） |
| `tips_spearman` | Spearman(预测, 实际打赏) | ↑ | 打赏排序 |

常量预测（B0）的 Spearman 为 `n/a`（分母方差为 0），属预期。

## 5. 基线

| 编号 | 模型 | 说明 |
|---|---|---|
| **B0** | `MedianModel` | 全局分位数常数：views 取训练集 p10/p50/p90，tips 取中位数 |
| **B1** | `RidgeModel` | `log1p` 目标 + 标准化 + ridge（λ=3，无调参）；区间 = 预测 + 训练残差 p10/p90；tips 同法（`expm1` 截断 ≥ 0） |

B1 的区间是 **split-conformal 风格**（残差在训练集上取分位数），不是严格有限样本保证；后续在 W7–8 换成分层校准/加权 conformal。

## 6. 通过线（Draft，按真实数据再校准）

**W1–2 出口标准**
- [x] harness 可一键运行，产出 JSON + Markdown 报告
- [x] 13 个单元/集成测试通过
- [x] 合成样本可复现（seed 固定）
- [ ] 真实数据上：B1 的 `log_mae_views` 低于 B0，且 `spearman_views` ≥ 0.35
- [ ] 真实数据上：`top10_hit` ≥ 0.25（随机约 0.10）

**W5–6 目标（Surrogate 上线前需达到，暂定）**
- `spearman_views` ≥ 0.45 且比 B1 高 ≥ 10%（相对）
- `coverage_p10_p90` ∈ [0.75, 0.85]
- `tips_spearman` 明显 > 0（若打赏样本充足）
- 报告含消融：仅 metadata vs +多模态 embedding

## 7. 报告格式

```
reports/<name>/backtest_report.md
reports/<name>/backtest_report.json
```

JSON 顶层：`n_rows`, `cutoff`, `seed`, `splits.{split}.{n_train,n_test,models.{name}.metrics}`。

## 8. 合成样本的参考结果（900 行，seed=20261227，非真实）

| split | model | Spearman(views) | logMAE(views) | Top10% hit | Top10% lift | P10–P90 coverage | Tips MAE | Spearman(tips) |
|---|---|---|---|---|---|---|---|---|
| time_holdout | B0_median | n/a | 0.861 | 0.091 | 0.941 | 0.831 | 3240.8 | n/a |
| time_holdout | B1_ridge | 0.814 | 0.554 | 0.318 | 2.568 | 0.756 | 3178.1 | 0.729 |
| unseen_creators | B0_median | n/a | 0.989 | 0.150 | 1.004 | 0.738 | 3567.9 | n/a |
| unseen_creators | B1_ridge | 0.719 | 0.762 | 0.400 | 2.345 | 0.621 | 5700.4 | 0.637 |

**解读（合成数据，仅演示）**
- 合成 DGP 中特征→播放关系较强，B1 排序 0.72–0.81；真实数据预计显著更低。
- 未见创作者（unseen_creators）上 B1 的 tips MAE 反而高于 B0 → 打赏对"新创作者"外推很难；这正是 §7 要单独校准的原因。
- 区间覆盖 0.62–0.76 < 0.80：残差分位数忽略了参数估计不确定性；W7–8 用分层/加权 conformal 修正。

## 9. 已知限制 & 下一步

1. **合成数据 ≠ 真实效应**：不要把上表当行业基准。
2. 目前特征只有表格特征；**多模态 embedding** 是 W5–6 的增量（`video_embedding` 等）。
3. 打赏高度零膨胀（多数视频 0 打赏），MAE 对少数大额敏感 → 需要"是否打赏 × 金额"两段模型 + 分层评估。
4. 平台算法漂移：需要滚动窗口回测（按周）+ 漂移监控（W7–8）。
5. 决策指标：`top10_lift` 比 MAE 更贴近"选爆款"的真实目标，后续可加"选中 Top-K 的真实播放总和 / 随机 Top-K"作 headline。
