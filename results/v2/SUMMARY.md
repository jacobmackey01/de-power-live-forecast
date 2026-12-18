# Running record, phase 2: DE-LU day-ahead forecasting record, model v2

Evaluation window **2026-11-13 to 2027-02-28**, judged against the criteria frozen in [`PREREGISTRATION_PHASE2.md`](../../PREREGISTRATION_PHASE2.md) before the first v2 prediction. Computed by `python -m de_power_live.v2.final_report` from [`ledger.jsonl`](ledger.jsonl) alone.

**Provisional.** 74 window day(s) are not yet scored. The numbers below are the record so far, on the final report's own definitions; no verdict is final until the window closes.

## The record

- Calendar days in the window: **108**
- Scored: **23** days, 552 hours
- Missed: **11** (2026-11-21, 2026-11-22, 2026-11-23, 2026-11-24, 2026-11-25, 2026-12-02, 2026-12-03, 2026-12-04, 2026-12-11, 2026-12-12, 2026-12-13)
  - 2026-11-21: predict-v2 job failed in run 44716634213: de_power_live.v2.features.LeakageError: newest price is for 2026-11-19, but the seal day 2026-11-20 cleared yesterday and is the anchor of every forecast
  - 2026-11-22: predict-v2 job failed in run 44891900663: de_power_live.v2.features.LeakageError: newest price is for 2026-11-19, but the seal day 2026-11-21 cleared yesterday and is the anchor of every forecast
  - 2026-11-23: predict-v2 job failed in run 45009722842: de_power_live.v2.inputs.InputError: 48 hour(s) of day-ahead prices are missing in the last 30 days, first at 2026-11-19T23:00:00+00:00
  - 2026-11-24: predict-v2 job failed in run 45160154543: de_power_live.v2.inputs.InputError: 48 hour(s) of day-ahead prices are missing in the last 30 days, first at 2026-11-19T23:00:00+00:00
  - 2026-11-25: predict-v2 job failed in run 45395140758: de_power_live.v2.inputs.InputError: 48 hour(s) of day-ahead prices are missing in the last 30 days, first at 2026-11-19T23:00:00+00:00
  - 2026-12-02: predict-v2 job failed in run 46640865850: de_power_live.predict.SealError: auction for 2026-12-02 closed at 2026-12-01T11:00:00+00:00; it is now 2026-12-01T12:05:07.201745+00:00. Refusing to seal a forecast after gate closure.
  - 2026-12-03: No v2 forecast was published before gate closure, and the seal job recorded no miss at the time. Entered afterwards by the scoring job, which checks every due delivery day.
  - 2026-12-04: No v2 forecast was published before gate closure, and the seal job recorded no miss at the time. Entered afterwards by the scoring job, which checks every due delivery day.
  - 2026-12-11: predict-v2 job failed in run 48534313475: de_power_live.predict.SealError: auction for 2026-12-11 closed at 2026-12-10T11:00:00+00:00; it is now 2026-12-10T11:31:04.761832+00:00. Refusing to seal a forecast after gate closure.
  - 2026-12-12: predict-v2 job failed in run 48778979058: de_power_live.predict.SealError: auction for 2026-12-12 closed at 2026-12-11T11:00:00+00:00; it is now 2026-12-11T12:15:51.628127+00:00. Refusing to seal a forecast after gate closure.
  - 2026-12-13: predict-v2 job failed in run 48973534248: de_power_live.v2.inputs.InputError: Price history failed 3 times: InputError: SMARD prices repeat an hour or include a delivery day beyond the seal day
- Seal margin before gate closure: minimum 58 min, median 260 min
- Model version(s): `v2` (source `942c4edc75b2`)
- Bootstrap: 10,000 draws, block = one power day, seed 20270303

## Verdicts

