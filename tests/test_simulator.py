from mmsim.agents import FixedSpreadMarketMaker, NoiseTrader
from mmsim.simulator import MarketMakingSimulator


def test_simulator_initializes_two_sided_market():
    market_maker = FixedSpreadMarketMaker(
        half_spread=1,
        order_size=5,
    )
    noise_trader = NoiseTrader(
        arrival_rate=2.0,
        seed=42,
    )
    simulator = MarketMakingSimulator(
        reference_price=100,
        market_maker=market_maker,
        noise_trader=noise_trader,
    )

    simulator.initialize()

    assert simulator.order_book.best_bid() == 99
    assert simulator.order_book.best_ask() == 101


def test_simulator_step_executes_noise_order():
    market_maker = FixedSpreadMarketMaker(
        half_spread=1,
        order_size=5,
    )
    noise_trader = NoiseTrader(
        arrival_rate=2.0,
        max_order_size=1,
        seed=42,
    )
    simulator = MarketMakingSimulator(
        reference_price=100,
        market_maker=market_maker,
        noise_trader=noise_trader,
    )

    simulator.initialize()
    result = simulator.step()

    assert result["time"] > 0
    assert abs(result["inventory"]) == 1
    assert result["pnl"] == 1
    assert result["fill_count"] == 1

    assert simulator.order_book.best_bid() == 99
    assert simulator.order_book.best_ask() == 101


def test_simulator_runs_multiple_events():
    market_maker = FixedSpreadMarketMaker(
        half_spread=1,
        order_size=5,
    )
    noise_trader = NoiseTrader(
        arrival_rate=2.0,
        max_order_size=1,
        seed=42,
    )
    simulator = MarketMakingSimulator(
        reference_price=100,
        market_maker=market_maker,
        noise_trader=noise_trader,
    )

    results = simulator.run(num_events=5)

    assert len(results) == 5
    assert results[-1]["pnl"] == 5
    assert sum(result["fill_count"] for result in results) == 5

    times = [result["time"] for result in results]

    assert all(
        earlier < later
        for earlier, later in zip(times, times[1:])
    )


def test_simulator_converts_history_to_dataframe():
    simulator = MarketMakingSimulator(
        reference_price=100,
        market_maker=FixedSpreadMarketMaker(
            half_spread=1,
            order_size=5,
        ),
        noise_trader=NoiseTrader(
            arrival_rate=2.0,
            max_order_size=1,
            seed=42,
        ),
    )

    simulator.run(num_events=3)
    results = simulator.to_frame()

    assert len(results) == 3
    assert list(results["side"].unique()) == ["BUY", "SELL"]
    assert results["reference_price"].eq(100).all()
    assert results["best_bid"].eq(99).all()
    assert results["best_ask"].eq(101).all()
    assert results["mid"].eq(100.0).all()
    assert results["inventory_pnl"].eq(0).all()


def test_moving_price_revalues_inventory_after_each_fill():
    def run(price_step):
        simulator = MarketMakingSimulator(
            reference_price=100,
            market_maker=FixedSpreadMarketMaker(half_spread=1, order_size=5),
            noise_trader=NoiseTrader(arrival_rate=2.0, max_order_size=1, seed=42),
            price_step=price_step,
            price_seed=43,
        )
        simulator.run(num_events=20)
        return simulator.to_frame()

    moving = run(price_step=2)
    fixed = run(price_step=0)
    pnl_change = moving["pnl"].diff()
    pnl_change.iloc[0] = moving["pnl"].iloc[0]

    assert moving.equals(run(price_step=2))
    assert moving[["time", "side", "order_qty", "inventory"]].equals(
        fixed[["time", "side", "order_qty", "inventory"]]
    )
    assert set(moving["reference_price_change"]) == {-2, 2}
    assert moving["reference_price"].equals(
        100 + moving["reference_price_change"].cumsum()
    )
    assert moving["best_bid"].eq(moving["reference_price"] - 1).all()
    assert moving["best_ask"].eq(moving["reference_price"] + 1).all()
    assert moving["execution_pnl"].eq(1).all()
    assert moving["inventory_pnl"].eq(
        moving["inventory"] * moving["reference_price_change"]
    ).all()
    assert pnl_change.eq(moving["execution_pnl"] + moving["inventory_pnl"]).all()
