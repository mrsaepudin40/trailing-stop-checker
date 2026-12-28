---
name: trailing-stop-checker
description: Score a trailing-stop setup before placing it — trail width vs daily volatility (ATR), profit locked in at the trigger, giveback from peak, activation price, position share and leverage — with a SET, ADJUST FIRST, or DO NOT SET verdict. No network, no API key.
summary: Check whether a trailing stop actually protects profit, or just guarantees a noise exit after fees.
version: 1.0.0
tags: [trading, trailing-stop, crypto, risk, exit, agent-tools]
keywords: [trailing stop, ATR, giveback, locked profit, activation price, exit plan]
use_cases:
  - Vet a trailing stop before arming it on a winning position
  - Pick a trail width that survives normal daily noise
  - Audit a running trail whose trigger now locks in a loss
  - Compare two trail widths on locked profit vs giveback
docs_url: https://github.com/mrsaepudin40/trailing-stop-checker
---

# Trailing Stop Checker

Score a trailing-stop setup **before** placing it: trail width
measured in daily moves (ATR), profit still locked in if price
runs straight to the trigger, giveback surrendered from the
peak, activation state, position share, and leverage — scored
0 to 100, verdict **SET**, **ADJUST FIRST**, or **DO NOT SET**.

Trailing stops fail two quiet ways: a trail narrower than one
normal day's noise exits a healthy trend and pays fees for it,
and a trail so wide it hands back most of the peak profit
before firing. Both look like "protection" on the order ticket.
This checker catches that shape from a numbers-only snapshot.

## What this skill does NOT do

It never asks for keys, seed phrases, or exchange logins — the
snapshot carries setup numbers only, and the checker refuses
credential-shaped fields. It never places, modifies, or cancels
an order; the user does that at their venue. It does not predict
prices: a high score means the geometry protects profit after
costs, not that the trend continues. Any hard blocker means
DO NOT SET, whatever the score says.

## Requirements

Python 3, terminal, read/write access. No network, no API
key, nothing to install. `scripts/check.py` is standard
library only.

## Workflow

### 1. Build the snapshot from the real position
Read the venue's actual fee schedule and the pair's daily ATR,
then build one JSON object per `reference/trailing-stop-rules.md`:
`pair`, `side` (`long` / `short`), `entry_price`, `current_price`,
`peak_price`, `trailing_pct`, `activation_price`, `atr_pct`,
`position_usd`, `portfolio_usd`, `leverage`, `fee_pct_per_trade`,
`spread_pct`, `has_take_profit`, and `has_review_plan`.

### 2. Run the checker
`python3 scripts/check.py examples/sample-set.json`

### 3. Act on the verdict
SET: arm it as written, keep the review plan. ADJUST FIRST:
apply the notes (widen the trail toward 1–2.5 ATR, move
activation closer, add a take-profit, cut size) and re-score.
DO NOT SET: fix the hard blockers — a trigger price has already
passed, or a trail narrower than fees, cannot be tweaked into
protection.

## Examples
`examples/sample-set.json`, `sample-adjust.json`, and
`sample-do-not-set.json`, each with its verified
`sample-report-*.json` output.