| Call | Criterion | Result | So far |
|---|---|---|---|
| **A** price level | MAE skill vs same hour yesterday > 0, 95% CI excluding 0 | +0.421 [+0.184, +0.582] | **PASS** |
| **B** spike hours | PR-AUC beats the hour-of-day baseline, CI excluding 0, at least 30 events | 0.238 vs 0.126, difference +0.112 [-0.004, +0.490] (30 events) | **NULL** |
| **C** intervals | 50% and 80% coverage within 5 points of nominal | 50%: 0.498, 80%: 0.804 | **PASS** |

## Call A: price level

| | MAE (EUR/MWh) | Skill of model | 95% CI |
|---|---|---|---|
| Model | 34.54 | | |
| Same hour yesterday (tested) | 59.67 | +0.421 | [+0.184, +0.582] |
| Same hour last week (reported) | 91.70 | +0.623 | [+0.444, +0.735] |

Model RMSE 60.18 EUR/MWh, bias +13.61 EUR/MWh (negative = forecast below outturn).

| Month | Days | Model MAE | Yesterday MAE | Skill |
|---|---|---|---|---|
| 2026-11 | 13 | 23.03 | 54.12 | +0.574 |
| 2026-12 | 10 | 49.49 | 66.89 | +0.260 |

Against v1 on the 22 days both sealed (descriptive, no verdict): v2's MAE is -25.33 EUR/MWh relative to v1's, 95% CI [-38.82, -10.23].

## Call B: spike hours

A spike hour is one whose price is above the 90th percentile of the hourly prices of the 28 delivery days before it. The baseline is how often that wall-clock hour was above the same threshold over the same days. Both were sealed with the forecast.

Brier score: model 0.0758, baseline 0.0536. Bootstrap draws without an event: 437.

| Forecast P(spike) | Hours | Mean forecast | Observed rate |
|---|---|---|---|
| 0.0-0.1 | 442 | 0.022 | 0.002 |
| 0.1-0.2 | 29 | 0.133 | 0.138 |
| 0.2-0.3 | 16 | 0.233 | 0.438 |
| 0.3-0.4 | 8 | 0.354 | 0.250 |
| 0.4-0.5 | 8 | 0.456 | 0.375 |
| 0.5-0.6 | 11 | 0.533 | 0.364 |
| 0.6-0.7 | 9 | 0.646 | 0.889 |
| 0.7-0.8 | 4 | 0.765 | 0.000 |
| 0.8-0.9 | 6 | 0.836 | 0.167 |
| 0.9-1.0 | 19 | 0.986 | 0.000 |

Phase 1's targets, reported without a verdict:

| Target | Events | PR-AUC model | PR-AUC climatology |
|---|---|---|---|
| < 0 EUR/MWh | 0 | n/a | n/a |
| < 10 EUR/MWh | 0 | n/a | n/a |

## Call C: interval calibration

| Interval | Coverage | Binomial 95% CI | Day-block 95% CI | Mean width | Within 5 points |
|---|---|---|---|---|---|
| 50% | 0.498 | [0.457, 0.540] | [0.402, 0.598] | 42.3 | yes |
| 80% | 0.804 | [0.769, 0.835] | [0.716, 0.889] | 98.8 | yes |

The verdict uses pooled point coverage. Coverage by month is a declared secondary result:

| Month | 50% | 80% |
|---|---|---|
| 2026-11 | 0.506 | 0.849 |
| 2026-12 | 0.487 | 0.746 |

| Band | Hours | Expected |
|---|---|---|
| < q0.1 | 71 | 55 |
| q0.1-q0.25 | 91 | 83 |
| q0.25-q0.5 | 141 | 138 |
| q0.5-q0.75 | 134 | 138 |
| q0.75-q0.9 | 78 | 83 |
| > q0.9 | 37 | 55 |

Mean pinball loss by quantile: 0.1: 12.23, 0.25: 16.34, 0.5: 17.00, 0.75: 13.12, 0.9: 8.23.

## What this does and does not show

All calls compare against naive baselines, not against what the market had already priced in. No tradeable edge and no P&L is claimed.
