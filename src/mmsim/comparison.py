from statistics import mean, pstdev

from mmsim.agents import FixedSpreadMarketMaker, InventorySkewMarketMaker, NoiseTrader
from mmsim.simulator import MarketMakingSimulator


def run_comparison(num_trials: int = 30, num_events: int = 1_000) -> None:
    if num_trials <= 0:
        raise ValueError("num_trials must be positive")

    print(f"{num_trials} paired trials, {num_events:,} order events per trial")
    print(
        f"{'Strategy':<16} {'Mean |inventory|':>17} {'Mean peak |inv|':>16} "
        f"{'Fill rate':>10} {'Mean PnL':>10} {'PnL SD':>10}"
    )
    for strategy in ("Fixed spread", "Inventory skew"):
        mean_inventories = []
        peak_inventories = []
        fill_rates = []
        terminal_pnls = []

        for trial in range(num_trials):
            if strategy == "Inventory skew":
                market_maker = InventorySkewMarketMaker(
                    half_spread=2, order_size=5, inventory_per_tick=5
                )
            else:
                market_maker = FixedSpreadMarketMaker(half_spread=2, order_size=5)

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
            f"{strategy:<16} {mean(mean_inventories):>17.2f} "
            f"{mean(peak_inventories):>16.2f} {mean(fill_rates):>10.1%} "
            f"{mean(terminal_pnls):>10.1f} {pstdev(terminal_pnls):>10.1f}"
        )


if __name__ == "__main__":
    run_comparison()
