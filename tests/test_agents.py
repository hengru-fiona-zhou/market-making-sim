import pytest

from mmsim.agents import NoiseTrader
from mmsim.orderbook import Side


def test_noise_trader_interarrival_is_positive():
    trader = NoiseTrader(arrival_rate=2.0, seed=42)

    delays = [
        trader.sample_interarrival()
        for _ in range(100)
    ]

    assert all(delay > 0 for delay in delays)


def test_noise_trader_samples_valid_orders():
    trader = NoiseTrader(
        arrival_rate=2.0,
        max_order_size=5,
        seed=42,
    )

    orders = [
        trader.sample_order()
        for _ in range(100)
    ]

    for side, qty in orders:
        assert side in (Side.BUY, Side.SELL)
        assert 1 <= qty <= 5


def test_noise_trader_rejects_invalid_parameters():
    with pytest.raises(ValueError):
        NoiseTrader(arrival_rate=0)

    with pytest.raises(ValueError):
        NoiseTrader(
            arrival_rate=1.0,
            max_order_size=0,
        )


def test_noise_trader_seed_is_reproducible():
    first = NoiseTrader(arrival_rate=2.0, seed=42)
    second = NoiseTrader(arrival_rate=2.0, seed=42)

    first_samples = [
        (first.sample_interarrival(), first.sample_order())
        for _ in range(10)
    ]
    second_samples = [
        (second.sample_interarrival(), second.sample_order())
        for _ in range(10)
    ]

    assert first_samples == second_samples