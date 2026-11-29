from mmsim.orderbook import OrderBook, Side


def test_market_order_stops_at_price_limit_and_discards_remainder():
    book = OrderBook()
    book.add_limit_order(Side.SELL, 100, 2, "inside_limit")
    book.add_limit_order(Side.SELL, 101, 5, "outside_limit")

    fills = book.market_order(Side.BUY, 4, "taker", limit_price=100)

    assert [(fill.price, fill.qty) for fill in fills] == [(100, 2)]
    assert book.best_ask() == 101
    assert book.best_bid() is None


def test_resting_orders_set_best_prices():
    ob = OrderBook()

    ob.add_limit_order(Side.BUY, 99, 10, "buyer")
    ob.add_limit_order(Side.SELL, 101, 10, "seller")

    assert ob.best_bid() == 99
    assert ob.best_ask() == 101
    assert ob.spread() == 2
    assert ob.mid() == 100

def test_time_priority_at_same_price():
    ob = OrderBook()

    first_order_id, _ = ob.add_limit_order(
        Side.SELL, 100, 5, "early"
    )
    ob.add_limit_order(Side.SELL, 100, 5, "late")

    fills = ob.market_order(Side.BUY, 5, "taker")

    assert len(fills) == 1
    assert fills[0].maker_order_id == first_order_id
    assert fills[0].maker_owner == "early"

def test_price_priority():
    ob = OrderBook()

    ob.add_limit_order(Side.SELL, 101, 5, "expensive")
    ob.add_limit_order(Side.SELL, 100, 5, "cheap")

    fills = ob.market_order(Side.BUY, 5, "taker")

    assert len(fills) == 1
    assert fills[0].price == 100
    assert fills[0].maker_owner == "cheap"
    assert ob.best_ask() == 101

def test_partial_fill_leaves_remaining_quantity():
    ob = OrderBook()

    order_id, _ = ob.add_limit_order(
        Side.SELL, 100, 10, "maker"
    )

    fills = ob.market_order(Side.BUY, 3, "taker")

    assert len(fills) == 1
    assert fills[0].qty == 3
    assert ob.depth_at(Side.SELL, 100) == 7
    assert order_id in ob.orders
    assert ob.orders[order_id].qty == 7

def test_market_order_sweeps_multiple_price_levels():
    ob = OrderBook()

    ob.add_limit_order(Side.SELL, 100, 5, "maker_100")
    ob.add_limit_order(Side.SELL, 101, 5, "maker_101")

    fills = ob.market_order(Side.BUY, 8, "taker")

    assert len(fills) == 2

    assert fills[0].price == 100
    assert fills[0].qty == 5

    assert fills[1].price == 101
    assert fills[1].qty == 3

    assert ob.best_ask() == 101
    assert ob.depth_at(Side.SELL, 101) == 2

def test_crossing_limit_order_matches_then_rests():
    ob = OrderBook()

    ob.add_limit_order(Side.SELL, 100, 5, "seller")

    order_id, fills = ob.add_limit_order(
        Side.BUY, 102, 8, "buyer"
    )

    assert len(fills) == 1
    assert fills[0].price == 100
    assert fills[0].qty == 5

    assert ob.best_ask() is None
    assert ob.best_bid() == 102
    assert ob.depth_at(Side.BUY, 102) == 3
    assert ob.orders[order_id].qty == 3

def test_non_crossing_limit_order_rests_without_filling():
    ob = OrderBook()

    ob.add_limit_order(Side.SELL, 101, 5, "seller")

    order_id, fills = ob.add_limit_order(
        Side.BUY, 100, 5, "buyer"
    )

    assert fills == []
    assert ob.best_bid() == 100
    assert ob.best_ask() == 101
    assert order_id in ob.orders

def test_cancel_removes_order_and_empty_price_level():
    ob = OrderBook()

    order_id, _ = ob.add_limit_order(
        Side.BUY, 99, 5, "maker"
    )

    assert ob.cancel(order_id) is True
    assert ob.best_bid() is None
    assert order_id not in ob.orders
    assert ob.cancel(order_id) is False

def test_market_order_on_empty_book_returns_no_fills():
    ob = OrderBook()

    fills = ob.market_order(Side.BUY, 10, "taker")

    assert fills == []
    assert ob.best_bid() is None
    assert ob.best_ask() is None

def test_market_sell_hits_highest_bid_first():
    ob = OrderBook()

    ob.add_limit_order(Side.BUY, 99, 5, "bid_99")
    ob.add_limit_order(Side.BUY, 100, 5, "bid_100")

    fills = ob.market_order(Side.SELL, 7, "seller")

    assert len(fills) == 2

    assert fills[0].price == 100
    assert fills[0].qty == 5

    assert fills[1].price == 99
    assert fills[1].qty == 2

    assert ob.best_bid() == 99
    assert ob.depth_at(Side.BUY, 99) == 3
