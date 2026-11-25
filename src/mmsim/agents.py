import numpy as np

from mmsim.orderbook import Fill, OrderBook, Side


class NoiseTrader:
    def __init__(
        self,
        arrival_rate: float,
        max_order_size: int = 5,
        seed: int | None = None,
    ) -> None:
        if arrival_rate <= 0:
            raise ValueError("arrival_rate must be positive")

        if max_order_size <= 0:
            raise ValueError("max_order_size must be positive")

        self.arrival_rate = arrival_rate
        self.max_order_size = max_order_size
        self.rng = np.random.default_rng(seed)

    def sample_interarrival(self) -> float:
        return float(
            self.rng.exponential(
                scale=1 / self.arrival_rate
            )
        )

    def sample_order(self) -> tuple[Side, int]:
        side = (
            Side.BUY
            if self.rng.random() < 0.5
            else Side.SELL
        )

        qty = int(
            self.rng.integers(
                low=1,
                high=self.max_order_size + 1,
            )
        )

        return side, qty

class FixedSpreadMarketMaker:
    def __init__(
        self,
        half_spread: int,
        order_size: int,
        owner: str = "mm",
    ) -> None:
        if half_spread <= 0:
            raise ValueError("half_spread must be positive")

        if order_size <= 0:
            raise ValueError("order_size must be positive")

        self.half_spread = half_spread
        self.order_size = order_size
        self.owner = owner

        self.cash = 0
        self.inventory = 0

        self.bid_order_id: int | None = None
        self.ask_order_id: int | None = None

    def quote_prices(
        self,
        reference_price: int,
    ) -> tuple[int, int]:
        bid_price = reference_price - self.half_spread
        ask_price = reference_price + self.half_spread

        return bid_price, ask_price

    def refresh_quotes(
        self,
        order_book: OrderBook,
        reference_price: int,
    ) -> list[Fill]:
        if self.bid_order_id is not None:
            order_book.cancel(self.bid_order_id)

        if self.ask_order_id is not None:
            order_book.cancel(self.ask_order_id)

        bid_price, ask_price = self.quote_prices(reference_price)

        bid_order_id, bid_fills = order_book.add_limit_order(
            side=Side.BUY,
            price=bid_price,
            qty=self.order_size,
            owner=self.owner,
        )
        ask_order_id, ask_fills = order_book.add_limit_order(
            side=Side.SELL,
            price=ask_price,
            qty=self.order_size,
            owner=self.owner,
        )

        self.bid_order_id = (
            bid_order_id
            if bid_order_id in order_book.orders
            else None
        )
        self.ask_order_id = (
            ask_order_id
            if ask_order_id in order_book.orders
            else None
        )

        return bid_fills + ask_fills

    def process_fills(
        self,
        fills: list[Fill],
    ) -> None:
        for fill in fills:
            if fill.maker_owner != self.owner:
                continue

            if fill.aggressor_side == Side.BUY:
                self.inventory -= fill.qty
                self.cash += fill.price * fill.qty

            elif fill.aggressor_side == Side.SELL:
                self.inventory += fill.qty
                self.cash -= fill.price * fill.qty

    def mark_to_market(
        self,
        reference_price: int,
    ) -> int:
        return self.cash + self.inventory * reference_price