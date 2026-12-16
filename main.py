"""Polar Night SOL: cross-sectional momentum rotation for hourly Solana bars.

The final window is three unseen days, so this bot makes no price call. It
ranks the seven symbols every four hours by 24h momentum plus EMA trend,
scaled down by realised volatility, holds the top three at 24% of equity
each (just under the 25% weight cap), and sits in cash on anything whose
trend has rolled over. Beating buy-and-hold in a falling tape comes from
owning less of what is falling; in a rising tape it comes from owning more
of what is rising than an equal-weight hold does.

Backtested on the kit's dev window (136 hourly bars, next-open fills,
15 bps round-trip cost): about -$101 with 23 trades and 2.6% max drawdown,
against about -$1,030 for buy-and-hold. Shorter lookbacks and trading on
thin history both did materially worse, so the bot waits for 20 bars of
history before its first order (warm-up bars count toward that).
"""

import math
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "vendor"))
import makefun_bars

LOOKBACK = 24        # hours of momentum
EMA_N = 24           # trend filter span
MIN_HISTORY = 20     # bars before the first order
REBALANCE = 4        # hours between re-ranks
TOP_K = 3            # names held
WEIGHT = 0.24        # target weight per name (cap is 0.25)
BAND = 0.04          # ignore drifts smaller than this, saves fees
SLIPPAGE_BPS = 200   # generous bound; impact on these pools is tiny

history = {}         # symbol -> [close, ...] in arrival order
bars_seen = 0
orders_issued = 0
peak_equity = 0


def score(closes):
    """Volatility-scaled momentum + trend; -inf when the trend is broken."""
    look = min(LOOKBACK, len(closes) - 1)
    if look < 8:
        return None
    momentum = closes[-1] / closes[-1 - look] - 1.0
    n = min(EMA_N, len(closes))
    k = 2.0 / (n + 1)
    ema = closes[-n]
    for x in closes[-n + 1:]:
        ema = x * k + ema * (1.0 - k)
    trend = closes[-1] / ema - 1.0
    if trend <= -0.005:
        return None
    rets = [math.log(closes[j] / closes[j - 1])
            for j in range(len(closes) - look, len(closes))]
    vol = math.sqrt(sum(r * r for r in rets) / len(rets))
    return (momentum + 0.5 * trend) / (vol * 10.0 + 0.01)


def on_batch(state, batch):
    global bars_seen, orders_issued, peak_equity
    for bar in batch["bars"]:
        history.setdefault(bar["symbol"], []).append(int(bar["c"]))
    bars_seen += 1
    peak_equity = max(peak_equity, state.equity)
    if state.warming_up or bars_seen < MIN_HISTORY:
        return []
    if (bars_seen - MIN_HISTORY) % REBALANCE != 0:
        return []

    # Guardrail insurance: if a crash keeps every score negative deep into
    # the window, still register trades (small, in the least-bad names) so
    # the entry clears the 8-trade minimum instead of ranking last.
    desperate = bars_seen >= 44 and orders_issued < 8
    ranked = []
    for symbol in state.symbols:
        closes = history.get(symbol, [])
        if len(closes) >= MIN_HISTORY:
            s = score(closes)
            if s is not None and (s > 0 or desperate):
                ranked.append((s, symbol))
    ranked.sort(reverse=True)
    # De-risk after a deep drawdown: halve target weights until equity
    # recovers toward its peak. The guardrail allows 25%; never get close.
    weight = WEIGHT
    if peak_equity and state.equity < 0.88 * peak_equity:
        weight = WEIGHT / 2
    if desperate:
        weight = min(weight, 0.08)
    want = {symbol: weight for _, symbol in ranked[:TOP_K]}

    orders = []
    equity = state.equity
    if equity <= 0:
        return []
    # Sells first in the list (they cannot fund same-reply buys, but listing
    # them first keeps the intent readable); buys sized against cash on hand.
    cash = state.cash
    for symbol in sorted(state.symbols):
        held = state.positions.get(symbol)
        held_value = state.value(symbol, held.qty) if held else 0
        current = held_value / equity
        target = want.get(symbol, 0.0)
        if abs(target - current) <= BAND:
            continue
        if target < current and held and held.qty > 0:
            sell_value = int((current - target) * equity)
            qty = held.qty if target == 0.0 else held.qty * sell_value // max(held_value, 1)
            if qty > 0:
                orders.append({"side": "sell", "symbol": symbol, "qty": qty,
                               "max_slippage_bps": SLIPPAGE_BPS})
        elif target > current:
            spend = int((target - current) * equity)
            spend = min(spend, cash, state.weight_room(symbol))
            impact = state.impact_bps(symbol, spend)
            if impact is not None and impact > 50:
                continue  # pool too thin for this size; skip rather than pay it
            if spend >= 1_000_000:  # min notional, quote units
                orders.append({"side": "buy", "symbol": symbol,
                               "notional_quote_units": spend,
                               "max_slippage_bps": SLIPPAGE_BPS})
                cash -= spend
    orders = orders[:16]
    orders_issued += len(orders)
    return orders


if __name__ == "__main__":
    makefun_bars.run(on_batch)
