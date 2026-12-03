# Market Making Simulator

A research-oriented Python simulator for exploring limit order book mechanics, spread capture, inventory risk, and adverse selection.

> **Status:** Work in progress. The simulator supports a price-time-priority order book, seeded Poisson order flow, fixed-spread and inventory-skew quotes, and PnL attribution with a moving reference price.

## Why this project exists

Market making looks simple at first: continuously quote a bid below a reference price and an ask above it, then earn the spread when both sides trade. The difficult part is that fills do not arrive symmetrically. A market maker can accumulate a large position, trade against better-informed participants, or earn a small spread many times before losing much more when the market moves.

This project was inspired by those tensions in electronic market microstructure:

- How does a price-time-priority limit order book actually match orders?
- Under what conditions does a fixed-spread strategy earn the spread?
- How does one-sided order flow create inventory risk?
- How should a market maker change its quotes when inventory becomes unbalanced?
- How does an informed trader turn apparently profitable fills into adverse selection?
- Which parameters matter most for PnL, risk, and fill rate?

The simulator is intended to make these questions concrete. Rather than treating the exchange as a black box, it models the order book, traders, fills, cash, inventory, and eventually PnL as explicit components that can be tested and inspected.

The longer-term strategy work is motivated by classic inventory-aware market-making ideas, especially the Avellaneda–Stoikov framework. The goal is not to reproduce a production trading system or a paper line by line, but to build a small environment in which the economic intuition can be observed experimentally.

## Project goals

The project has four main goals:

1. **Model exchange mechanics correctly.** Implement a central limit order book with price priority, time priority, partial fills, cancellation, crossing limit orders, and market orders.
2. **Connect trading decisions to accounting.** Track fills, cash, inventory, mark-to-market PnL, drawdown, and risk-adjusted performance.
3. **Compare market-making strategies.** Start with symmetric fixed-spread quotes, then introduce inventory skew and informed order flow.
4. **Produce reproducible research.** Use deterministic random seeds, focused unit tests, parameter sweeps, and saved plots or tables.

## Scope and non-goals

This simulator deliberately prioritizes clarity and testability over exchange-level performance.

In scope:

- discrete prices represented in integer ticks;
- a price-time-priority order book;
- limit orders, market orders, cancellation, and partial fills;
- stochastic order arrival and order size;
- fixed-spread and inventory-aware market makers;
- cash, inventory, PnL, drawdown, Sharpe ratio, and parameter sensitivity;
- adverse selection from an informed trader;
- reproducible experiments and visualizations.

Not currently in scope:

- nanosecond latency or exchange gateway engineering;
- queue-position estimation from real venue feeds;
- fees, rebates, maker/taker tiers, or exchange-specific rules;
- hidden, iceberg, pegged, stop, or auction orders;
- smart order routing across multiple venues;
- production deployment or live trading.

A C++ rewrite of the matching core and a replay of Binance BTC/USDT level-2 data are possible extensions, not requirements for the first complete version.

## Current implementation status

| Area | Status | Notes |
|---|---:|---|
| Project structure and Python environment | Complete | Python 3.12 project with `src/` layout and pytest configuration |
| Price-time-priority order book | Complete | Resting orders, matching, partial fills, crossing limits, market orders, and cancellation |
| Seeded Poisson noise trader | Complete | Exponential inter-arrival times, random side and size, reproducible RNG |
| Fixed-spread quote calculation | Complete | Symmetric bid and ask around a reference price |
| Quote placement and replacement | Complete | Cancels old quotes and posts a fresh two-sided market |
| Fill accounting | Complete | Buy-side and sell-side fills update cash and inventory |
| Event-driven simulation loop | Complete | Coordinates quote refreshes and seeded noise-trader arrivals |
| Mark-to-market PnL | Complete | Cash plus inventory valued at the current reference price |
| Baseline analysis | Complete | DataFrame history, CSV export, and inventory/PnL figure |
| Reference-price model | Complete | Optional seeded tick random walk with per-event PnL attribution |
| Inventory-skew experiment | Complete | Paired comparison with price-sensitive order flow |
| Research report and plots | Planned | Drawdown, Sharpe, and sensitivity analysis |
| Historical L2 replay | Optional | Potential Binance BTC/USDT extension |

