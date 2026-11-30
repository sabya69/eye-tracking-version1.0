"""
OVERALL ANALYSIS - eye-typing experiment (run AFTER analysis_part1.py)
=====================================================================
Reads   <ROOT>/../analysis_output/part1/trial_metrics.csv
Writes  <ROOT>/../analysis_output/overall/  (tables .csv, figures .png, overall_report.md)

Sections
  A  design & data-quality overview (who did what, how many trials)
  B  descriptive statistics (trial level + participant level)
  C  condition comparisons (covert vs overt, fixed vs random, layout) - participant level
  D  mixed-effects model (random intercept per participant)
  E  speed-accuracy trade-off
  F  learning / fatigue across trials
  G  stimulus (phrase) effects
  H  error analysis (types, confusions)
  I  sensitivity: correction metrics on log-consistent trials only
"""
import os, warnings
from collections import Counter
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from scipy import stats

warnings.filterwarnings("ignore")
ROOT = r"Real_test\real_test_csv"
BASE = os.path.join(os.path.dirname(ROOT.rstrip("\\/")) or ".", "analysis_output")
SRC = os.path.join(BASE, "part1", "trial_metrics.csv")
OUT = os.path.join(BASE, "overall")
RNG = np.random.default_rng(42)

METRICS = ["WPM", "CPM_with_error", "CPM_error_free", "error_rate", "entry_accuracy",
           "correction_efficiency", "conscientiousness", "TER", "UER", "KSPC",
           "bs_per_char", "iki_median"]
KEY = ["WPM", "error_rate", "correction_efficiency", "KSPC"]
COL = {"covert": "#d95f02", "overt": "#1b9e77"}
REPORT = []


def say(txt="", table=None):
    if table is not None:
        txt = (txt + "\n\n" if txt else "") + "```\n" + table.to_string() + "\n```"
    print(txt); REPORT.append(txt + "\n")


def save(name):
    plt.tight_layout(); plt.savefig(os.path.join(OUT, name), dpi=150); plt.close()


def mean_sd(x): return f"{x.mean():.2f} ± {x.std():.2f}"
def med_iqr(x): return f"{x.median():.2f} [{x.quantile(.25):.2f}-{x.quantile(.75):.2f}]"


def cliffs_delta(a, b):
    a, b = np.asarray(a), np.asarray(b)
    return (sum(x > y for x in a for y in b) - sum(x < y for x in a for y in b)) / (len(a) * len(b))


def boot_diff(a, b, n=5000):
    a, b = np.asarray(a), np.asarray(b)
    d = [RNG.choice(a, len(a)).mean() - RNG.choice(b, len(b)).mean() for _ in range(n)]
    return np.percentile(d, [2.5, 97.5])


def compare(pp, col, factor, g1, g2):
    a = pp.loc[pp[factor] == g1, col].dropna(); b = pp.loc[pp[factor] == g2, col].dropna()
    if len(a) < 2 or len(b) < 2:
        return None
    u = stats.mannwhitneyu(a, b, alternative="two-sided")
    lo, hi = boot_diff(a, b)
    return dict(metric=col, **{g1 + "_mean": a.mean(), g2 + "_mean": b.mean()},
                diff=a.mean() - b.mean(), boot95_low=lo, boot95_high=hi,
                U=u.statistic, p=u.pvalue, cliffs_delta=cliffs_delta(a, b),
                n_1=len(a), n_2=len(b))


# ------------------------------------------------------------------ load
df = pd.read_csv(SRC)
os.makedirs(OUT, exist_ok=True)
df["entry_accuracy"] = 100 - df["error_rate"]
df["phrase_type"] = np.where(df["words_P"] > 1, "sentence", "word")
df["cond"] = df["method"] + "/" + df["sequence_mode"] + "/" + df["keyboard_layout"]
_P = df["stimulus"].astype(str).str.upper().str.strip()
_T = df["typed_response"].astype(str).str.upper().str.strip()
df["completion"] = (df["len_T"] / df["len_P"]).clip(upper=1)
df["incomplete"] = [int(len(t) < len(p) and p.startswith(t)) for p, t in zip(_P, _T)]
df["sec_per_char"] = df["seconds_stream"] / df["len_T"].clip(lower=1)
user_info = df.groupby("participant_name")[["method", "sequence_mode", "keyboard_layout"]].first()

