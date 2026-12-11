# Running record, phase 2: DE-LU day-ahead forecasting record, model v2

Evaluation window **2026-11-13 to 2027-02-28**, judged against the criteria frozen in [`PREREGISTRATION_PHASE2.md`](../../PREREGISTRATION_PHASE2.md) before the first v2 prediction. Computed by `python -m de_power_live.v2.final_report` from [`ledger.jsonl`](ledger.jsonl) alone.

**Provisional.** 80 window day(s) are not yet scored. The numbers below are the record so far, on the final report's own definitions; no verdict is final until the window closes.

## The record

- Calendar days in the window: **108**
- Scored: **19** days, 456 hours
- Missed: **9** (2026-11-21, 2026-11-22, 2026-11-23, 2026-11-24, 2026-11-25, 2026-12-02, 2026-12-03, 2026-12-04, 2026-12-11)
  - 2026-11-21: predict-v2 job failed in run 44716634213: de_power_live.v2.features.LeakageError: newest price is for 2026-11-19, but the seal day 2026-11-20 cleared yesterday and is the anchor of every forecast
  - 2026-11-22: predict-v2 job failed in run 44891900663: de_power_live.v2.features.LeakageError: newest price is for 2026-11-19, but the seal day 2026-11-21 cleared yesterday and is the anchor of every forecast
  - 2026-11-23: predict-v2 job failed in run 45009722842: de_power_live.v2.inputs.InputError: 48 hour(s) of day-ahead prices are missing in the last 30 days, first at 2026-11-19T23:00:00+00:00
  - 2026-11-24: predict-v2 job failed in run 45160154543: de_power_live.v2.inputs.InputError: 48 hour(s) of day-ahead prices are missing in the last 30 days, first at 2026-11-19T23:00:00+00:00
  - 2026-11-25: predict-v2 job failed in run 45395140758: de_power_live.v2.inputs.InputError: 48 hour(s) of day-ahead prices are missing in the last 30 days, first at 2026-11-19T23:00:00+00:00
  - 2026-12-02: predict-v2 job failed in run 46640865850: de_power_live.predict.SealError: auction for 2026-12-02 closed at 2026-12-01T11:00:00+00:00; it is now 2026-12-01T12:05:07.201745+00:00. Refusing to seal a forecast after gate closure.
  - 2026-12-03: No v2 forecast was published before gate closure, and the seal job recorded no miss at the time. Entered afterwards by the scoring job, which checks every due delivery day.
  - 2026-12-04: No v2 forecast was published before gate closure, and the seal job recorded no miss at the time. Entered afterwards by the scoring job, which checks every due delivery day.
  - 2026-12-11: predict-v2 job failed in run 48534313475: de_power_live.predict.SealError: auction for 2026-12-11 closed at 2026-12-10T11:00:00+00:00; it is now 2026-12-10T11:31:04.761832+00:00. Refusing to seal a forecast after gate closure.
- Seal margin before gate closure: minimum 74 min, median 260 min
- Model version(s): `v2` (source `942c4edc75b2`)
- Bootstrap: 10,000 draws, block = one power day, seed 20270303

## Verdicts

| Call | Criterion | Result | So far |
|---|---|---|---|
| **A** price level | MAE skill vs same hour yesterday > 0, 95% CI excluding 0 | +0.517 [+0.411, +0.623] | **PASS** |
| **B** spike hours | PR-AUC beats the hour-of-day baseline, CI excluding 0, at least 30 events | 0.315 vs 0.148, difference +0.167 [+0.002, +0.685] (30 events) | **PASS** |
| **C** intervals | 50% and 80% coverage within 5 points of nominal | 50%: 0.518, 80%: 0.827 | **PASS** |

## Call A: price level

| | MAE (EUR/MWh) | Skill of model | 95% CI |
|---|---|---|---|
| Model | 31.74 | | |
| Same hour yesterday (tested) | 65.67 | +0.517 | [+0.411, +0.623] |
| Same hour last week (reported) | 75.56 | +0.580 | [+0.327, +0.738] |

Model RMSE 55.03 EUR/MWh, bias +8.56 EUR/MWh (negative = forecast below outturn).

| Month | Days | Model MAE | Yesterday MAE | Skill |
|---|---|---|---|---|
| 2026-11 | 13 | 23.03 | 54.12 | +0.574 |
| 2026-12 | 6 | 50.60 | 90.70 | +0.442 |

Against v1 on the 18 days both sealed (descriptive, no verdict): v2's MAE is -25.53 EUR/MWh relative to v1's, 95% CI [-40.25, -7.98].

## Call B: spike hours

A spike hour is one whose price is above the 90th percentile of the hourly prices of the 28 delivery days before it. The baseline is how often that wall-clock hour was above the same threshold over the same days. Both were sealed with the forecast.

Brier score: model 0.0703, baseline 0.0611. Bootstrap draws without an event: 399.

| Forecast P(spike) | Hours | Mean forecast | Observed rate |
|---|---|---|---|
| 0.0-0.1 | 364 | 0.025 | 0.003 |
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
| 50% | 0.518 | [0.472, 0.563] | [0.414, 0.621] | 43.2 | yes |
| 80% | 0.827 | [0.789, 0.859] | [0.732, 0.910] | 101.2 | yes |

The verdict uses pooled point coverage. Coverage by month is a declared secondary result:

| Month | 50% | 80% |
|---|---|---|
| 2026-11 | 0.506 | 0.849 |
| 2026-12 | 0.542 | 0.778 |

| Band | Hours | Expected |
|---|---|---|
| < q0.1 | 45 | 46 |
| q0.1-q0.25 | 85 | 68 |
| q0.25-q0.5 | 116 | 114 |
| q0.5-q0.75 | 120 | 114 |
| q0.75-q0.9 | 56 | 68 |
| > q0.9 | 34 | 46 |

Mean pinball loss by quantile: 0.1: 10.30, 0.25: 14.33, 0.5: 15.70, 0.75: 12.89, 0.9: 8.46.

## What this does and does not show

All calls compare against naive baselines, not against what the market had already priced in. No tradeable edge and no P&L is claimed.
