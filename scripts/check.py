#!/usr/bin/env python3
"""Score a trailing-stop setup before placing it. Stdlib only, no network, no API key.

Usage: python3 scripts/check.py examples/sample-set.json
Input: one JSON snapshot (see reference/trailing-stop-rules.md).
Output: JSON report with score 0-100 and a SET / ADJUST FIRST / DO NOT SET verdict.
"""
import json, sys

FORBIDDEN = ("seed", "private_key", "api_key", "api_secret", "password", "mnemonic")

def num(d, k, default=0.0):
    v = d.get(k, default)
    return float(v) if isinstance(v, (int, float)) and not isinstance(v, bool) else default

def main():
    if len(sys.argv) != 2:
        print(json.dumps({"error": "usage: check.py <snapshot.json>"})); return 2
    with open(sys.argv[1]) as f:
        s = json.load(f)
    for k in s:
        if any(bad in k.lower() for bad in FORBIDDEN):
            print(json.dumps({"error": f"refusing credential-shaped field: {k}"})); return 2

    side = str(s.get("side", "long")).lower()
    if side not in ("long", "short"):
        print(json.dumps({"error": "side must be long or short"})); return 2
    entry = num(s, "entry_price"); current = num(s, "current_price")
    peak = num(s, "peak_price", current); trail = num(s, "trailing_pct")
    activation = num(s, "activation_price"); atr = num(s, "atr_pct")
    position = num(s, "position_usd"); portfolio = num(s, "portfolio_usd")
    leverage = num(s, "leverage", 1); fee = num(s, "fee_pct_per_trade"); spread = num(s, "spread_pct")
    has_tp = bool(s.get("has_take_profit", False))
    review = bool(s.get("has_review_plan", False))

    notes, blockers = [], []
    if entry <= 0 or current <= 0 or peak <= 0:
        blockers.append("entry/current/peak price must be positive")
    sign = 1 if side == "long" else -1
    trigger = peak * (1 - sign * trail / 100) if peak > 0 else 0
    # profit % (signed in the trade's favour)
    def pnl_pct(price): return sign * (price - entry) / entry * 100 if entry > 0 else 0
    unrealized = pnl_pct(current); locked = pnl_pct(trigger); peak_pnl = pnl_pct(peak)
    distance_to_trigger = sign * (current - trigger) / current * 100 if current > 0 else 0
    giveback_pct = peak_pnl - locked
    giveback_usd = position * giveback_pct / 100
    locked_usd = position * locked / 100
    trail_atr = trail / atr if atr > 0 else 0
    share = position / portfolio * 100 if portfolio > 0 else 100
    round_trip = 2 * fee + spread
    activated = activation <= 0 or sign * (current - activation) >= 0
    crossed = activated and distance_to_trigger <= 0 and trail > 0

    # --- hard blockers ---
    if trail <= 0: blockers.append("trailing_pct must be above zero")
    if trail > 30: blockers.append("trailing_pct over 30% is not a stop, it is a hope")
    if crossed: blockers.append("current price is already past the trigger — this stop should have fired; exit or re-plan, do not re-arm it here")
    if 0 < trail <= round_trip: blockers.append("trail is narrower than round-trip fees + spread — noise exits and pays for the privilege")
    if share > 50: blockers.append("position is over 50% of the portfolio")
    if leverage > 10: blockers.append("leverage over 10x — a normal wick through the trail can liquidate first")
    if sign * (peak - current) < 0: blockers.append("peak_price is on the wrong side of current price for this side")
    if activation > 0 and sign * (activation - peak) > 0 and not activated:
        pass  # activation above peak is normal pre-activation, scored below

    # --- component 1: trail width vs volatility (30) ---
    c1 = 0
    if atr > 0:
        if 1.0 <= trail_atr <= 2.5: c1 += 18
        elif 0.6 <= trail_atr < 1.0 or 2.5 < trail_atr <= 4.0:
            c1 += 10; notes.append("trail is tight vs daily volatility — expect noise exits" if trail_atr < 1 else "trail is wide vs daily volatility — large giveback before it fires")
        else:
            c1 += 3; notes.append("trail width is badly mismatched to daily volatility")
    else:
        notes.append("no atr_pct supplied — trail width cannot be judged against volatility")
    if trail >= 3 * round_trip and trail > 0: c1 += 12
    elif trail > round_trip: c1 += 6; notes.append("trail is under 3x round-trip cost — fees eat a real share of the exit")
    # --- component 2: locked profit & giveback (25) ---
    c2 = 0
    if locked >= 5: c2 += 15
    elif locked >= 0: c2 += 10
    elif locked >= -2: c2 += 4; notes.append("trigger sits below breakeven — this trail still locks in a loss")
    else: notes.append("trigger locks in a loss over 2% — it is a delayed stop-loss, not profit protection")
    if peak_pnl > 0 and giveback_pct <= 0.4 * peak_pnl: c2 += 10
    elif peak_pnl > 0 and giveback_pct <= 0.7 * peak_pnl:
        c2 += 5; notes.append("giveback from peak is over 40% of peak profit")
    elif peak_pnl > 0:
        notes.append("giveback from peak eats most of the peak profit")
    else:
        notes.append("trade has not been in profit yet — a trailing stop has nothing to protect")
    # --- component 3: activation & trigger sanity (20) ---
    c3 = 0
    if activated: c3 += 8
    else:
        gap = abs(activation - current) / current * 100 if current > 0 else 0
        if gap <= 5: c3 += 4; notes.append("trailing stop not yet activated — it does nothing until activation price")
        else: notes.append("activation price is far from current price — protection may never switch on")
    if distance_to_trigger >= atr and atr > 0: c3 += 7
    elif distance_to_trigger > 0:
        c3 += 3; notes.append("current price is within one daily move of the trigger — exit is likely soon")
    if has_tp: c3 += 5
    else: notes.append("no take-profit alongside — the trail is the only exit plan")
    # --- component 4: sizing & costs (25) ---
    c4 = 0
    if share <= 10: c4 += 10
    elif share <= 25: c4 += 7
    elif share <= 50: c4 += 3; notes.append("position is a large share of the portfolio")
    if leverage <= 2: c4 += 8
    elif leverage <= 5: c4 += 4; notes.append("leverage above 2x magnifies the giveback in account terms")
    elif leverage <= 10: notes.append("high leverage — check liquidation sits beyond the trigger")
    if review: c4 += 7
    else: notes.append("no review plan — re-check the trail when volatility regime changes")

    score = c1 + c2 + c3 + c4
    if blockers: score = min(score, 20)
    verdict = "SET" if score >= 80 and not blockers else ("ADJUST FIRST" if score >= 50 and not blockers else "DO NOT SET")
    report = {
        "pair": s.get("pair", ""), "side": side, "score": score, "verdict": verdict,
        "components": {"trail_vs_volatility": c1, "locked_profit_and_giveback": c2,
                       "activation_and_trigger": c3, "sizing_and_costs": c4},
        "trigger_price": round(trigger, 6), "activated": activated,
        "unrealized_pnl_pct": round(unrealized, 4), "peak_pnl_pct": round(peak_pnl, 4),
        "locked_pnl_pct_at_trigger": round(locked, 4), "locked_pnl_usd_at_trigger": round(locked_usd, 2),
        "giveback_pct_from_peak": round(giveback_pct, 4), "giveback_usd_from_peak": round(giveback_usd, 2),
        "distance_to_trigger_pct": round(distance_to_trigger, 4),
        "trail_in_atr_multiples": round(trail_atr, 4), "round_trip_cost_pct": round(round_trip, 4),
        "portfolio_share_pct": round(share, 4),
        "hard_blockers": blockers, "notes": notes,
    }
    print(json.dumps(report, indent=2, sort_keys=True))
    return 0

if __name__ == "__main__":
    sys.exit(main())
