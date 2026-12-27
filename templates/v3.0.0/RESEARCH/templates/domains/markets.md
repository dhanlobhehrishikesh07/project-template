# Domain annex: market research (`new-study ... --domain markets`)

A backtest is not proof of future profit. Research only: not financial advice, and no real orders from this project without a separate, explicit decision.

## 1. Data integrity (record in STUDY.md before any run)
- Source, licence, download date and file hash, in `DATA/README.md`.
- Point in time: each value used only after it was actually published (results, revisions, index changes).
- Survivorship: include delisted and removed companies, or state that they are missing and cap confidence at low.
- Corporate actions: how splits, bonuses and dividends are adjusted. Time zone, holidays, missing days, outliers.

## 2. Pre-registration (written before looking at results)
Question, universe, period, signal definition, benchmark, metric, pass and fail values, and the train / validation / holdout dates.
The holdout is used once. If it is looked at again, it is no longer a holdout.

## 3. Traps and controls
- Look-ahead: shift signals so a decision uses only earlier data; test by corrupting future rows and checking past signals do not change.
- Many trials: log every variant tried in `trials.csv`; the best of many is expected to look good by chance.
- Leakage: split by time, never by random shuffle; leave a gap when labels overlap.
- Costs: brokerage, taxes, spread, slippage and liquidity limits. Take current rates from official sources and date them.
- Controls: buy-and-hold, equal weight, random signals with the same turnover.

## 4. Report
Returns after costs, volatility, maximum drawdown, turnover, number of trades, results per year and market regime, sensitivity to parameters,
and an uncertainty interval. Then walk-forward testing, then paper trading, before any claim about live use.
