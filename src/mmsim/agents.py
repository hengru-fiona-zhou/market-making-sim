import numpy as np

from mmsim.orderbook import Side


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