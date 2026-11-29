from __future__ import annotations

from collections import deque
from dataclasses import dataclass
from enum import Enum
from typing import Deque, Dict, List, Optional, Tuple


class Side(Enum):
    BUY = 1
    SELL = -1


@dataclass
class Order:
    order_id: int
    side: Side
    price: int
    qty: int
    owner: str
    timestamp: int


@dataclass
class Fill:
    maker_order_id: int
    taker_order_id: int
    maker_owner: str
    taker_owner: str
    price: int
    qty: int
    aggressor_side: Side


class OrderBook:
    def __init__(self) -> None:
        self.bids: Dict[int, Deque[Order]] = {}
        self.asks: Dict[int, Deque[Order]] = {}
        self.orders: Dict[int, Order] = {}
        self._next_id = 1
        self._clock = 0

    def best_bid(self) -> Optional[int]:
        return max(self.bids) if self.bids else None

    def best_ask(self) -> Optional[int]:
        return min(self.asks) if self.asks else None

    def mid(self) -> Optional[float]:
        best_bid = self.best_bid()
        best_ask = self.best_ask()

        if best_bid is None or best_ask is None:
            return None

        return (best_bid + best_ask) / 2

    def spread(self) -> Optional[int]:
        best_bid = self.best_bid()
        best_ask = self.best_ask()

        if best_bid is None or best_ask is None:
            return None

        return best_ask - best_bid

    def depth_at(self, side: Side, price: int) -> int:
        book = self.bids if side == Side.BUY else self.asks
        return sum(order.qty for order in book.get(price, ()))

    def _new_id(self) -> int:
        order_id = self._next_id
        self._next_id += 1
        return order_id

    def _tick(self) -> int:
        self._clock += 1
        return self._clock

    def _match(
        self,
        taker: Order,
        limit_price: Optional[int],
    ) -> List[Fill]:
        fills: List[Fill] = []

        opposite_book = (
            self.asks if taker.side == Side.BUY else self.bids
        )

        while taker.qty > 0 and opposite_book:
            best_price = (
                min(opposite_book)
                if taker.side == Side.BUY
                else max(opposite_book)
            )

            if limit_price is not None:
                if (
                    taker.side == Side.BUY
                    and best_price > limit_price
                ):
                    break

                if (
                    taker.side == Side.SELL
                    and best_price < limit_price
                ):
                    break

            queue = opposite_book[best_price]

            while taker.qty > 0 and queue:
                maker = queue[0]
                fill_qty = min(taker.qty, maker.qty)

                fills.append(
                    Fill(
                        maker_order_id=maker.order_id,
                        taker_order_id=taker.order_id,
                        maker_owner=maker.owner,
                        taker_owner=taker.owner,
                        price=maker.price,
                        qty=fill_qty,
                        aggressor_side=taker.side,
                    )
                )

                taker.qty -= fill_qty
                maker.qty -= fill_qty

                if maker.qty == 0:
                    queue.popleft()
                    del self.orders[maker.order_id]

            if not queue:
                del opposite_book[best_price]

        return fills

    def add_limit_order(
        self,
        side: Side,
        price: int,
        qty: int,
        owner: str,
    ) -> Tuple[int, List[Fill]]:
        order = Order(
            order_id=self._new_id(),
            side=side,
            price=price,
            qty=qty,
            owner=owner,
            timestamp=self._tick(),
        )

        fills = self._match(order, price)

        if order.qty > 0:
            book = self.bids if side == Side.BUY else self.asks
            book.setdefault(price, deque()).append(order)
            self.orders[order.order_id] = order

        return order.order_id, fills

    def market_order(
        self,
        side: Side,
        qty: int,
        owner: str,
        *,
        limit_price: Optional[int] = None,
    ) -> List[Fill]:
        """Match immediately up to the optional price limit and discard the remainder."""
        order = Order(
            order_id=self._new_id(),
            side=side,
            price=0,
            qty=qty,
            owner=owner,
            timestamp=self._tick(),
        )

        return self._match(order, limit_price=limit_price)

    def cancel(self, order_id: int) -> bool:
        order = self.orders.get(order_id)

        if order is None:
            return False

        book = self.bids if order.side == Side.BUY else self.asks
        queue = book[order.price]

        queue.remove(order)
        del self.orders[order_id]

        if not queue:
            del book[order.price]

        return True
