from argparse import ArgumentParser
from pathlib import Path

import pandas as pd

from mmsim.agents import FixedSpreadMarketMaker, NoiseTrader
from mmsim.analysis import plot_inventory_and_pnl
from mmsim.simulator import MarketMakingSimulator


def run_baseline(
    num_events: int = 1_000,
    seed: int = 42,
    output_dir: str | Path | None = None,
    *,
    price_step: int = 0,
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
        price_step=price_step,
        price_seed=seed + 1,
    )

    simulator.run(num_events=num_events)
    results = simulator.to_frame()

    if output_dir is None:
        output_dir = "results/moving_price" if price_step else "results"
    output_directory = Path(output_dir)
    output_directory.mkdir(parents=True, exist_ok=True)

    csv_path = output_directory / "baseline_history.csv"
    figure_path = output_directory / "baseline_inventory_pnl.png"

    results.to_csv(csv_path, index=False)
    plot_inventory_and_pnl(results, figure_path)

    return results, csv_path, figure_path


def main() -> None:
    parser = ArgumentParser(description="Run the fixed-spread market maker baseline.")
    parser.add_argument(
        "--price-step",
        type=int,
        default=0,
        help="Reference-price move in ticks after each trade event (default: 0).",
    )
    args = parser.parse_args()
    if args.price_step < 0:
        parser.error("--price-step must be nonnegative")

    results, csv_path, figure_path = run_baseline(price_step=args.price_step)

    print(f"events: {len(results)}")
    print(f"final inventory: {results.iloc[-1]['inventory']}")
    print(f"final PnL: {results.iloc[-1]['pnl']}")
    print(f"execution PnL: {results['execution_pnl'].sum()}")
    print(f"inventory PnL: {results['inventory_pnl'].sum()}")
    print(f"history: {csv_path}")
    print(f"figure: {figure_path}")


if __name__ == "__main__":
    main()
