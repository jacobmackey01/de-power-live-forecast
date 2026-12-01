# Running record, phase 2: DE-LU day-ahead forecasting record, model v2

Evaluation window **2026-11-13 to 2027-02-28**, judged against the criteria frozen in [`PREREGISTRATION_PHASE2.md`](../../PREREGISTRATION_PHASE2.md) before the first v2 prediction. Computed by `python -m de_power_live.v2.final_report` from [`ledger.jsonl`](ledger.jsonl) alone.

**Provisional.** 92 window day(s) are not yet scored. The numbers below are the record so far, on the final report's own definitions; no verdict is final until the window closes.

## The record

- Calendar days in the window: **108**
- Scored: **11** days, 264 hours
- Missed: **5** (2026-11-21, 2026-11-22, 2026-11-23, 2026-11-24, 2026-11-25)
  - 2026-11-21: predict-v2 job failed in run 44716634213: de_power_live.v2.features.LeakageError: newest price is for 2026-11-19, but the seal day 2026-11-20 cleared yesterday and is the anchor of every forecast
  - 2026-11-22: predict-v2 job failed in run 44891900663: de_power_live.v2.features.LeakageError: newest price is for 2026-11-19, but the seal day 2026-11-21 cleared yesterday and is the anchor of every forecast
  - 2026-11-23: predict-v2 job failed in run 45009722842: de_power_live.v2.inputs.InputError: 48 hour(s) of day-ahead prices are missing in the last 30 days, first at 2026-11-19T23:00:00+00:00
  - 2026-11-24: predict-v2 job failed in run 45160154543: de_power_live.v2.inputs.InputError: 48 hour(s) of day-ahead prices are missing in the last 30 days, first at 2026-11-19T23:00:00+00:00
  - 2026-11-25: predict-v2 job failed in run 45395140758: de_power_live.v2.inputs.InputError: 48 hour(s) of day-ahead prices are missing in the last 30 days, first at 2026-11-19T23:00:00+00:00
- Seal margin before gate closure: minimum 74 min, median 260 min
- Model version(s): `v2` (source `942c4edc75b2`)
- Bootstrap: 10,000 draws, block = one power day, seed 20270303

## Verdicts

| Call | Criterion | Result | So far |
|---|---|---|---|
| **A** price level | MAE skill vs same hour yesterday > 0, 95% CI excluding 0 | +0.553 [+0.380, +0.666] | **PASS** |
| **B** spike hours | PR-AUC beats the hour-of-day baseline, CI excluding 0, at least 30 events | 0.715 vs 0.187, difference +0.529 [+0.130, +0.800] (20 events) | **UNDERPOWERED** |
| **C** intervals | 50% and 80% coverage within 5 points of nominal | 50%: 0.485, 80%: 0.822 | **PASS** |

## Call A: price level

| | MAE (EUR/MWh) | Skill of model | 95% CI |
|---|---|---|---|
| Model | 24.64 | | |
| Same hour yesterday (tested) | 55.13 | +0.553 | [+0.380, +0.666] |
| Same hour last week (reported) | 91.08 | +0.730 | [+0.591, +0.809] |

Model RMSE 31.31 EUR/MWh, bias +1.72 EUR/MWh (negative = forecast below outturn).

| Month | Days | Model MAE | Yesterday MAE | Skill |
|---|---|---|---|---|
| 2026-11 | 11 | 24.64 | 55.13 | +0.553 |

Against v1 on the 10 days both sealed (descriptive, no verdict): v2's MAE is -25.42 EUR/MWh relative to v1's, 95% CI [-40.24, -11.99].

## Call B: spike hours

A spike hour is one whose price is above the 90th percentile of the hourly prices of the 28 delivery days before it. The baseline is how often that wall-clock hour was above the same threshold over the same days. Both were sealed with the forecast.

Brier score: model 0.0425, baseline 0.0672. Bootstrap draws without an event: 1080.

| Forecast P(spike) | Hours | Mean forecast | Observed rate |
|---|---|---|---|
| 0.0-0.1 | 224 | 0.029 | 0.004 |
| 0.1-0.2 | 15 | 0.135 | 0.200 |
| 0.2-0.3 | 10 | 0.228 | 0.700 |
| 0.3-0.4 | 5 | 0.363 | 0.400 |
| 0.4-0.5 | 3 | 0.468 | 0.333 |
| 0.5-0.6 | 3 | 0.543 | 0.667 |
| 0.6-0.7 | 3 | 0.636 | 1.000 |
| 0.8-0.9 | 1 | 0.821 | 1.000 |

Phase 1's targets, reported without a verdict:

| Target | Events | PR-AUC model | PR-AUC climatology |
|---|---|---|---|
| < 0 EUR/MWh | 0 | n/a | n/a |
| < 10 EUR/MWh | 0 | n/a | n/a |

## Call C: interval calibration

| Interval | Coverage | Binomial 95% CI | Day-block 95% CI | Mean width | Within 5 points |
|---|---|---|---|---|---|
| 50% | 0.485 | [0.425, 0.545] | [0.405, 0.568] | 40.5 | yes |
| 80% | 0.822 | [0.771, 0.863] | [0.720, 0.913] | 99.4 | yes |

The verdict uses pooled point coverage. Coverage by month is a declared secondary result:

| Month | 50% | 80% |
|---|---|---|
| 2026-11 | 0.485 | 0.822 |

| Band | Hours | Expected |
|---|---|---|
| < q0.1 | 29 | 26 |
| q0.1-q0.25 | 51 | 40 |
| q0.25-q0.5 | 62 | 66 |
| q0.5-q0.75 | 66 | 66 |
| q0.75-q0.9 | 38 | 40 |
| > q0.9 | 18 | 26 |

Mean pinball loss by quantile: 0.1: 5.41, 0.25: 10.03, 0.5: 12.40, 0.75: 10.45, 0.9: 6.74.

## What this does and does not show

All calls compare against naive baselines, not against what the market had already priced in. No tradeable edge and no P&L is claimed.
