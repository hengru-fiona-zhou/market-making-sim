import numpy as np
import pandas as pd

from mmsim.agents import FixedSpreadMarketMaker, NoiseTrader
from mmsim.orderbook import OrderBook


SimulationValue = float | int | str
SimulationRecord = dict[str, SimulationValue]

RESULT_COLUMNS = [
    "time",
    "side",
    "order_qty",
    "reference_price",
    "best_bid",
    "best_ask",
    "mid",
    "cash",
    "inventory",
    "pnl",
    "fill_count",
    "reference_price_change",
    "execution_pnl",
    "inventory_pnl",
]


class MarketMakingSimulator:
    def __init__(
        self,
        reference_price: int,
        market_maker: FixedSpreadMarketMaker,
        noise_trader: NoiseTrader,
        *,
        price_step: int = 0,
        price_seed: int | None = None,
    ) -> None:
        if price_step < 0:
            raise ValueError("price_step must be nonnegative")

        self.reference_price = reference_price
        self.market_maker = market_maker
        self.noise_trader = noise_trader
        self.price_step = price_step
        self.price_rng = np.random.default_rng(price_seed) if price_step else None

        self.order_book = OrderBook()
        self.time = 0.0
        self.history: list[SimulationRecord] = []

    def initialize(self) -> None:
        fills = self.market_maker.refresh_quotes(
            order_book=self.order_book,
            reference_price=self.reference_price,
        )
        self.market_maker.process_fills(fills)

    def step(self) -> SimulationRecord:
        self.time += self.noise_trader.sample_interarrival()

        side, qty = self.noise_trader.sample_order()
        previous_pnl = self.market_maker.mark_to_market(self.reference_price)

        fills = self.order_book.market_order(
            side=side,
            qty=qty,
            owner="noise",
            limit_price=self.noise_trader.sample_price_limit(side, self.reference_price),
        )
        self.market_maker.process_fills(fills)

        # Revalue the post-fill inventory before posting quotes for the next event.
        price_change = 0
        if self.price_rng is not None:
            direction = 2 * int(self.price_rng.integers(2)) - 1
            price_change = direction * self.price_step
        inventory_pnl = self.market_maker.inventory * price_change
        self.reference_price += price_change

        quote_fills = self.market_maker.refresh_quotes(
            order_book=self.order_book,
            reference_price=self.reference_price,
        )
        self.market_maker.process_fills(quote_fills)

        best_bid = self.order_book.best_bid()
        best_ask = self.order_book.best_ask()
        mid = self.order_book.mid()

        if best_bid is None or best_ask is None or mid is None:
            raise RuntimeError("market maker failed to maintain two-sided quotes")

        pnl = self.market_maker.mark_to_market(self.reference_price)
        result: SimulationRecord = {
            "time": self.time,
            "side": side.name,
            "order_qty": qty,
            "reference_price": self.reference_price,
            "best_bid": best_bid,
            "best_ask": best_ask,
            "mid": mid,
            "cash": self.market_maker.cash,
            "inventory": self.market_maker.inventory,
            "pnl": pnl,
            "fill_count": len(fills) + len(quote_fills),
            "reference_price_change": price_change,
            "execution_pnl": pnl - previous_pnl - inventory_pnl,
            "inventory_pnl": inventory_pnl,
        }

        self.history.append(result)

        return result

    def run(
        self,
        num_events: int,
    ) -> list[SimulationRecord]:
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

    def to_frame(self) -> pd.DataFrame:
        return pd.DataFrame(
            self.history,
            columns=RESULT_COLUMNS,
        )