## Baseline experiment

Run the seeded 1,000-event fixed-spread baseline from the repository root:

```bash
PYTHONPATH=src python -m mmsim.baseline
```

The experiment writes a detailed event history to `results/baseline_history.csv` and saves the following figure:

![Fixed-spread baseline inventory and PnL](results/baseline_inventory_pnl.png)

With order-flow seed `42`, inventory follows a random walk as buy and sell market orders arrive. At a constant reference price, each filled unit adds one tick of mark-to-market PnL.

Run the same order flow with a reference price that moves up or down one tick, with equal probability, after each order event.

```bash
PYTHONPATH=src python -m mmsim.baseline --price-step 1
```

This run saves the CSV and figure under `results/moving_price/`. It uses a separate price seed (`43`) so both runs see the same orders. Over 1,000 events, the constant-price run finishes at `+3,085` ticks × units. The moving-price run earns the same `+3,085` from execution, loses `530` to inventory revaluation, and finishes at `+2,555`.

## Inventory-skew experiment

```bash
PYTHONPATH=src python -m mmsim.comparison
```

Both strategies quote a four-tick spread. The inventory-skew strategy shifts both quotes down when long and up when short, by one tick per five units of inventory by default, capped at two ticks. A lower ask makes selling inventory easier when the market maker is long. A higher bid makes buying inventory easier when it is short.

Each order samples a willingness to cross of zero to three ticks from the reference price. A buy executes only at or below its maximum price, and a sell executes only at or above its minimum price. Unfilled quantities are discarded. Both strategies get the same seeded order attempts and reference-price path within each trial.

Compare several inventory thresholds on the same trial seeds:

```bash
PYTHONPATH=src python -m mmsim.comparison --inventory-bands 2 5 10 20
```

| Strategy (inventory units per tick of skew) | Mean absolute inventory | Mean peak absolute inventory | Fill rate | Mean final PnL | Final PnL SD |
|---|---:|---:|---:|---:|---:|
| Fixed spread | 43.43 | 104.00 | 50.0% | 3,484.5 | 1,701.0 |
| Inventory skew (2) | 2.54 | 8.00 | 50.1% | 1,897.7 | 145.0 |
| Inventory skew (5) | 4.28 | 13.00 | 49.9% | 2,555.5 | 252.9 |
| Inventory skew (10) | 7.00 | 21.00 | 50.1% | 2,798.6 | 321.8 |
| Inventory skew (20) | 11.87 | 32.00 | 50.1% | 2,963.3 | 459.3 |

The comparison uses 30 paired trials of 1,000 events. Fill rate is the share of order attempts with a fill. PnL is in ticks × units, and its standard deviation is measured across trial endings. Among the tested bands, smaller bands give lower inventory exposure, lower PnL variability, and lower mean PnL. Fill rates stay near 50% in this order-flow model.

## How the model works

### 1. Prices are integer ticks

Prices are stored as integers instead of floating-point values. A value such as `100` means 100 ticks, not necessarily 100 dollars.

This avoids floating-point comparisons such as `100.1 + 0.2 != 100.3` and makes order-book priority unambiguous. A later data adapter can convert between venue prices and ticks using a configured tick size.

### 2. The limit order book

The `OrderBook` maintains two sides:

- `bids`: buy orders grouped by price;
- `asks`: sell orders grouped by price.

Each price level contains a `deque` of orders. The front of the deque is the earliest surviving order at that price, which gives first-in, first-out time priority. A separate `orders` dictionary maps order IDs to live orders for direct lookup and cancellation.

The matching rule is:

