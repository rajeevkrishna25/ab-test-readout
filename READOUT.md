# Readout: Moving the First Gate from Level 30 to Level 40

**Decision:** Should the game keep gate_40 or revert to gate_30?
**Test:** 90,189 players split into gate_30 (44,700) and gate_40 (45,489). WARNING: sample ratio mismatch (p=0.009). Randomization may be flawed, so treat all results with caution.

## Results (gate_40 minus gate_30)

| Metric | gate_30 | gate_40 | Difference (pts) | 95% CI (pts) | p-value |
|---|---:|---:|---:|---|---:|
| 1-day retention | 44.82% | 44.23% | -0.59 | [-1.24, +0.06] | 0.074 |
| 7-day retention | 19.02% | 18.20% | -0.82 | [-1.33, -0.31] | 0.002 |

- Bootstrap 95% CI for the 7-day difference: [-1.32, -0.31] pts; gate_40 was worse in 99.9% of 2,000 resamples.
- Engagement guardrail (game rounds): median 17 vs 16, mean 52.46 vs 51.30; distributions do not differ (Mann-Whitney p=0.050). After capping at the 99.9th percentile they do not differ (p=0.050).

## Recommendation

**Revert to gate_30.** The 95% CI for the 7-day retention difference (-1.33 to -0.31 pts) lies entirely below zero, so gate_40 reduces 7-day retention.

Decision rule: primary metric is 7-day retention. If its 95% CI is entirely below 0, revert; entirely above 0, keep gate_40; if it spans 0, the result is inconclusive.

## Risks and caveats

- Retention is binary and measured at fixed days; lifetime value and revenue are not observed.
- One test, one period, no segment analysis; novelty effects are possible.
- Game rounds contain extreme outliers, so engagement was also checked after capping at the 99.9th percentile.
- Several metrics were tested; no multiple-comparison correction was applied.

## Next steps

- Run a longer test powered for a small 7-day effect.
- Segment by engagement bucket (queries.sql Q6) to see who is affected.
- Add revenue per player as a metric.
