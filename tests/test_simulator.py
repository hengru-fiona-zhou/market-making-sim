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