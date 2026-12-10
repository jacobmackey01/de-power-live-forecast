# Running record, phase 2: DE-LU day-ahead forecasting record, model v2

Evaluation window **2026-11-13 to 2027-02-28**, judged against the criteria frozen in [`PREREGISTRATION_PHASE2.md`](../../PREREGISTRATION_PHASE2.md) before the first v2 prediction. Computed by `python -m de_power_live.v2.final_report` from [`ledger.jsonl`](ledger.jsonl) alone.

**Provisional.** 82 window day(s) are not yet scored. The numbers below are the record so far, on the final report's own definitions; no verdict is final until the window closes.

## The record

- Calendar days in the window: **108**
- Scored: **18** days, 432 hours
- Missed: **8** (2026-11-21, 2026-11-22, 2026-11-23, 2026-11-24, 2026-11-25, 2026-12-02, 2026-12-03, 2026-12-04)
  - 2026-11-21: predict-v2 job failed in run 44716634213: de_power_live.v2.features.LeakageError: newest price is for 2026-11-19, but the seal day 2026-11-20 cleared yesterday and is the anchor of every forecast
  - 2026-11-22: predict-v2 job failed in run 44891900663: de_power_live.v2.features.LeakageError: newest price is for 2026-11-19, but the seal day 2026-11-21 cleared yesterday and is the anchor of every forecast
  - 2026-11-23: predict-v2 job failed in run 45009722842: de_power_live.v2.inputs.InputError: 48 hour(s) of day-ahead prices are missing in the last 30 days, first at 2026-11-19T23:00:00+00:00
  - 2026-11-24: predict-v2 job failed in run 45160154543: de_power_live.v2.inputs.InputError: 48 hour(s) of day-ahead prices are missing in the last 30 days, first at 2026-11-19T23:00:00+00:00
  - 2026-11-25: predict-v2 job failed in run 45395140758: de_power_live.v2.inputs.InputError: 48 hour(s) of day-ahead prices are missing in the last 30 days, first at 2026-11-19T23:00:00+00:00
  - 2026-12-02: predict-v2 job failed in run 46640865850: de_power_live.predict.SealError: auction for 2026-12-02 closed at 2026-12-01T11:00:00+00:00; it is now 2026-12-01T12:05:07.201745+00:00. Refusing to seal a forecast after gate closure.
  - 2026-12-03: No v2 forecast was published before gate closure, and the seal job recorded no miss at the time. Entered afterwards by the scoring job, which checks every due delivery day.
  - 2026-12-04: No v2 forecast was published before gate closure, and the seal job recorded no miss at the time. Entered afterwards by the scoring job, which checks every due delivery day.
- Seal margin before gate closure: minimum 74 min, median 260 min
- Model version(s): `v2` (source `942c4edc75b2`)
- Bootstrap: 10,000 draws, block = one power day, seed 20270303

## Verdicts

| Call | Criterion | Result | So far |
|---|---|---|---|
| **A** price level | MAE skill vs same hour yesterday > 0, 95% CI excluding 0 | +0.527 [+0.415, +0.638] | **PASS** |
| **B** spike hours | PR-AUC beats the hour-of-day baseline, CI excluding 0, at least 30 events | 0.315 vs 0.154, difference +0.161 [-0.000, +0.678] (30 events) | **NULL** |
| **C** intervals | 50% and 80% coverage within 5 points of nominal | 50%: 0.532, 80%: 0.840 | **PASS** |

## Call A: price level

| | MAE (EUR/MWh) | Skill of model | 95% CI |
|---|---|---|---|
| Model | 30.94 | | |
| Same hour yesterday (tested) | 65.40 | +0.527 | [+0.415, +0.638] |
| Same hour last week (reported) | 77.30 | +0.600 | [+0.339, +0.755] |

Model RMSE 55.33 EUR/MWh, bias +9.68 EUR/MWh (negative = forecast below outturn).

| Month | Days | Model MAE | Yesterday MAE | Skill |
|---|---|---|---|---|
| 2026-11 | 13 | 23.03 | 54.12 | +0.574 |
| 2026-12 | 5 | 51.51 | 94.72 | +0.456 |

Against v1 on the 17 days both sealed (descriptive, no verdict): v2's MAE is -26.27 EUR/MWh relative to v1's, 95% CI [-41.79, -7.69].

## Call B: spike hours

A spike hour is one whose price is above the 90th percentile of the hourly prices of the 28 delivery days before it. The baseline is how often that wall-clock hour was above the same threshold over the same days. Both were sealed with the forecast.

Brier score: model 0.0742, baseline 0.0635. Bootstrap draws without an event: 364.

| Forecast P(spike) | Hours | Mean forecast | Observed rate |
|---|---|---|---|
| 0.0-0.1 | 340 | 0.026 | 0.003 |
| 0.1-0.2 | 27 | 0.135 | 0.148 |
| 0.2-0.3 | 14 | 0.236 | 0.500 |
| 0.3-0.4 | 8 | 0.354 | 0.250 |
| 0.4-0.5 | 7 | 0.454 | 0.429 |
| 0.5-0.6 | 10 | 0.531 | 0.400 |
| 0.6-0.7 | 8 | 0.640 | 1.000 |
| 0.7-0.8 | 2 | 0.744 | 0.000 |
| 0.8-0.9 | 2 | 0.828 | 0.500 |
| 0.9-1.0 | 14 | 0.997 | 0.000 |

Phase 1's targets, reported without a verdict:

| Target | Events | PR-AUC model | PR-AUC climatology |
|---|---|---|---|
| < 0 EUR/MWh | 0 | n/a | n/a |
| < 10 EUR/MWh | 0 | n/a | n/a |

## Call C: interval calibration

| Interval | Coverage | Binomial 95% CI | Day-block 95% CI | Mean width | Within 5 points |
|---|---|---|---|---|---|
| 50% | 0.532 | [0.485, 0.579] | [0.428, 0.634] | 42.6 | yes |
| 80% | 0.840 | [0.803, 0.872] | [0.743, 0.921] | 100.2 | yes |

The verdict uses pooled point coverage. Coverage by month is a declared secondary result:

| Month | 50% | 80% |
|---|---|---|
| 2026-11 | 0.506 | 0.849 |
| 2026-12 | 0.600 | 0.817 |

| Band | Hours | Expected |
|---|---|---|
| < q0.1 | 45 | 43 |
| q0.1-q0.25 | 80 | 65 |
| q0.25-q0.5 | 111 | 108 |
| q0.5-q0.75 | 119 | 108 |
| q0.75-q0.9 | 53 | 65 |
| > q0.9 | 24 | 43 |

Mean pinball loss by quantile: 0.1: 10.38, 0.25: 14.28, 0.5: 15.27, 0.75: 12.36, 0.9: 8.32.

## What this does and does not show

All calls compare against naive baselines, not against what the market had already priced in. No tradeable edge and no P&L is claimed.
