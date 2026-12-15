import os
import numpy as np
import duckdb
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from scipy import stats
from statsmodels.stats.proportion import proportions_ztest, confint_proportions_2indep

os.makedirs("charts", exist_ok=True)
con = duckdb.connect()
con.sql("CREATE TABLE players AS SELECT * FROM read_csv_auto('data/cookie_cats.csv')")
df = con.sql("""SELECT version, retention_1::INT r1, retention_7::INT r7,
                sum_gamerounds g FROM players""").df()
a = df[df.version == "gate_30"]
b = df[df.version == "gate_40"]
N = len(df)

def fp(p):
    return "<0.001" if p < 0.001 else f"{p:.3f}"

# ---- 1. Sample ratio check ----
chi, p_srm = stats.chisquare([len(a), len(b)])
print(f"Group sizes: gate_30={len(a)}, gate_40={len(b)}; SRM chi2={chi:.2f}, p={p_srm:.3f}")

# ---- 2. Z-tests (gate_40 minus gate_30) ----
res = {}
for col, label in [("r1", "1-day"), ("r7", "7-day")]:
    s = [int(b[col].sum()), int(a[col].sum())]
    n = [len(b), len(a)]
    z, p = proportions_ztest(s, n)
    lo, hi = confint_proportions_2indep(s[0], n[0], s[1], n[1], method="wald")
    res[col] = dict(label=label, a=a[col].mean() * 100, b=b[col].mean() * 100,
                    diff=(s[0] / n[0] - s[1] / n[1]) * 100,
                    lo=lo * 100, hi=hi * 100, p=p)
    r = res[col]
    print(f"{label} retention: gate_30={r['a']:.2f}%, gate_40={r['b']:.2f}%, diff={r['diff']:+.2f} pts, "
          f"95% CI [{r['lo']:+.2f}, {r['hi']:+.2f}], p={fp(r['p'])}")

# ---- 3. Bootstrap CI for 7-day difference ----
rng = np.random.default_rng(42)
a7, b7 = a.r7.values, b.r7.values
diffs = np.array([rng.choice(b7, len(b7)).mean() - rng.choice(a7, len(a7)).mean()
                  for _ in range(2000)])
blo, bhi = np.percentile(diffs * 100, [2.5, 97.5])
share_worse = (diffs < 0).mean()
print(f"Bootstrap 7-day diff: mean={diffs.mean()*100:+.2f} pts, 95% CI [{blo:+.2f}, {bhi:+.2f}], "
      f"share where gate_40 worse={share_worse:.3f}")

# ---- 4. Guardrail: engagement ----
cap = df.g.quantile(0.999)
guard = []
for name, ga, gb in [("all players", a.g, b.g),
                     (f"capped at 99.9th percentile ({cap:.0f} rounds)", a.g.clip(upper=cap), b.g.clip(upper=cap))]:
    u, p = stats.mannwhitneyu(ga, gb, alternative="two-sided")
    guard.append(dict(name=name, med_a=ga.median(), med_b=gb.median(),
                      mean_a=ga.mean(), mean_b=gb.mean(), p=p))
    print(f"Rounds, {name}: median {ga.median():.0f} vs {gb.median():.0f}, "
          f"mean {ga.mean():.2f} vs {gb.mean():.2f}, Mann-Whitney p={fp(p)}")

# ---- 5. Charts ----
def save(fig, name):
    fig.tight_layout()
    fig.savefig(f"charts/{name}.png", dpi=150)
    plt.close(fig)

fig, ax = plt.subplots(figsize=(7, 4))
for i, col in enumerate(["r1", "r7"]):
    for j, (grp, name) in enumerate([(a, "gate_30"), (b, "gate_40")]):
        m = grp[col].mean()
        se = np.sqrt(m * (1 - m) / len(grp))
        ax.bar(i + j * 0.35, m * 100, 0.35, yerr=1.96 * se * 100, capsize=4,
               label=name if i == 0 else None)
ax.set_xticks([0.175, 1.175])
ax.set_xticklabels(["1-day retention", "7-day retention"])
ax.set_ylabel("Retention (%)")
ax.set_title(f"Retention by gate version (n={N:,})")
ax.legend()
save(fig, "1_retention_by_version")

fig, ax = plt.subplots(figsize=(7, 4))
ax.hist(diffs * 100, bins=40)
ax.axvline(0, linestyle="--")
ax.set_xlabel("7-day retention difference, gate_40 minus gate_30 (pct points)")
ax.set_ylabel("Bootstrap samples")
ax.set_title("Bootstrap distribution of the 7-day retention difference")
save(fig, "2_bootstrap_diff")

fig, ax = plt.subplots(figsize=(7, 4))
ax.hist(np.log10(df.g.clip(lower=0) + 1), bins=50)
ax.set_xlabel("log10(game rounds + 1)")
ax.set_ylabel("Players")
ax.set_title("Engagement distribution (log scale)")
save(fig, "3_rounds_distribution")

