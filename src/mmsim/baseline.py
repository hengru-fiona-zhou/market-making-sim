from pathlib import Path

import pandas as pd

from mmsim.agents import FixedSpreadMarketMaker, NoiseTrader
from mmsim.analysis import plot_inventory_and_pnl
from mmsim.simulator import MarketMakingSimulator


def run_baseline(
    num_events: int = 1_000,
    seed: int = 42,
    output_dir: str | Path = "results",
) -> tuple[pd.DataFrame, Path, Path]:
    market_maker = FixedSpreadMarketMaker(
        half_spread=1,
        order_size=5,
    )
    noise_trader = NoiseTrader(
        arrival_rate=2.0,
        max_order_size=5,
        seed=seed,
    )
    simulator = MarketMakingSimulator(
        reference_price=100,
        market_maker=market_maker,
        noise_trader=noise_trader,
    )

    simulator.run(num_events=num_events)
    results = simulator.to_frame()

    output_directory = Path(output_dir)
    output_directory.mkdir(parents=True, exist_ok=True)

    csv_path = output_directory / "baseline_history.csv"
    figure_path = output_directory / "baseline_inventory_pnl.png"

    results.to_csv(csv_path, index=False)
    plot_inventory_and_pnl(results, figure_path)

    return results, csv_path, figure_path


def main() -> None:
    results, csv_path, figure_path = run_baseline()

    print(f"events: {len(results)}")
    print(f"final inventory: {results.iloc[-1]['inventory']}")
    print(f"final PnL: {results.iloc[-1]['pnl']}")
    print(f"history: {csv_path}")
    print(f"figure: {figure_path}")


if __name__ == "__main__":
    main()
