.mode markdown
-- A/B Test Readout | Cookie Cats: gate_30 vs gate_40
-- Run: duckdb test.duckdb, then .read queries.sql

CREATE OR REPLACE TABLE players AS
SELECT * FROM read_csv_auto('data/cookie_cats.csv');
DESCRIBE players;

-- Q1: Data quality: rows, distinct users, nulls
SELECT COUNT(*) AS total_rows,
       COUNT(DISTINCT userid) AS distinct_users,
       COUNT(*) FILTER (WHERE version IS NULL OR retention_1 IS NULL OR retention_7 IS NULL) AS null_rows
FROM players;

-- Q2: Group sizes (balance check)
SELECT version, COUNT(*) AS players,
       ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 2) AS pct_of_total
FROM players GROUP BY 1 ORDER BY 1;

-- Q3: Primary metrics by version
SELECT version, COUNT(*) AS players,
       ROUND(100.0 * AVG(retention_1::INT), 2) AS ret_1d_pct,
       ROUND(100.0 * AVG(retention_7::INT), 2) AS ret_7d_pct
FROM players GROUP BY 1 ORDER BY 1;

-- Q4: Guardrail metric: engagement (game rounds), median and mean
SELECT version,
       MEDIAN(sum_gamerounds) AS median_rounds,
       ROUND(AVG(sum_gamerounds), 2) AS mean_rounds,
       MAX(sum_gamerounds) AS max_rounds
FROM players GROUP BY 1 ORDER BY 1;

-- Q5: Outlier check: top values and players with zero rounds
SELECT sum_gamerounds FROM players ORDER BY sum_gamerounds DESC LIMIT 5;
SELECT COUNT(*) AS zero_round_players FROM players WHERE sum_gamerounds = 0;

-- Q6: Retention by engagement bucket (does engagement explain retention?)
SELECT version,
       CASE WHEN sum_gamerounds = 0 THEN '0'
            WHEN sum_gamerounds < 10 THEN '1-9'
            WHEN sum_gamerounds < 50 THEN '10-49'
            WHEN sum_gamerounds < 100 THEN '50-99'
            ELSE '100+' END AS rounds_bucket,
       COUNT(*) AS players,
       ROUND(100.0 * AVG(retention_7::INT), 2) AS ret_7d_pct
FROM players GROUP BY 1,2 ORDER BY 1,
  CASE rounds_bucket WHEN '0' THEN 1 WHEN '1-9' THEN 2 WHEN '10-49' THEN 3 WHEN '50-99' THEN 4 ELSE 5 END;