1. choose the best available price on the opposite side;
2. stop if a limit order would no longer cross;
3. match the oldest order at that price;
4. trade the smaller of maker quantity and taker quantity;
5. remove fully filled orders and empty price levels;
6. continue until the incoming order is filled or no eligible liquidity remains.

For a buy order, the best eligible ask is the lowest ask. For a sell order, the best eligible bid is the highest bid. Within a price level, the oldest order trades first.

The execution price is the resting maker's price. This matches the usual intuition that an incoming aggressive order accepts liquidity already displayed in the book.

### 3. Orders and fills

An `Order` records:

- unique order ID;
- side (`BUY` or `SELL`);
- price in ticks;
- remaining quantity;
- owner;
- sequence timestamp.

A `Fill` records both sides of an execution:

- maker and taker order IDs;
- maker and taker owners;
- execution price and quantity;
- aggressor side.

Keeping aggressor direction is important for accounting. If the aggressor buys, the resting market maker sells: its inventory decreases and its cash increases. If the aggressor sells, the market maker buys: its inventory increases and its cash decreases.

### 4. Poisson noise trader

The `NoiseTrader` represents uninformed market-order flow.

If arrivals follow a Poisson process with rate \(\lambda\), the waiting time between orders is exponentially distributed:

\[
\Delta t \sim \operatorname{Exponential}(1 / \lambda)
\]

The current implementation:

- samples a positive inter-arrival time;
- chooses buy or sell with equal probability;
- samples integer quantity from 1 through `max_order_size`;
- uses NumPy's `default_rng(seed)` for reproducibility;
- rejects non-positive arrival rates and order-size limits.

This is intentionally simple. Later experiments can introduce autocorrelated signs, heavy-tailed order sizes, time-varying intensity, or imbalance-dependent flow.

### 5. Fixed-spread market maker

The first strategy posts symmetric quotes around a reference price \(S_t\):

\[
\text{bid}_t = S_t - h
\]

\[
\text{ask}_t = S_t + h
\]

where \(h\) is the configured half-spread in ticks. The full quoted spread is therefore \(2h\).

For example, with reference price `100` and half-spread `2`, the market maker quotes `98 / 102`.

On refresh, the strategy:

1. cancels its previous bid and ask if they are still live;
2. calculates new prices from the reference price;
3. submits a new buy limit order and sell limit order;
4. stores the IDs only if the orders remain in the book;
5. returns any fills generated while posting the new quotes.

The last two steps matter because a limit order can cross existing liquidity immediately instead of resting in the book.

### 6. Cash, inventory, and PnL

Trading performance cannot be measured by cash alone. Buying an asset reduces cash but increases inventory; selling increases cash but reduces inventory.

For a fill of quantity \(q\) at price \(p\):

- market maker buys: `inventory += q`, `cash -= p * q`;
- market maker sells: `inventory -= q`, `cash += p * q`.

The mark-to-market PnL is:

\[
\text{PnL}_t = \text{cash}_t + \text{inventory}_t \times S_t
\]

Each event records `execution_pnl` from fills marked at the prevailing reference price and `inventory_pnl` from the price change. Inventory PnL equals the post-fill inventory multiplied by the reference-price change. The two components sum to the change in mark-to-market PnL for the event.

## Simulation flow

The simulator advances to the next order arrival at each step.

```mermaid
flowchart TD
    A[Initialize order book and agents] --> B[Market maker posts bid and ask]
    B --> C[Sample next noise-trader arrival]
    C --> D[Noise trader submits market order]
    D --> E[Order book produces fills]
    E --> F[Update cash and inventory]
    F --> G[Move the reference price and revalue inventory]
    G --> J[Cancel and refresh market-maker quotes]
    J --> H[Record quotes, inventory, and PnL]
    H --> I{Simulation finished?}
    I -- No --> C
    I -- Yes --> K[Return results for analysis]
```

The optional price process is an unbounded random walk in integer ticks. Each increment is independent of order flow and has the same magnitude per event.

## Architecture

