import pytest

from mmsim.agents import FixedSpreadMarketMaker, InventorySkewMarketMaker, NoiseTrader
from mmsim.orderbook import Fill, OrderBook, Side


@pytest.mark.parametrize(
    ("inventory", "quotes"), [(4, (98, 102)), (5, (97, 101)), (-50, (100, 104))]
)
def test_inventory_skew_preserves_spread_and_limits_shift(inventory, quotes):
    maker = InventorySkewMarketMaker(half_spread=2, order_size=5, inventory_per_tick=5)
    maker.inventory = inventory

    assert maker.quote_prices(100) == quotes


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
def test_fixed_spread_market_maker_quotes_symmetrically():
    market_maker = FixedSpreadMarketMaker(
        half_spread=2,
        order_size=5,
    )

    bid_price, ask_price = market_maker.quote_prices(
        reference_price=100
    )

    assert bid_price == 98
    assert ask_price == 102

def test_fixed_spread_market_maker_posts_two_sided_quotes():
    order_book = OrderBook()
    market_maker = FixedSpreadMarketMaker(
        half_spread=1,
        order_size=5,
    )

    market_maker.refresh_quotes(
        order_book=order_book,
        reference_price=100,
    )

    assert order_book.best_bid() == 99
    assert order_book.best_ask() == 101
    assert order_book.depth_at(Side.BUY, 99) == 5
    assert order_book.depth_at(Side.SELL, 101) == 5

    assert market_maker.bid_order_id in order_book.orders
    assert market_maker.ask_order_id in order_book.orders
def test_fixed_spread_market_maker_replaces_old_quotes():
    order_book = OrderBook()
    market_maker = FixedSpreadMarketMaker(
        half_spread=1,
        order_size=5,
    )

    market_maker.refresh_quotes(
        order_book=order_book,
        reference_price=100,
    )

    old_bid_order_id = market_maker.bid_order_id
    old_ask_order_id = market_maker.ask_order_id

    market_maker.refresh_quotes(
        order_book=order_book,
        reference_price=105,
    )

    assert old_bid_order_id not in order_book.orders
    assert old_ask_order_id not in order_book.orders

    assert order_book.depth_at(Side.BUY, 99) == 0
    assert order_book.depth_at(Side.SELL, 101) == 0

    assert order_book.best_bid() == 104
    assert order_book.best_ask() == 106

    assert market_maker.bid_order_id in order_book.orders
    assert market_maker.ask_order_id in order_book.orders

def test_market_maker_processes_sell_fill():
    market_maker = FixedSpreadMarketMaker(
        half_spread=1,
        order_size=5,
    )

    fill = Fill(
        maker_order_id=1,
        taker_order_id=2,
        maker_owner="mm",
        taker_owner="noise",
        price=101,
        qty=2,
        aggressor_side=Side.BUY,
    )

    market_maker.process_fills([fill])

    assert market_maker.inventory == -2
    assert market_maker.cash == 202

def test_market_maker_processes_buy_fill():
    market_maker = FixedSpreadMarketMaker(
        half_spread=1,
        order_size=5,
    )

    fill = Fill(
        maker_order_id=1,
        taker_order_id=2,
        maker_owner="mm",
        taker_owner="noise",
        price=99,
        qty=2,
        aggressor_side=Side.SELL,
    )

    market_maker.process_fills([fill])

    assert market_maker.inventory == 2
    assert market_maker.cash == -198

def test_market_maker_marks_inventory_to_market():
    market_maker = FixedSpreadMarketMaker(
        half_spread=1,
        order_size=5,
    )

    market_maker.cash = -198
    market_maker.inventory = 2

    pnl = market_maker.mark_to_market(
        reference_price=100
    )

    assert pnl == 2