# ================= A. design ===========================================
say("# Overall analysis - eye-typing experiment\n\n## A. Design and data overview")
design = df.groupby(["method", "sequence_mode", "keyboard_layout"]).agg(
    participants=("participant_name", "nunique"), trials=("trial_number", "size"),
    exact_match_pct=("exact_match", lambda x: x.mean() * 100)).round(1)
say("Conditions (each participant took part in ONE condition = between-subject design):", design)
say("WARNING: random-sequence (SOHAM) and alpha-layout (SSDBB) cells contain ONE participant each, "
    "and covert/overt are unbalanced (4 vs 6). Only covert vs overt can be tested formally; "
    "fixed vs random and normal vs alpha are descriptive only.")

# ================= B. descriptives =====================================
say("## B. Descriptive statistics")
rows = []
for m in METRICS:
    x = df[m].dropna()
    rows.append(dict(metric=m, n=len(x), mean_sd=mean_sd(x), median_IQR=med_iqr(x),
                     min=round(x.min(), 2), max=round(x.max(), 2), skew=round(stats.skew(x), 2)))
desc = pd.DataFrame(rows).set_index("metric")
desc.to_csv(os.path.join(OUT, "B_descriptives_trial.csv"))
say("Trial level (all participants):", desc)

pp = df.groupby("participant_name")[METRICS + ["exact_match"]].mean()
pp["exact_match"] *= 100
pp = pp.join(user_info)
pp["n_trials"] = df.groupby("participant_name").size()
pp["stream_consistent_pct"] = df.groupby("participant_name")["stream_consistent"].mean() * 100
pp.round(2).to_csv(os.path.join(OUT, "B_participant_summary.csv"))
say("Participant level (mean over trials):",
    pp[["method", "sequence_mode", "keyboard_layout", "n_trials", "WPM", "error_rate",
        "exact_match", "correction_efficiency", "KSPC"]].round(2))

# ================= C. conditions =======================================
say("## C. Condition comparisons (participant-level, Mann-Whitney U + bootstrap CI)")
res = [compare(pp, m, "method", "covert", "overt") for m in METRICS]
cmp = pd.DataFrame([r for r in res if r]).set_index("metric").round(3)
_o = np.argsort(cmp["p"].values); _m = len(cmp); _h = np.empty(_m); _run = 0
for k, i in enumerate(_o):
    _run = max(_run, (_m - k) * cmp["p"].values[i]); _h[i] = min(_run, 1)
cmp["p_holm"] = _h.round(3)
cmp.to_csv(os.path.join(OUT, "C_covert_vs_overt.csv"))
say(f"Covert (n={int((pp.method=='covert').sum())}) vs Overt (n={int((pp.method=='overt').sum())}). "
    "With n<=6 per group, p-values have little power; look at effect size (Cliff's delta) and the CI. p_holm = corrected for the 12 metrics tested.", cmp)
by_cond = df.groupby("cond")[METRICS].mean().round(2)
by_cond.to_csv(os.path.join(OUT, "C_by_condition.csv"))
say("Means by full condition (descriptive):", by_cond[["WPM", "error_rate", "correction_efficiency", "KSPC"]])
by_phrase = df.groupby(["method", "phrase_type"])[["WPM", "error_rate", "exact_match"]].mean().round(2)
say("Words vs sentences by method:", by_phrase)

# ================= D. mixed model ======================================
say("## D. Mixed-effects models (random intercept = participant)")
try:
    import statsmodels.formula.api as smf
    d = df.dropna(subset=["WPM"]).copy()
    d["logWPM"] = np.log(d["WPM"].clip(lower=0.01)); d["logLen"] = np.log(d["len_P"])
    for f, name in [("logWPM ~ C(method) + trial_number + logLen", "log(WPM)"),
                    ("error_rate ~ C(method) + trial_number + logLen", "error_rate")]:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            m = smf.mixedlm(f, d, groups=d["participant_name"]).fit(reml=True)
        tab = pd.DataFrame({"coef": m.params, "se": m.bse, "z": m.tvalues, "p": m.pvalues}).round(3)
        icc = m.cov_re.iloc[0, 0] / (m.cov_re.iloc[0, 0] + m.scale)
        say(f"Model: {name} ~ method + trial_number + log(phrase length)   (ICC = {icc:.2f})", tab)
        tab.to_csv(os.path.join(OUT, f"D_mixed_{name.replace('(', '').replace(')', '')}.csv"))
