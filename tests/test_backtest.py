import json

from vse.data.synthetic import generate_videos
from vse.eval.backtest import run_backtest
from vse.eval.report import results_to_markdown


def test_backtest_smoke():
    df = generate_videos(260, seed=3)
    report = run_backtest(df)

    assert report["n_rows"] == len(df)
    assert set(report["splits"]) == {"time_holdout", "unseen_creators"}

    for split in report["splits"].values():
        assert split["n_train"] > 0 and split["n_test"] > 0
        assert set(split["models"]) == {"B0_median", "B1_ridge"}
        for model_name, metrics in split["models"].items():
            assert metrics["log_mae_views"] >= 0.0
            assert 0.0 <= metrics["top10_hit"] <= 1.0
            assert 0.0 <= metrics["coverage_p10_p90"] <= 1.0
            assert metrics["tips_revenue_mae"] >= 0.0
            if model_name == "B1_ridge":
                assert metrics["spearman_views"] is not None
                assert -1.0 <= metrics["spearman_views"] <= 1.0


def test_report_is_json_serialisable_and_markdown_renders():
    df = generate_videos(200, seed=4)
    report = run_backtest(df)
    json.dumps(report)  # must not raise
    md = results_to_markdown(report)
    assert "B1_ridge" in md and "time_holdout" in md
