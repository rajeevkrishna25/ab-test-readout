# A/B Test Readout: Moving a Game Gate from Level 30 to Level 40

Analysis of the Cookie Cats mobile game experiment (about 90,000 players) to decide whether moving the first progression gate from level 30 to level 40 hurt player retention. Results and recommendation are in [READOUT.md](READOUT.md).

## Stack
Python, DuckDB (SQL), pandas, scipy, statsmodels, matplotlib

## Data
Cookie Cats A/B test dataset from Kaggle (not committed). Place the CSV at `data/cookie_cats.csv`. Columns: userid, version (gate_30 or gate_40), sum_gamerounds, retention_1, retention_7.

## Method
1. Data quality checks: row counts, distinct users, nulls, outliers (queries.sql Q1 to Q6)
2. Sample ratio check: chi-square test that the two groups are the expected size
3. Primary metric: 7-day retention; secondary: 1-day retention. Two-proportion z-tests with 95% confidence intervals
4. Bootstrap confidence interval (2,000 resamples) for the 7-day difference
5. Guardrail metric: game rounds, compared with a Mann-Whitney test, with and without capping outliers
6. Recommendation chosen by a stated decision rule based on the 7-day confidence interval

## Caveats
- Retention is measured at fixed days; lifetime value and revenue are not observed.
- Single test, single period, no segmentation; novelty effects are possible.
- Multiple metrics were tested without multiple-comparison correction.
- Observational reading of a randomized test: conclusions apply to this population and period only.

## How to run
    pip install duckdb pandas matplotlib statsmodels scipy
    duckdb test.duckdb   # then: .read queries.sql
    python3 analysis.py  # writes READOUT.md, charts and prints a summary

## AI usage
Claude was used to speed up boilerplate and chart code; I reviewed the queries, statistical methods and conclusions.
