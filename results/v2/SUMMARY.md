# Running record, phase 2: DE-LU day-ahead forecasting record, model v2

Evaluation window **2026-11-13 to 2027-02-28**, judged against the criteria frozen in [`PREREGISTRATION_PHASE2.md`](../../PREREGISTRATION_PHASE2.md) before the first v2 prediction. Computed by `python -m de_power_live.v2.final_report` from [`ledger.jsonl`](ledger.jsonl) alone.

**Provisional.** 86 window day(s) are not yet scored. The numbers below are the record so far, on the final report's own definitions; no verdict is final until the window closes.

## The record

- Calendar days in the window: **108**
- Scored: **14** days, 336 hours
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
| **A** price level | MAE skill vs same hour yesterday > 0, 95% CI excluding 0 | +0.578 [+0.437, +0.670] | **PASS** |
| **B** spike hours | PR-AUC beats the hour-of-day baseline, CI excluding 0, at least 30 events | 0.640 vs 0.146, difference +0.493 [+0.080, +0.778] (20 events) | **UNDERPOWERED** |
| **C** intervals | 50% and 80% coverage within 5 points of nominal | 50%: 0.515, 80%: 0.857 | **NULL** |

## Call A: price level

| | MAE (EUR/MWh) | Skill of model | 95% CI |
|---|---|---|---|
| Model | 22.25 | | |
| Same hour yesterday (tested) | 52.73 | +0.578 | [+0.437, +0.670] |
| Same hour last week (reported) | 77.84 | +0.714 | [+0.581, +0.793] |

Model RMSE 28.90 EUR/MWh, bias +1.65 EUR/MWh (negative = forecast below outturn).

| Month | Days | Model MAE | Yesterday MAE | Skill |
|---|---|---|---|---|
| 2026-11 | 13 | 23.03 | 54.12 | +0.574 |
| 2026-12 | 1 | 12.09 | 34.68 | +0.652 |

Against v1 on the 13 days both sealed (descriptive, no verdict): v2's MAE is -29.13 EUR/MWh relative to v1's, 95% CI [-40.64, -17.55].

## Call B: spike hours

A spike hour is one whose price is above the 90th percentile of the hourly prices of the 28 delivery days before it. The baseline is how often that wall-clock hour was above the same threshold over the same days. Both were sealed with the forecast.

Brier score: model 0.0358, baseline 0.0571. Bootstrap draws without an event: 1134.

| Forecast P(spike) | Hours | Mean forecast | Observed rate |
|---|---|---|---|
| 0.0-0.1 | 288 | 0.025 | 0.003 |
| 0.1-0.2 | 18 | 0.138 | 0.167 |
| 0.2-0.3 | 12 | 0.233 | 0.583 |
| 0.3-0.4 | 6 | 0.355 | 0.333 |
| 0.4-0.5 | 4 | 0.461 | 0.250 |
| 0.5-0.6 | 4 | 0.540 | 0.500 |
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
| 50% | 0.515 | [0.462, 0.568] | [0.435, 0.598] | 39.5 | yes |
| 80% | 0.857 | [0.816, 0.891] | [0.768, 0.935] | 95.8 | no |

The verdict uses pooled point coverage. Coverage by month is a declared secondary result:

| Month | 50% | 80% |
|---|---|---|
| 2026-11 | 0.506 | 0.849 |
| 2026-12 | 0.625 | 0.958 |

| Band | Hours | Expected |
|---|---|---|
| < q0.1 | 29 | 34 |
| q0.1-q0.25 | 64 | 50 |
| q0.25-q0.5 | 79 | 84 |
| q0.5-q0.75 | 94 | 84 |
| q0.75-q0.9 | 51 | 50 |
| > q0.9 | 19 | 34 |

Mean pinball loss by quantile: 0.1: 5.18, 0.25: 9.34, 0.5: 11.25, 0.75: 9.35, 0.9: 6.13.

## What this does and does not show

All calls compare against naive baselines, not against what the market had already priced in. No tradeable edge and no P&L is claimed.
