# Trailing Stop Checker

[![License: MIT](https://img.shields.io/badge/license-MIT-green)](LICENSE) [![Python 3](https://img.shields.io/badge/python-3-blue)](scripts/check.py) [![API key: not required](https://img.shields.io/badge/API%20key-not%20required-brightgreen)](reference/trailing-stop-rules.md)

Score a trailing-stop setup **before** placing it — trail width
vs daily volatility (ATR), profit locked in at the trigger,
giveback from peak, activation price, position share and
leverage — with a **SET / ADJUST FIRST / DO NOT SET** verdict.

Trailing stops fail quietly: a trail narrower than one normal
day's noise exits a healthy trend and pays fees for it, and a
trail so wide it hands back most of the peak profit before
firing. This checker catches that shape from a numbers-only
snapshot — it never places an order and never predicts a price.

## Quick start

```bash
python3 scripts/check.py examples/sample-set.json
python3 scripts/check.py examples/sample-adjust.json
python3 scripts/check.py examples/sample-do-not-set.json
```

Python 3 standard library only. No network, no API key, nothing to install.

## How it scores (0-100)

| Component | Points |
|---|---|
| Trail width vs volatility (ATR band, trail vs round-trip cost) | 30 |
| Locked profit & giveback (trigger vs breakeven, giveback share) | 25 |
| Activation & trigger sanity (activated, distance, take-profit) | 20 |
| Sizing & costs (portfolio share, leverage, review plan) | 25 |

**Hard blockers** force DO NOT SET (score capped at 20): trail
at or below zero, trail over 30%, current price already past
the trigger, trail narrower than round-trip fees + spread,
position over 50% of portfolio, leverage over 10x, or a peak
price on the wrong side of current price.

Verdicts: **SET** >= 80, **ADJUST FIRST** >= 50, otherwise
**DO NOT SET**. The report also states `trigger_price`,
`locked_pnl_pct_at_trigger`, `locked_pnl_usd_at_trigger`,
`giveback_pct_from_peak`, `giveback_usd_from_peak`,
`distance_to_trigger_pct`, `trail_in_atr_multiples`,
`round_trip_cost_pct`, and `portfolio_share_pct`.

See `reference/trailing-stop-rules.md` for the snapshot format
and `SKILL.md` for the agent workflow. Example snapshots and
their verified outputs live in `examples/`.

## License

MIT — see [LICENSE](LICENSE).
