"""
PART 1 (v2) - Trial-level text-entry metrics for the eye-typing experiment
==========================================================================
Input : every CSV in ROOT (columns: participant_name, trial_number, method,
        sequence_mode, keyboard_layout, stimulus, typed_response,
        typing_duration_sec, backspace_count, letter_timestamps, ...)
Output: <OUT>/trial_metrics.csv  (one row per trial, all evaluation parameters)
        <OUT>/data_quality.txt

Key decisions
  * P (presented) / T (transcribed) are compared CASE-INSENSITIVELY
    (the on-screen keyboard is upper-case only; is_correct in the logs agrees).
  * Final text T = typed_response (authoritative).  Keystroke log
    (letter_timestamps) is used for timing and for IF (errors that were fixed).
  * Entry rate / CPM use first-key -> last-key time (standard definition);
    *_trial columns use the logged typing_duration_sec instead.

Metrics
  MSD            Levenshtein distance P<->T  (= errors left in the final text, INF)
  error_rate     MSD / max(|P|,|T|) * 100                (MSD error rate)
  entry_accuracy 100 - error_rate
  WPM            (|T|-1)/sec * 60 / 5
  CPM_with_error |T| / min
  CPM_error_free (|T| - MSD) / min
  IF             wrong characters that were removed with <BS> (fixed errors)
  F              all <BS> presses
  correction_efficiency = IF / F * 100            (how many fixes hit a real error)
  conscientiousness     = IF / (IF + INF) * 100   (share of made errors that got corrected)
  TER / CER / UER = (IF+INF)/(C+INF+IF), IF/(...), INF/(...)  (Soukoreff & MacKenzie)
"""
import glob, json, os
import numpy as np
import pandas as pd

ROOT = r"Real_test\real_test_csv"
OUT = os.path.join(os.path.dirname(ROOT.rstrip("\\/")) or ".", "analysis_output", "part1")
IGNORE_PUNCTUATION = False       # True -> drop '.' ',' etc. before comparing P and T


# ---------------------------------------------------------------- helpers
def norm(s):
    s = str(s).upper().strip()
    if IGNORE_PUNCTUATION:
        s = "".join(ch for ch in s if ch.isalnum() or ch == " ")
    return s


def lev_ops(a, b):
    """Levenshtein distance + counts of substitutions / insertions / omissions + substitution pairs.
    insertion = extra char typed (in T, not in P); omission = char of P missing in T."""
    n, m = len(a), len(b)
    D = np.zeros((n + 1, m + 1), dtype=int)
    D[:, 0] = range(n + 1); D[0, :] = range(m + 1)
    for i in range(1, n + 1):
        for j in range(1, m + 1):
            D[i, j] = min(D[i - 1, j] + 1, D[i, j - 1] + 1, D[i - 1, j - 1] + (a[i - 1] != b[j - 1]))
    i, j, sub, ins, om, pairs = n, m, 0, 0, 0, []
    while i > 0 or j > 0:
        if i > 0 and j > 0 and D[i, j] == D[i - 1, j - 1] + (a[i - 1] != b[j - 1]):
            if a[i - 1] != b[j - 1]:
                sub += 1; pairs.append(f"{a[i-1]}>{b[j-1]}")
            i, j = i - 1, j - 1
        elif i > 0 and D[i, j] == D[i - 1, j] + 1:
            om += 1; i -= 1
        else:
            ins += 1; j -= 1
    return int(D[n, m]), sub, ins, om, pairs


def parse_stream(s):
    try:
        return [(t, float(x)) for t, x in json.loads(s)]
    except Exception:
        return []


def replay(P, toks):
    """Replay keystrokes. Returns final buffer, IF (wrong chars deleted), CF (correct chars deleted),
    F (backspaces), number of letters typed, list of key times."""
    buf, IF, CF, F, typed = [], 0, 0, 0, 0
    times = []
    for t, ts in toks:
        if t == "\n" or t == "\\":          # Enter / stray key: ignored for text
            continue
        times.append(ts)
        if t == "<BS>":
            F += 1
            if buf:
                i = len(buf) - 1
                wrong = i >= len(P) or buf[i] != P[i]
                IF += wrong; CF += (not wrong); buf.pop()
        else:
            ch = " " if t == "<SP>" else t.upper()
            buf.append(ch); typed += 1
    return "".join(buf), IF, CF, F, typed, times


