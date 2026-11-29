# Running record, phase 2: DE-LU day-ahead forecasting record, model v2

Evaluation window **2026-11-13 to 2027-02-28**, judged against the criteria frozen in [`PREREGISTRATION_PHASE2.md`](../../PREREGISTRATION_PHASE2.md) before the first v2 prediction. Computed by `python -m de_power_live.v2.final_report` from [`ledger.jsonl`](ledger.jsonl) alone.

**Provisional.** 93 window day(s) are not yet scored. The numbers below are the record so far, on the final report's own definitions; no verdict is final until the window closes.

## The record

- Calendar days in the window: **108**
- Scored: **10** days, 240 hours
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
| **A** price level | MAE skill vs same hour yesterday > 0, 95% CI excluding 0 | +0.517 [+0.322, +0.649] | **PASS** |
| **B** spike hours | PR-AUC beats the hour-of-day baseline, CI excluding 0, at least 30 events | 0.715 vs 0.206, difference +0.509 [+0.121, +0.789] (20 events) | **UNDERPOWERED** |
| **C** intervals | 50% and 80% coverage within 5 points of nominal | 50%: 0.504, 80%: 0.838 | **PASS** |

## Call A: price level

| | MAE (EUR/MWh) | Skill of model | 95% CI |
|---|---|---|---|
| Model | 23.96 | | |
| Same hour yesterday (tested) | 49.64 | +0.517 | [+0.322, +0.649] |
| Same hour last week (reported) | 98.30 | +0.756 | [+0.651, +0.822] |

Model RMSE 30.71 EUR/MWh, bias -0.89 EUR/MWh (negative = forecast below outturn).

| Month | Days | Model MAE | Yesterday MAE | Skill |
|---|---|---|---|---|
| 2026-11 | 10 | 23.96 | 49.64 | +0.517 |

Against v1 on the 10 days both sealed (descriptive, no verdict): v2's MAE is -25.42 EUR/MWh relative to v1's, 95% CI [-40.24, -11.99].

## Call B: spike hours

A spike hour is one whose price is above the 90th percentile of the hourly prices of the 28 delivery days before it. The baseline is how often that wall-clock hour was above the same threshold over the same days. Both were sealed with the forecast.

Brier score: model 0.0467, baseline 0.0719. Bootstrap draws without an event: 1055.

| Forecast P(spike) | Hours | Mean forecast | Observed rate |
|---|---|---|---|
| 0.0-0.1 | 200 | 0.031 | 0.005 |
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
| 50% | 0.504 | [0.441, 0.567] | [0.425, 0.588] | 41.0 | yes |
| 80% | 0.838 | [0.786, 0.879] | [0.729, 0.929] | 101.1 | yes |

The verdict uses pooled point coverage. Coverage by month is a declared secondary result:

| Month | 50% | 80% |
|---|---|---|
| 2026-11 | 0.504 | 0.838 |

| Band | Hours | Expected |
|---|---|---|
| < q0.1 | 21 | 24 |
| q0.1-q0.25 | 43 | 36 |
| q0.25-q0.5 | 60 | 60 |
| q0.5-q0.75 | 61 | 60 |
| q0.75-q0.9 | 37 | 36 |
| > q0.9 | 18 | 24 |

Mean pinball loss by quantile: 0.1: 5.46, 0.25: 9.74, 0.5: 12.15, 0.75: 10.41, 0.9: 6.72.

## What this does and does not show

All calls compare against naive baselines, not against what the market had already priced in. No tradeable edge and no P&L is claimed.
