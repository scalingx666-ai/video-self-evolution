# Backtest report - videos_sample.csv

- rows: 900
- cutoff: 2026-12-04T23:19:00Z
- seed: 42

## time_holdout

train=675  test=225

| model | Spearman(views) | logMAE(views) | Top10% hit | Top10% lift | P10-P90 coverage | Tips MAE | Spearman(tips) |
|---|---|---|---|---|---|---|---|
| B0_median | n/a | 0.861 | 0.091 | 0.941 | 0.831 | 3240.773 | n/a |
| B1_ridge | 0.814 | 0.554 | 0.318 | 2.568 | 0.756 | 3178.146 | 0.729 |

## unseen_creators

train=694  test=206

| model | Spearman(views) | logMAE(views) | Top10% hit | Top10% lift | P10-P90 coverage | Tips MAE | Spearman(tips) |
|---|---|---|---|---|---|---|---|
| B0_median | n/a | 0.989 | 0.150 | 1.004 | 0.738 | 3567.902 | n/a |
| B1_ridge | 0.719 | 0.762 | 0.400 | 2.345 | 0.621 | 5700.449 | 0.637 |

