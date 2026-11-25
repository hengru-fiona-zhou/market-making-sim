from mmsim.agents import FixedSpreadMarketMaker, NoiseTrader
from mmsim.orderbook import OrderBook


class MarketMakingSimulator:
    def __init__(
        self,
        reference_price: int,
        market_maker: FixedSpreadMarketMaker,
        noise_trader: NoiseTrader,
    ) -> None:
        self.reference_price = reference_price
        self.market_maker = market_maker
        self.noise_trader = noise_trader

        self.order_book = OrderBook()
        self.time = 0.0
        self.history: list[dict[str, float | int]] = []

    def initialize(self) -> None:
        fills = self.market_maker.refresh_quotes(
            order_book=self.order_book,
            reference_price=self.reference_price,
        )
        self.market_maker.process_fills(fills)

    def step(self) -> dict[str, float | int]:
        self.time += self.noise_trader.sample_interarrival()

        side, qty = self.noise_trader.sample_order()

        fills = self.order_book.market_order(
            side=side,
            qty=qty,
            owner="noise",
        )
        self.market_maker.process_fills(fills)

        quote_fills = self.market_maker.refresh_quotes(
            order_book=self.order_book,
            reference_price=self.reference_price,
        )
        self.market_maker.process_fills(quote_fills)

        result: dict[str, float | int] = {
            "time": self.time,
            "cash": self.market_maker.cash,
            "inventory": self.market_maker.inventory,
            "pnl": self.market_maker.mark_to_market(
                self.reference_price
            ),
            "fill_count": len(fills) + len(quote_fills),
        }

        self.history.append(result)

        return result

    def run(
        self,
        num_events: int,
    ) -> list[dict[str, float | int]]:
        if num_events <= 0:
            raise ValueError("num_events must be positive")

        if (
            self.order_book.best_bid() is None
            or self.order_book.best_ask() is None
        ):
            self.initialize()

        for _ in range(num_events):
            self.step()

        return self.history.copy()