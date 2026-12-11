# Trend Ensemble: Results

Protocol: `TREND_ENSEMBLE_PROTOCOL.md` (committed before the run).
Reproduce: `python scripts/trend_ensemble_research.py`. Data 2019-01-01 to 2026-12-09.

**Verdict: FAILED.**

| Window | Net return | Max drawdown | Sharpe |
|---|---:|---:|---:|
| 2020 | +25.4% | 5.1% | 2.43 |
| 2021 | +29.5% | 4.8% | 2.62 |
| 2022 | -5.6% | 5.7% | -1.46 |
| 2023 | +16.3% | 6.9% | 1.71 |
| 2024 | +21.3% | 8.2% | 1.74 |
| 2025 | -1.5% | 5.7% | -0.15 |
| 2026 | -3.0% | 6.3% | -0.49 |
| Context: 2020 to Mar 2025 | +109.1% | 11.5% | 1.59 |
| **Unseen: Apr 2025 onwards** | **-1.2%** | **10.3%** | **-0.06** |
| Holding BTC, unseen window | -38.9% | 65.4% | -0.43 |

The pass mark needed a positive return and a Sharpe of at least 0.5. Only the
drawdown condition was met.

The strategy limited losses far better than holding BTC, but did not make money
on data its authors had not seen. Earlier years are flattered by the choice of
coins that survived to today.

It is not wired into the app and does not justify using real money.
