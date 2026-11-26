from pathlib import Path

import pandas as pd
from matplotlib.figure import Figure


REQUIRED_COLUMNS = {"time", "inventory", "pnl"}


def plot_inventory_and_pnl(
    results: pd.DataFrame,
    output_path: str | Path,
) -> Path:
    missing_columns = REQUIRED_COLUMNS.difference(results.columns)

    if missing_columns:
        missing = ", ".join(sorted(missing_columns))
        raise ValueError(f"results are missing required columns: {missing}")

    if results.empty:
        raise ValueError("results must contain at least one event")

    path = Path(output_path)
    path.parent.mkdir(parents=True, exist_ok=True)

    figure = Figure(figsize=(10, 6), layout="constrained")
    inventory_axis, pnl_axis = figure.subplots(
        nrows=2,
        ncols=1,
        sharex=True,
    )

    inventory_axis.plot(
        results["time"],
        results["inventory"],
        color="#2563eb",
        linewidth=1.5,
    )
    inventory_axis.axhline(0, color="#64748b", linewidth=0.8)
    inventory_axis.set_ylabel("Inventory")
    inventory_axis.set_title("Fixed-Spread Market Maker Baseline")
    inventory_axis.grid(alpha=0.25)

    pnl_axis.plot(
        results["time"],
        results["pnl"],
        color="#16a34a",
        linewidth=1.5,
    )
    pnl_axis.set_xlabel("Simulation time")
    pnl_axis.set_ylabel("Mark-to-market PnL")
    pnl_axis.grid(alpha=0.25)

    figure.savefig(path, dpi=160)

    return path