The code separates exchange mechanics, agent behavior, orchestration, and analysis:

```text
market-making-sim/
├── README.md
├── pyproject.toml
├── requirements.txt
├── notebooks/
│   └── .gitkeep
├── results/
│   └── .gitkeep
├── src/
│   └── mmsim/
│       ├── __init__.py
│       ├── orderbook.py
│       ├── agents.py
│       ├── simulator.py
│       ├── analysis.py
│       ├── baseline.py
│       └── comparison.py
└── tests/
    ├── test_orderbook.py
    ├── test_agents.py
    ├── test_simulator.py
    └── test_analysis.py
```

### `src/mmsim/orderbook.py`

Contains the exchange layer:

- `Side` enum;
- `Order` and `Fill` data classes;
- `OrderBook` state;
- best bid, best ask, spread, mid, and depth queries;
- limit-order entry, market-order entry, matching, and cancellation.

### `src/mmsim/agents.py`

Contains trading agents:

- `NoiseTrader` for stochastic uninformed order flow;
- `FixedSpreadMarketMaker` for symmetric two-sided quoting and position accounting.

`InventorySkewMarketMaker` reuses the fixed-spread maker's quote placement and accounting while shifting its quote center based on inventory.

### `src/mmsim/simulator.py`

Contains the baseline event loop that coordinates time, agents, the order book, state recording, and reproducible simulation runs.

### `src/mmsim/analysis.py` and `src/mmsim/baseline.py`

Convert event history into analysis-ready tabular output, run the seeded baseline experiment, export CSV results, and render the inventory/PnL figure.

### `tests/`

Contains focused unit tests for matching rules and agent behavior. The project follows a test-driven workflow: write one failing behavioral test, implement the smallest correct change, then run the full suite.

### `notebooks/` and `results/`

`notebooks/` will contain research and parameter-sensitivity analysis. `results/` will contain generated figures or small report artifacts. Large raw data and generated caches are intentionally excluded from version control.

## Installation

### Requirements

- Python 3.12 or newer
- NumPy
- pandas
- Matplotlib
- pytest

### Recommended setup with `uv`

The project uses a local virtual environment. From the repository root:

```bash
uv venv --managed-python --python 3.12 .venv
uv pip install --python .venv/bin/python -r requirements.txt
source .venv/bin/activate
```

On Windows, activate the environment with the appropriate script under `.venv/Scripts/`.

### Standard `venv` alternative

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

## Running the tests

From the repository root with the environment activated:

```bash
pytest -q
```

The current suite contains 33 tests.

- best bid, best ask, spread, and mid;
- FIFO time priority at the same price;
- price priority across levels;
- partial fills;
- market orders sweeping multiple price levels;
- crossing and non-crossing limit orders;
- cancellation and empty-level removal;
- safe behavior on an empty book;
- aggressive selling into the highest bid.

Agent coverage includes:

- positive exponential inter-arrival times;
- valid random side and quantity;
- invalid-parameter rejection;
- seeded reproducibility;
- symmetric fixed-spread quotes;
- two-sided quote placement;
- cancellation and replacement of stale quotes;
- buy-side and sell-side cash and inventory accounting;
- mark-to-market PnL and multi-event simulation history;
- DataFrame conversion, CSV output, and plot generation;
- seeded price changes, quote updates, and per-event PnL attribution.

Before committing a milestone, run:

```bash
python -m py_compile src/mmsim/agents.py
pytest -q
git diff --check
git status --short
```

## Key design decisions

### Correctness before speed

The initial implementation uses readable Python data structures and direct tests. Once behavior is stable, profiling can identify whether a faster price index, specialized queue structure, NumPy vectorization, or a C++ matching core is justified.

### Explicit maker/taker information

Fills retain maker, taker, and aggressor information so that accounting and adverse-selection analysis do not have to infer trade direction later.

### Reproducible randomness

A fixed seed makes strategy comparisons meaningful. Two strategies can be evaluated against the same generated order flow instead of receiving unrelated lucky or unlucky samples.