def trial_row(r):
    P, T = norm(r["stimulus"]), norm(r["typed_response"])
    toks = parse_stream(r["letter_timestamps"])
    msd, sub, ins, om, pairs = lev_ops(P, T)
    buf, IF, CF, F, typed, times = replay(P, toks)
    F_log = int(r["backspace_count"]) if pd.notna(r["backspace_count"]) else F
    dur = float(r["typing_duration_sec"])
    t_stream = (max(times) - min(times)) if len(times) > 1 else np.nan
    iki = np.diff(times) if len(times) > 1 else np.array([])
    INF = msd
    C = max(typed - INF - IF, 0)
    tot = C + INF + IF

    def rate(sec, k):  # chars per minute helper
        return k / (sec / 60) if sec and sec > 0 else np.nan

    return dict(
        len_P=len(P), len_T=len(T), words_P=len(P.split()), msd=msd,
        sub=sub, ins=ins, omit=om, sub_pairs=";".join(pairs),
        exact_match=int(P == T),
        seconds_stream=t_stream, seconds_trial=dur,
        WPM=(len(T) - 1) / t_stream * 12 if t_stream and t_stream > 0 else np.nan,
        WPM_trial=(len(T) - 1) / dur * 12 if dur > 0 else np.nan,
        CPM_with_error=rate(t_stream, len(T)),
        CPM_error_free=rate(t_stream, max(len(T) - msd, 0)),
        error_rate=msd / max(len(P), len(T), 1) * 100,
        entry_accuracy=100 - msd / max(len(P), len(T), 1) * 100,
        IF=IF, CF=CF, F=F_log, INF=INF,
        correction_efficiency=(IF / F_log * 100) if F_log > 0 else np.nan,
        conscientiousness=(IF / (IF + INF) * 100) if (IF + INF) > 0 else np.nan,
        TER=(INF + IF) / tot * 100 if tot else np.nan,
        CER=IF / tot * 100 if tot else np.nan,
        UER=INF / tot * 100 if tot else np.nan,
        keystrokes=len(times), KSPC=len(times) / max(len(T), 1),
        bs_per_char=F_log / max(len(T), 1),
        iki_mean=iki.mean() if len(iki) else np.nan,
        iki_median=np.median(iki) if len(iki) else np.nan,
        iki_max=iki.max() if len(iki) else np.nan,
        long_pauses_10s=int((iki > 10).sum()),
        lead_out_sec=dur - max(times) if times else np.nan,
        stream_consistent=int(buf.strip() == T),
        stream_dist=lev_ops(buf.strip(), T)[0],
        bs_log_matches=int(F == F_log),
    )


# ---------------------------------------------------------------- main
def main():
    os.makedirs(OUT, exist_ok=True)
    frames = []
    for f in sorted(glob.glob(os.path.join(ROOT, "**", "*.csv"), recursive=True)):
        d = pd.read_csv(f); d["file"] = os.path.basename(f); frames.append(d)
    raw = pd.concat(frames, ignore_index=True)
    n_all = len(raw)
    raw["participant_name"] = raw["participant_name"].astype(str).str.strip().str.upper()

    bad = raw[raw["typed_response"].isna() | raw["typing_duration_sec"].isna()]
    raw = raw.drop(bad.index).reset_index(drop=True)

    met = pd.DataFrame([trial_row(r) for _, r in raw.iterrows()])
    keep = ["file", "participant_name", "trial_number", "method", "sequence_mode",
            "keyboard_layout", "stimulus", "typed_response", "is_correct"]
    df = pd.concat([raw[keep], met], axis=1)
    df.to_csv(os.path.join(OUT, "trial_metrics.csv"), index=False)

    ok = (df["exact_match"].astype(bool) == df["is_correct"].astype(bool)).mean()
    lines = [
        f"files: {raw['file'].nunique()}   participants: {df['participant_name'].nunique()}",
        f"trials in files: {n_all}   usable: {len(df)}   dropped (no response/duration): {len(bad)}",
        *[f"  dropped -> {r.file} trial {r.trial_number}" for r in bad.itertuples()],
        f"exact_match agrees with logged is_correct: {ok*100:.1f}%",
        f"backspace_count equals <BS> tokens in log: {df['bs_log_matches'].mean()*100:.1f}%",
        f"keystroke log replays to final text: {df['stream_consistent'].mean()*100:.1f}% of trials",
        "  per participant:",
        *[f"    {k:15s} {v*100:5.1f}%" for k, v in df.groupby('participant_name')['stream_consistent'].mean().items()],
    ]
    txt = "\n".join(lines)
    open(os.path.join(OUT, "data_quality.txt"), "w").write(txt)
    print(txt)
    cols = ["WPM", "CPM_with_error", "CPM_error_free", "error_rate", "entry_accuracy",
            "correction_efficiency", "conscientiousness", "TER", "CER", "UER"]
    print("\n", df[[c for c in cols if c in df]].describe().T.round(2).to_string())
    return df


if __name__ == "__main__":
    main()
