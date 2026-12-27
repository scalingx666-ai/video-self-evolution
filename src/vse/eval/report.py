"""Render a backtest report dict as Markdown."""

from __future__ import annotations

_COLUMNS = [
    ("spearman_views", "Spearman(views)"),
    ("log_mae_views", "logMAE(views)"),
    ("top10_hit", "Top10% hit"),
    ("top10_lift", "Top10% lift"),
    ("coverage_p10_p90", "P10-P90 coverage"),
    ("tips_revenue_mae", "Tips MAE"),
    ("tips_spearman", "Spearman(tips)"),
]


def _fmt(v):
    if v is None:
        return "n/a"
    if isinstance(v, float):
        return f"{v:.3f}"
    return str(v)


def results_to_markdown(report: dict, title: str = "Backtest report") -> str:
    lines = [
        f"# {title}",
        "",
        f"- rows: {report.get('n_rows')}",
        f"- cutoff: {report.get('cutoff')}",
        f"- seed: {report.get('seed')}",
        "",
    ]
    for split_name, split in report.get("splits", {}).items():
        lines.append(f"## {split_name}")
        lines.append("")
        lines.append(f"train={split.get('n_train')}  test={split.get('n_test')}")
        lines.append("")
        header = "| model | " + " | ".join(label for _, label in _COLUMNS) + " |"
        sep = "|---|" + "---|" * len(_COLUMNS)
        lines += [header, sep]
        for model_name, metrics in split.get("models", {}).items():
            row = " | ".join(_fmt(metrics.get(key)) for key, _ in _COLUMNS)
            lines.append(f"| {model_name} | {row} |")
        lines.append("")
    return "\n".join(lines) + "\n"