except Exception as e:
    say(f"(mixed model skipped: {e}; `pip install statsmodels`)")

# ================= E. speed-accuracy ===================================
say("## E. Speed-accuracy trade-off")
r_t, p_t = stats.spearmanr(df["WPM"], df["error_rate"], nan_policy="omit")
r_p, p_p = stats.spearmanr(pp["WPM"], pp["error_rate"])
say(f"Trial level  Spearman rho(WPM, error_rate) = {r_t:.2f} (p={p_t:.3g}, n={df.WPM.notna().sum()})\n"
    f"Participant level rho = {r_p:.2f} (p={p_p:.3g}, n={len(pp)})")
corr = df[METRICS].corr(method="spearman").round(2)
corr.to_csv(os.path.join(OUT, "E_spearman_matrix.csv"))

# ================= F. learning =========================================
say("## F. Learning / fatigue across trials")
df["z_speed"] = df.groupby("participant_name")["WPM"].transform(lambda x: (x - x.mean()) / x.std())
r, p = stats.spearmanr(df["trial_number"], df["z_speed"], nan_policy="omit")
say(f"Within-participant standardised WPM vs trial number: rho = {r:.2f}, p = {p:.3g}. "
    "NOTE: phrases appear in a fixed order for 'fixed' participants, so trial number is confounded with phrase.")
slopes = {u: stats.spearmanr(g["trial_number"], g["WPM"], nan_policy="omit")[0]
          for u, g in df.groupby("participant_name") if g["WPM"].notna().sum() > 4}
say("Per-participant rho(trial, WPM):", pd.Series(slopes, name="rho").round(2).to_frame())

# ================= G. stimulus =========================================
say("## G. Stimulus (phrase) effects")
st = df.groupby("stimulus").agg(len=("len_P", "first"), WPM=("WPM", "mean"),
                                sec_per_char=("sec_per_char", "mean"), error_rate=("error_rate", "mean"),
                                exact_match_pct=("exact_match", lambda x: x.mean() * 100)).round(2)
st = st.sort_values("len"); st.to_csv(os.path.join(OUT, "G_by_stimulus.csv"))
say("Per phrase (sorted by length):", st)
ok = df.dropna(subset=["seconds_stream"])
sl = stats.linregress(ok["len_P"], ok["seconds_stream"])
say(f"Time vs phrase length: seconds = {sl.intercept:.1f} + {sl.slope:.2f} x chars  (R2 = {sl.rvalue**2:.2f})  "
    f"-> about {sl.slope:.1f} s per character on average.")

# ================= H. errors ===========================================
say("## H. Error analysis")
et = df.groupby("participant_name")[["sub", "ins", "omit"]].sum()
et["total"] = et.sum(axis=1); et = et.join(user_info["method"])
say("Residual (uncorrected) errors in final text by type:", et)
pairs = Counter(p for s in df["sub_pairs"].dropna() for p in s.split(";") if p)
say("Most frequent substitutions (target>typed):",
    pd.Series(dict(pairs.most_common(10)), name="count").to_frame())
comp = df.groupby(["method", "phrase_type"]).agg(trials=("incomplete", "size"),
        incomplete_pct=("incomplete", lambda x: x.mean() * 100), mean_completion=("completion", "mean")).round(2)
say("Incomplete entries (typed text is a truncated prefix of the stimulus - participant stopped early):", comp)
pu = df.groupby("participant_name")["incomplete"].sum().astype(int)
say(f"{int(df.incomplete.sum())} of {len(df)} trials are truncated prefixes; they explain "
    f"{df.loc[df.incomplete==1,'omit'].sum()} of {int(df.omit.sum())} omission errors. Per participant:", pu.to_frame("incomplete_trials"))
tot = df[["IF", "CF", "INF"]].sum()
say(f"Corrections: {int(tot.IF)} backspaces removed real errors, {int(tot.CF)} removed correct characters, "
    f"{int(tot.INF)} errors remain in final text.")