### Small components with clear ownership

The order book matches orders but does not own strategy logic. Agents decide what to submit. The simulator coordinates events. Analysis code consumes recorded results. This separation keeps tests local and makes strategies easier to compare.

### Test-driven development

Each behavior is introduced through a small test. This is particularly valuable in a matching engine, where a minor mistake in priority, remaining quantity, or order deletion can silently corrupt all later research results.

## Roadmap

### Phase 1 — Market mechanics

- [x] Project structure and reproducible Python environment
- [x] Price-time-priority limit order book
- [x] Partial fills and multi-level matching
- [x] Cancellation
- [x] Seeded Poisson noise trader

### Phase 2 — Fixed-spread market maker

- [x] Symmetric quote calculation
- [x] Two-sided quote placement
- [x] Cancel-and-replace quote refresh
- [x] Complete buy-side and sell-side fill accounting
- [x] Mark-to-market PnL
- [x] Event-driven simulation loop
- [x] State and fill history
- [x] First inventory and PnL plots

### Phase 3 — Inventory-aware strategy

- [x] Seeded moving reference price and inventory PnL
- [x] Inventory-skewed bid and ask quotes
- [x] Side-by-side comparison with the fixed-spread baseline
- [x] Run a skew-strength sensitivity sweep

### Phase 4 — Adverse selection

- [ ] Informed trader with a noisy signal or knowledge of the next price move
- [ ] Post-trade markout measurement
- [ ] Spread capture versus adverse-selection decomposition
- [ ] Experiments across information strength and arrival intensity

### Phase 5 — Analysis and presentation

- [ ] PnL time series and decomposition
- [ ] Inventory distribution and exposure statistics
- [ ] Maximum drawdown and Sharpe ratio
- [ ] Fill rate and quoted-spread statistics
- [ ] Parameter sweeps for spread, size, arrival rate, volatility, and risk aversion
- [ ] Reproducible notebook or report with conclusions

### Optional extensions

- [ ] Replay Binance BTC/USDT level-2 data
- [ ] Add fees and maker rebates
- [ ] Model latency and queue position
- [ ] Add autocorrelated or self-exciting order flow
- [ ] Rewrite and benchmark the matching core in C++

## Questions the completed project should answer

The final experiments should make it possible to answer questions such as:

- How does widening the quoted spread change fill rate and PnL?
- When does higher order-arrival intensity help, and when does it simply create more inventory risk?
- How quickly does a fixed-spread strategy accumulate inventory under one-sided flow?
- How much does inventory skew reduce tail exposure, and what spread revenue does it sacrifice?
- How does an informed trader change short-horizon markouts after market-maker fills?
- Which strategy has better average PnL, drawdown, and risk-adjusted performance under the same random path?
- How sensitive are the results to volatility, order size, risk aversion, and simulation length?

## Limitations

The early versions of this project use a simplified market:

- order flow is initially independent and symmetric;
- price changes are independent of order flow and occur once per event;
- the market maker has no latency;
- quotes can be refreshed without fees or exchange throttles;
- no transaction costs or rebates are applied;
- all displayed quantity is visible;
- the strategy observes the state without delay;
- the model represents one asset and one venue.

## What this project demonstrates

From a trading perspective, the project is intended to demonstrate:

- understanding of maker/taker mechanics and execution priority;
- the relationship between spread capture and inventory risk;
- the difference between cash flow and mark-to-market PnL;
- why adverse selection matters even when a strategy trades at favorable quoted prices;
- how stochastic modeling, reproducibility, and parameter sensitivity support strategy evaluation.

From a software perspective, it demonstrates:

- modular Python design;
- explicit domain models for orders and fills;
- deterministic testing of stochastic components;
- test-driven implementation of a matching engine;
- a path from unit-tested mechanics to simulation and research output.

## Disclaimer

This repository is a personal simulation project. It is not financial advice or a claim of profitability.
