# Trailing Stop Rules

No network, no API key. The snapshot carries setup numbers only;
the checker refuses credential-shaped fields (`seed`, `private_key`,
`api_key`, `api_secret`, `password`, `mnemonic`).

## Snapshot fields

| Field | Meaning |
|---|---|
| `pair` | e.g. `BTC/USDT` |
| `side` | `long` or `short` |
| `entry_price` | average entry price |
| `current_price` | price now |
| `peak_price` | best price since entry (highest for long, lowest for short) |
| `trailing_pct` | trail distance in percent from the peak |
| `activation_price` | price where trailing switches on; `0` if already active / none |
| `atr_pct` | typical daily move (ATR) as percent of price |
| `position_usd` | position notional in USD |
| `portfolio_usd` | total portfolio in USD |
| `leverage` | `1` for spot |
| `fee_pct_per_trade` | venue fee percent per trade |
| `spread_pct` | typical spread percent |
| `has_take_profit` | a take-profit order also exists |
| `has_review_plan` | scheduled re-check of the trail |

## Derived figures

- `trigger_price` = peak moved against the trade by `trailing_pct`.
- `locked_pnl_pct_at_trigger` = profit still kept if price falls
  (long) / rises (short) straight to the trigger.
- `giveback_*_from_peak` = peak profit surrendered before exit.
- `trail_in_atr_multiples` = `trailing_pct / atr_pct`; roughly
  1.0–2.5 daily moves is the sane band for most swing trails.
- `distance_to_trigger_pct` = how far current price sits from firing.

## Scoring (0–100)

| Component | Points |
|---|---|
| Trail width vs volatility (ATR band, trail vs round-trip cost) | 30 |
| Locked profit & giveback (trigger vs breakeven, giveback share) | 25 |
| Activation & trigger sanity (activated, distance, take-profit) | 20 |
| Sizing & costs (portfolio share, leverage, review plan) | 25 |

## Hard blockers (force DO NOT SET, score capped at 20)

Trail at or below zero, trail over 30%, current price already past
the trigger, trail narrower than round-trip fees + spread, position
over 50% of portfolio, leverage over 10x, or `peak_price` on the
wrong side of current price.

Verdicts: **SET** >= 80, **ADJUST FIRST** >= 50, otherwise
**DO NOT SET**. A high score means the geometry protects profit
after costs — it never predicts that price will keep trending.
