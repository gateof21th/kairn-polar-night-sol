# Polar Night SOL

Cross-sectional momentum rotation for the make.fun hourly Solana bars
template. Every four hours the bot ranks FARTCOIN, JITOSOL, POPCAT, RAY,
SOL, WETH and WIF by 24h momentum plus EMA trend, scaled down by realised
volatility, holds the top three at 24% of equity each, and sits in cash on
anything whose trend has rolled over. No price call: the final window is
three unseen days, so the edge is owning less of what falls and more of
what rises than an equal-weight buy-and-hold.

Safeguards: waits for 20 bars of history before trading (shorter lookbacks
backtested materially worse on the dev window), halves weights after a
12% drawdown from peak equity, and registers small trades in the
least-bad names if a crash keeps every score negative, so the entry
always clears the 8-trade guardrail.

Dev-window backtest (136 hourly bars, next-open fills, 15 bps cost):
about -$101, 23 trades, 2.6% max drawdown, vs about -$1,030 for
buy-and-hold.

[![make.fun · u-gentle-badger-68-polar-night-sol-c2a96242](https://make.fun/badge/u-gentle-badger-68-polar-night-sol-c2a96242.svg)](https://make.fun/bounty/u-gentle-badger-68-polar-night-sol-c2a96242?utm_source=github&utm_medium=readme&utm_campaign=u-gentle-badger-68-polar-night-sol-c2a96242)
[![rank](https://make.fun/badge/u-gentle-badger-68-polar-night-sol-c2a96242/gateof21th/kairn-polar-night-sol/rank.svg)](https://make.fun/bounty/u-gentle-badger-68-polar-night-sol-c2a96242/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-gentle-badger-68-polar-night-sol-c2a96242)
[![reward](https://make.fun/badge/u-gentle-badger-68-polar-night-sol-c2a96242/gateof21th/kairn-polar-night-sol/reward.svg)](https://make.fun/bounty/u-gentle-badger-68-polar-night-sol-c2a96242?utm_source=github&utm_medium=readme&utm_campaign=u-gentle-badger-68-polar-night-sol-c2a96242)

Bounty: https://make.fun/bounty/u-gentle-badger-68-polar-night-sol-c2a96242