# ================= I. sensitivity ======================================
say("## I. Sensitivity - keystroke log vs final text")
cons = df.groupby("stream_consistent")[["correction_efficiency", "conscientiousness", "CER", "WPM"]].mean().round(2)
cons.index = cons.index.map({0: "log != final text", 1: "log == final text"})
say("Correction metrics split by whether the log replays to the typed response "
    "(large gap = logging issue, interpret IF-based metrics with care):", cons)

# ================= figures =============================================
order = pp.sort_values(["method", "WPM"]).index
fig, ax = plt.subplots(1, 3, figsize=(15, 4.5))
for a, m, t in zip(ax, ["WPM", "error_rate", "correction_efficiency"], ["Entry rate (WPM)", "Error rate (%)", "Correction efficiency (%)"]):
    a.bar(range(len(order)), pp.loc[order, m], color=[COL[x] for x in pp.loc[order, "method"]])
    a.set_xticks(range(len(order))); a.set_xticklabels(order, rotation=60, ha="right", fontsize=8); a.set_title(t)
ax[0].legend(handles=[plt.Rectangle((0, 0), 1, 1, color=c) for c in COL.values()], labels=list(COL))
save("fig1_participant_profile.png")

fig, ax = plt.subplots(1, 4, figsize=(15, 4))
for a, m in zip(ax, KEY):
    for i, g in enumerate(["covert", "overt"]):
        v = pp.loc[pp.method == g, m].dropna()
        a.boxplot(v, positions=[i], widths=.5, showfliers=False)
        a.scatter(np.full(len(v), i) + RNG.uniform(-.1, .1, len(v)), v, color=COL[g], zorder=3)
    a.set_xticks([0, 1]); a.set_xticklabels(["covert", "overt"]); a.set_title(m)
save("fig2_covert_vs_overt.png")

fig, ax = plt.subplots(figsize=(8, 5))
for u, g in df.groupby("participant_name"):
    g = g.sort_values("trial_number"); ax.plot(g["trial_number"], g["WPM"], marker="o", ms=3, lw=1,
                                                color=COL[g["method"].iloc[0]], alpha=.7)
ax.set_xlabel("trial"); ax.set_ylabel("WPM"); ax.set_title("Learning curves (colour = method)")
save("fig3_learning.png")

fig, ax = plt.subplots(1, 2, figsize=(12, 4.5))
for g, c in COL.items():
    s = ok[ok.method == g]; ax[0].scatter(s["len_P"], s["seconds_stream"], color=c, alpha=.6, label=g)
xs = np.array([ok["len_P"].min(), ok["len_P"].max()]); ax[0].plot(xs, sl.intercept + sl.slope * xs, "k--")
ax[0].set_xlabel("phrase length (chars)"); ax[0].set_ylabel("seconds"); ax[0].legend(); ax[0].set_title("Time vs phrase length")
for g, c in COL.items():
    s = df[df.method == g]; ax[1].scatter(s["WPM"], s["error_rate"], color=c, alpha=.6, label=g)
ax[1].set_xlabel("WPM"); ax[1].set_ylabel("error rate (%)"); ax[1].set_title("Speed-accuracy")
save("fig4_length_and_tradeoff.png")

fig, ax = plt.subplots(1, 2, figsize=(14, 4.5))
et[["sub", "ins", "omit"]].loc[order].plot(kind="bar", stacked=True, ax=ax[0]); ax[0].set_title("Residual errors by type")
st["exact_match_pct"].plot(kind="barh", ax=ax[1], color="#7570b3"); ax[1].set_title("Exact-match % per phrase")
save("fig5_errors_and_phrases.png")

plt.figure(figsize=(8, 7)); plt.imshow(corr, cmap="coolwarm", vmin=-1, vmax=1)
plt.xticks(range(len(corr)), corr.columns, rotation=60, ha="right", fontsize=8); plt.yticks(range(len(corr)), corr.index, fontsize=8)
for i in range(len(corr)):
    for j in range(len(corr)):
        plt.text(j, i, f"{corr.iloc[i, j]:.1f}", ha="center", va="center", fontsize=6)
plt.colorbar(); plt.title("Spearman correlations (trial level)"); save("fig6_correlations.png")

open(os.path.join(OUT, "overall_report.md"), "w", encoding="utf-8").write("\n".join(REPORT))
print(f"\nSaved to {OUT}")
