import pandas as pd
import pytest

from mmsim.analysis import plot_inventory_and_pnl
from mmsim.baseline import run_baseline


def test_plot_inventory_and_pnl_writes_image(tmp_path):
    results = pd.DataFrame(
        {
            "time": [0.1, 0.3, 0.8],
            "inventory": [1, 0, -1],
            "pnl": [1, 2, 3],
        }
    )

    output_path = tmp_path / "inventory_pnl.png"
    returned_path = plot_inventory_and_pnl(results, output_path)

    assert returned_path == output_path
    assert output_path.exists()
    assert output_path.stat().st_size > 0


def test_plot_inventory_and_pnl_rejects_empty_results(tmp_path):
    empty_results = pd.DataFrame(
        columns=["time", "inventory", "pnl"]
    )

    with pytest.raises(ValueError, match="at least one event"):
        plot_inventory_and_pnl(
            empty_results,
            tmp_path / "empty.png",
        )


def test_run_baseline_writes_reproducible_outputs(tmp_path):
    results, csv_path, figure_path = run_baseline(
        num_events=10,
        seed=42,
        output_dir=tmp_path,
    )

    assert len(results) == 10
    assert csv_path.exists()
    assert figure_path.exists()
    assert results.iloc[-1]["pnl"] > 0