# ---- 6. Recommendation by decision rule (primary metric: 7-day retention) ----
r7 = res["r7"]
if r7["hi"] < 0:
    rec = "Revert to gate_30."
    why = (f"The 95% CI for the 7-day retention difference ({r7['lo']:+.2f} to {r7['hi']:+.2f} pts) "
           f"lies entirely below zero, so gate_40 reduces 7-day retention.")
elif r7["lo"] > 0:
    rec = "Keep gate_40."
    why = (f"The 95% CI for the 7-day retention difference ({r7['lo']:+.2f} to {r7['hi']:+.2f} pts) "
           f"lies entirely above zero, so gate_40 improves 7-day retention.")
else:
    rec = "No clear winner: treat the test as inconclusive and run it longer, or decide on the cost of being wrong."
    why = (f"The 95% CI for the 7-day retention difference ({r7['lo']:+.2f} to {r7['hi']:+.2f} pts) "
           f"includes zero, so the data cannot separate the two versions. "
           f"If a loss at the lower bound is unacceptable, revert or extend the test; otherwise either choice is defensible.")

if p_srm >= 0.01:
    srm_note = f"Group sizes are balanced (sample ratio check p={fp(p_srm)})."
else:
    srm_note = (f"WARNING: sample ratio mismatch (p={fp(p_srm)}). Randomization may be flawed, "
                f"so treat all results with caution.")

g_all, g_cap = guard[0], guard[1]
sig = "differ" if g_all["p"] < 0.05 else "do not differ"
sig_cap = "differ" if g_cap["p"] < 0.05 else "do not differ"

L = []
L.append("# Readout: Moving the First Gate from Level 30 to Level 40")
L.append("")
L.append("**Decision:** Should the game keep gate_40 or revert to gate_30?")
L.append(f"**Test:** {N:,} players split into gate_30 ({len(a):,}) and gate_40 ({len(b):,}). {srm_note}")
L.append("")
L.append("## Results (gate_40 minus gate_30)")
L.append("")
L.append("| Metric | gate_30 | gate_40 | Difference (pts) | 95% CI (pts) | p-value |")
L.append("|---|---:|---:|---:|---|---:|")
for k in ("r1", "r7"):
    r = res[k]
    L.append(f"| {r['label']} retention | {r['a']:.2f}% | {r['b']:.2f}% | {r['diff']:+.2f} | "
             f"[{r['lo']:+.2f}, {r['hi']:+.2f}] | {fp(r['p'])} |")
L.append("")
L.append(f"- Bootstrap 95% CI for the 7-day difference: [{blo:+.2f}, {bhi:+.2f}] pts; "
         f"gate_40 was worse in {share_worse*100:.1f}% of 2,000 resamples.")
L.append(f"- Engagement guardrail (game rounds): median {g_all['med_a']:.0f} vs {g_all['med_b']:.0f}, "
         f"mean {g_all['mean_a']:.2f} vs {g_all['mean_b']:.2f}; distributions {sig} (Mann-Whitney p={fp(g_all['p'])}). "
         f"After capping at the 99.9th percentile they {sig_cap} (p={fp(g_cap['p'])}).")
L.append("")
L.append("## Recommendation")
L.append("")
L.append(f"**{rec}** {why}")
L.append("")
L.append("Decision rule: primary metric is 7-day retention. If its 95% CI is entirely below 0, revert; "
         "entirely above 0, keep gate_40; if it spans 0, the result is inconclusive.")
L.append("")
L.append("## Risks and caveats")
L.append("")
L.append("- Retention is binary and measured at fixed days; lifetime value and revenue are not observed.")
L.append("- One test, one period, no segment analysis; novelty effects are possible.")
L.append("- Game rounds contain extreme outliers, so engagement was also checked after capping at the 99.9th percentile.")
L.append("- Several metrics were tested; no multiple-comparison correction was applied.")
L.append("")
L.append("## Next steps")
L.append("")
L.append("- Run a longer test powered for a small 7-day effect.")
L.append("- Segment by engagement bucket (queries.sql Q6) to see who is affected.")
L.append("- Add revenue per player as a metric.")
with open("READOUT.md", "w") as f:
    f.write("\n".join(L) + "\n")

print("\nREADOUT.md written.")
print("\nRESUME BULLET:")
print(f"- A/B Test Readout (Python, SQL/DuckDB, statsmodels): Analyzed {N:,} players in a two-variant retention "
      f"experiment; verified group balance, tested 1- and 7-day retention with z-tests and bootstrap CIs, "
      f"checked an engagement guardrail with outlier handling, and found a {r7['diff']:+.2f}-point difference "
      f"in 7-day retention (95% CI {r7['lo']:+.2f} to {r7['hi']:+.2f}); recommendation: {rec}")
