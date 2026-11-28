# Running record, phase 2: DE-LU day-ahead forecasting record, model v2

Evaluation window **2026-11-13 to 2027-02-28**, judged against the criteria frozen in [`PREREGISTRATION_PHASE2.md`](../../PREREGISTRATION_PHASE2.md) before the first v2 prediction. Computed by `python -m de_power_live.v2.final_report` from [`ledger.jsonl`](ledger.jsonl) alone.

**Provisional.** 94 window day(s) are not yet scored. The numbers below are the record so far, on the final report's own definitions; no verdict is final until the window closes.

## The record

- Calendar days in the window: **108**
- Scored: **9** days, 216 hours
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
| **A** price level | MAE skill vs same hour yesterday > 0, 95% CI excluding 0 | +0.523 [+0.312, +0.662] | **PASS** |
| **B** spike hours | PR-AUC beats the hour-of-day baseline, CI excluding 0, at least 30 events | 0.304 vs 0.111, difference +0.193 [+0.092, +0.623] (9 events) | **UNDERPOWERED** |
| **C** intervals | 50% and 80% coverage within 5 points of nominal | 50%: 0.500, 80%: 0.833 | **PASS** |

## Call A: price level

| | MAE (EUR/MWh) | Skill of model | 95% CI |
|---|---|---|---|
| Model | 24.65 | | |
| Same hour yesterday (tested) | 51.70 | +0.523 | [+0.312, +0.662] |
| Same hour last week (reported) | 99.52 | +0.752 | [+0.635, +0.823] |

Model RMSE 31.34 EUR/MWh, bias +0.62 EUR/MWh (negative = forecast below outturn).

| Month | Days | Model MAE | Yesterday MAE | Skill |
|---|---|---|---|---|
| 2026-11 | 9 | 24.65 | 51.70 | +0.523 |

Against v1 on the 9 days both sealed (descriptive, no verdict): v2's MAE is -20.08 EUR/MWh relative to v1's, 95% CI [-30.54, -8.74].

## Call B: spike hours

A spike hour is one whose price is above the 90th percentile of the hourly prices of the 28 delivery days before it. The baseline is how often that wall-clock hour was above the same threshold over the same days. Both were sealed with the forecast.

Brier score: model 0.0365, baseline 0.0460. Bootstrap draws without an event: 3439.

| Forecast P(spike) | Hours | Mean forecast | Observed rate |
|---|---|---|---|
| 0.0-0.1 | 190 | 0.032 | 0.005 |
| 0.1-0.2 | 14 | 0.133 | 0.214 |
| 0.2-0.3 | 7 | 0.229 | 0.714 |
| 0.3-0.4 | 2 | 0.362 | 0.000 |
| 0.4-0.5 | 2 | 0.456 | 0.000 |
| 0.5-0.6 | 1 | 0.542 | 0.000 |

Phase 1's targets, reported without a verdict:

| Target | Events | PR-AUC model | PR-AUC climatology |
|---|---|---|---|
| < 0 EUR/MWh | 0 | n/a | n/a |
| < 10 EUR/MWh | 0 | n/a | n/a |

## Call C: interval calibration

| Interval | Coverage | Binomial 95% CI | Day-block 95% CI | Mean width | Within 5 points |
|---|---|---|---|---|---|
| 50% | 0.500 | [0.434, 0.566] | [0.412, 0.588] | 41.6 | yes |
| 80% | 0.833 | [0.778, 0.877] | [0.718, 0.935] | 102.8 | yes |

The verdict uses pooled point coverage. Coverage by month is a declared secondary result:

| Month | 50% | 80% |
|---|---|---|
| 2026-11 | 0.500 | 0.833 |

| Band | Hours | Expected |
|---|---|---|
| < q0.1 | 21 | 22 |
| q0.1-q0.25 | 43 | 32 |
| q0.25-q0.5 | 58 | 54 |
| q0.5-q0.75 | 50 | 54 |
| q0.75-q0.9 | 29 | 32 |
| > q0.9 | 15 | 22 |

Mean pinball loss by quantile: 0.1: 5.37, 0.25: 9.82, 0.5: 12.31, 0.75: 10.72, 0.9: 7.00.

## What this does and does not show

All calls compare against naive baselines, not against what the market had already priced in. No tradeable edge and no P&L is claimed.
