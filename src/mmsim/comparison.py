from argparse import ArgumentParser
from collections.abc import Sequence
from statistics import mean, pstdev

from mmsim.agents import FixedSpreadMarketMaker, InventorySkewMarketMaker, NoiseTrader
from mmsim.simulator import MarketMakingSimulator


def run_comparison(
    num_trials: int = 30,
    num_events: int = 1_000,
    *,
    inventory_bands: Sequence[int] = (5,),
) -> None:
    if num_trials <= 0:
        raise ValueError("num_trials must be positive")
    if num_events <= 0:
        raise ValueError("num_events must be positive")
    if any(band <= 0 for band in inventory_bands):
        raise ValueError("inventory bands must be positive")

    print(f"{num_trials} paired trials, {num_events:,} order events per trial")
    print(
        f"{'Strategy':<20} {'Mean |inventory|':>17} {'Mean peak |inv|':>16} "
        f"{'Fill rate':>10} {'Mean PnL':>10} {'PnL SD':>10}"
    )
    for band in (None, *inventory_bands):
        strategy = "Fixed spread" if band is None else f"Inventory skew ({band})"
        mean_inventories = []
        peak_inventories = []
        fill_rates = []
        terminal_pnls = []

        for trial in range(num_trials):
            if band is None:
                market_maker = FixedSpreadMarketMaker(half_spread=2, order_size=5)
            else:
                market_maker = InventorySkewMarketMaker(
                    half_spread=2, order_size=5, inventory_per_tick=band
                )

            simulator = MarketMakingSimulator(
                reference_price=100,
                market_maker=market_maker,
                noise_trader=NoiseTrader(
                    arrival_rate=2.0, seed=2 * trial, max_cross_ticks=3
                ),
                price_step=1,
                price_seed=2 * trial + 1,
            )
            simulator.run(num_events)
            results = simulator.to_frame()
            absolute_inventory = results["inventory"].abs()
            mean_inventories.append(absolute_inventory.mean())
            peak_inventories.append(absolute_inventory.max())
            fill_rates.append(results["fill_count"].gt(0).mean())
            terminal_pnls.append(int(results["pnl"].iloc[-1]))

        print(
            f"{strategy:<20} {mean(mean_inventories):>17.2f} "
            f"{mean(peak_inventories):>16.2f} {mean(fill_rates):>10.1%} "
            f"{mean(terminal_pnls):>10.1f} {pstdev(terminal_pnls):>10.1f}"
        )


if __name__ == "__main__":
    parser = ArgumentParser(description="Compare fixed-spread and inventory-skew quotes.")
    parser.add_argument(
        "--inventory-bands",
        nargs="+",
        type=int,
        default=[5],
        metavar="UNITS",
        help="Inventory units per tick of quote skew (default: 5).",
    )
    args = parser.parse_args()
    if any(band <= 0 for band in args.inventory_bands):
        parser.error("--inventory-bands requires positive integers")
    run_comparison(inventory_bands=args.inventory_bands)
