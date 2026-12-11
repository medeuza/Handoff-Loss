from __future__ import annotations


import numpy as np
import pandas as pd

STAGE_ORDER = ["h1", "h2", "final", "final_v"]
CLEAN = ["single", "staged", "multi_free", "multi_json", "multi_ledger"]
VERIFY = ["single_verify", "multi_free_verify", "multi_ledger_verify"]
FAULT = ["multi_free_fault", "multi_free_fault_verify", "multi_ledger_fault", "multi_ledger_fault_verify"]
NICE = {
    "single": "Single agent (1 call)",
    "staged": "Single agent, 3 steps",
    "multi_free": "Multi-agent: free text",
    "multi_json": "Multi-agent: JSON schema",
    "multi_ledger": "Multi-agent: fact ledger",
    "single_verify": "Single + verifier",
    "multi_free_verify": "Free text + verifier",
    "multi_ledger_verify": "Fact ledger + verifier",
    "multi_free_fault": "Free text, fault injected",
    "multi_free_fault_verify": "Free text, fault + verifier",
    "multi_ledger_fault": "Fact ledger, fault injected",
    "multi_ledger_fault_verify": "Fact ledger, fault + verifier",
}


def final_stage(condition: str) -> str:
    return "final_v" if condition.endswith("verify") else "final"


def add_flags(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df["correct"] = (df["label"] == "correct").astype(float)
    df["distorted"] = (df["label"] == "distorted").astype(float)
    df["partial"] = (df["label"] == "partial").astype(float)
    df["missing"] = (df["label"] == "missing").astype(float)
    df.loc[df["label"].isna(), ["correct", "distorted", "partial", "missing"]] = np.nan
    return df


def finals(df: pd.DataFrame) -> pd.DataFrame:
    """Rows of the deliverable each condition actually ships."""
    fs = df["condition"].map(final_stage)
    return df[df["stage"] == fs]


def scenario_means(df: pd.DataFrame, col: str) -> pd.Series:
    return df.groupby("scenario")[col].mean()


def boot_ci(per_scen: pd.Series | np.ndarray, B: int = 4000, seed: int = 0, alpha: float = 0.05):
    x = np.asarray(per_scen, dtype=float)
    x = x[~np.isnan(x)]
    if len(x) == 0:
        return (np.nan, np.nan, np.nan)
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, len(x), size=(B, len(x)))
    bs = x[idx].mean(axis=1)
    return (x.mean(), np.quantile(bs, alpha / 2), np.quantile(bs, 1 - alpha / 2))


def paired_test(a: pd.Series, b: pd.Series, B: int = 4000, seed: int = 0):
    """Per-scenario paired difference a-b: mean, bootstrap CI, sign-flip permutation p."""
    j = pd.concat([a, b], axis=1, keys=["a", "b"]).dropna()
    d = (j["a"] - j["b"]).to_numpy()
    if len(d) == 0:
        return dict(diff=np.nan, lo=np.nan, hi=np.nan, p=np.nan, n=0)
    m, lo, hi = boot_ci(d, B, seed)
    rng = np.random.default_rng(seed + 1)
    signs = rng.choice([-1.0, 1.0], size=(20000, len(d)))
    null = np.abs((signs * d).mean(axis=1))
    p = (np.sum(null >= abs(d.mean()) - 1e-12) + 1) / (len(null) + 1)
    return dict(diff=m, lo=lo, hi=hi, p=p, n=len(d))


def holm(pvals) -> np.ndarray:
    """Поправка Холма на множественные сравнения (семейство = все переданные p)."""
    p = np.asarray(pvals, dtype=float)
    n = len(p)
    out = np.empty(n)
    running = 0.0
    for i, k in enumerate(np.argsort(p)):
        running = max(running, (n - i) * p[k])
        out[k] = min(1.0, running)
    return out


def override_missing(df: pd.DataFrame) -> tuple[pd.DataFrame, int]:
    """Судья сказал 'missing', но значение (число, дата, имя) есть в тексте,
    а устаревшего значения нет: считаем факт переданным. Исходная метка в label_raw."""
    df = df.copy()
    df["label_raw"] = df["label"]
    lex = df["lex_key"].astype("boolean").fillna(False)
    stale = df["lex_stale"].astype("boolean").fillna(False)
    m = (df["label"] == "missing") & lex & ~stale
    df.loc[m, "label"] = "correct"
    df["overridden"] = m
    return df, int(m.sum())


def impossible_returns(df: pd.DataFrame, conditions) -> pd.DataFrame:
    """В конвейере агент видит только предыдущее сообщение, поэтому факт, который
    был потерян на шаге k-1 и снова верен на шаге k, — в основном шум судьи."""
    sub = df[df["condition"].isin(conditions) & df["stage"].isin(["h1", "h2", "final"])]
    w = sub.pivot_table(index=["model", "condition", "scenario", "fact"], columns="stage",
                        values="label", aggfunc="first")
    rows = []
    for (m, c), g in w.groupby(level=["model", "condition"]):
        r = {"model": m, "condition": c}
        for a, b in [("h1", "h2"), ("h2", "final")]:
            nc = g[g[a] != "correct"]
            r[f"{a}->{b}: not correct -> correct %"] = round(100 * (nc[b] == "correct").mean(), 1) if len(nc) else None
            r[f"{a}->{b}: n"] = len(nc)
        mis = g[g["h1"] == "missing"]
        r["h1 missing -> final correct"] = int((mis["final"] == "correct").sum())
        rows.append(r)
    return pd.DataFrame(rows)


def fmt_ci(m, lo, hi, pct=True):
    if np.isnan(m):
        return "-"
    if pct:
        return f"{100 * m:.1f} [{100 * lo:.1f}, {100 * hi:.1f}]"
    return f"{m:.3f} [{lo:.3f}, {hi:.3f}]"


def table_final(df: pd.DataFrame, runs: pd.DataFrame, conditions) -> pd.DataFrame:
    """Final-deliverable fact recall / distortion with CIs, and cost per scenario."""
    f = finals(df)
    rows = []
    for (m, c), g in f[f["condition"].isin(conditions)].groupby(["model", "condition"]):
        r = runs[(runs["model"] == m) & (runs["condition"] == c)]
        rows.append({
            "model": m, "condition": c,
            "recall": boot_ci(scenario_means(g, "correct")),
            "distorted": boot_ci(scenario_means(g, "distorted")),
            "partial": g["partial"].mean(), "missing": g["missing"].mean(),
            "calls": r["calls"].mean(),
            "tokens": (r["prompt_tokens"] + r["completion_tokens"]).mean(),
            "cost_usd": r["cost"].mean(),
            "n_scen": g["scenario"].nunique(),
        })
    out = pd.DataFrame(rows)
    out["_o"] = out["condition"].map({c: i for i, c in enumerate(conditions)})
    return out.sort_values(["model", "_o"]).drop(columns="_o")


def hop_table(df: pd.DataFrame, conditions) -> pd.DataFrame:
    """Retention at each stage and per-hop transmission P(correct_k | correct_{k-1})."""
    rows = []
    sub = df[df["condition"].isin(conditions) & df["stage"].isin(["h1", "h2", "final"])]
    wide = sub.pivot_table(index=["model", "condition", "scenario", "fact"], columns="stage",
                           values="correct", aggfunc="first")
    for (m, c), g in wide.groupby(level=["model", "condition"]):
        rec = {"model": m, "condition": c}
        prev = None
        for st in ["h1", "h2", "final"]:
            if st not in g:
                continue
            rec[f"ret_{st}"] = g[st].mean()
            if prev is None:
                rec[f"loss_{st}"] = 1 - g[st].mean()
            else:
                ok = g[g[prev] == 1]
                bad = g[g[prev] == 0]
                rec[f"loss_{st}"] = 1 - ok[st].mean() if len(ok) else np.nan
                rec[f"resurrect_{st}"] = bad[st].mean() if len(bad) else np.nan
            prev = st
        rows.append(rec)
    return pd.DataFrame(rows)


def trajectory(df: pd.DataFrame, conditions) -> pd.DataFrame:
    """Where each fact was first lost: h1 / h2 / final / kept / recovered."""
    sub = df[df["condition"].isin(conditions) & df["stage"].isin(["h1", "h2", "final"])]
    wide = sub.pivot_table(index=["model", "condition", "scenario", "fact", "type"], columns="stage",
                           values="correct", aggfunc="first").reset_index()

    def cat(r):
        seq = [r.get("h1"), r.get("h2"), r.get("final")]
        if any(pd.isna(x) for x in seq):
            return np.nan
        if all(x == 1 for x in seq):
            return "kept"
        if seq[2] == 1:
            return "recovered"
        for name, x in zip(["intake (h1)", "planner (h2)", "writer (final)"], seq):
            if x == 0:
                return name
    wide["first_loss"] = wide.apply(cat, axis=1)
    return wide


def cohen_kappa(a, b) -> float:
    a = pd.Series(a).astype(str).to_numpy()
    b = pd.Series(b).astype(str).to_numpy()
    cats = sorted(set(a) | set(b))
    if len(a) == 0:
        return np.nan
    po = np.mean(a == b)
    pe = sum(np.mean(a == c) * np.mean(b == c) for c in cats)
    return (po - pe) / (1 - pe) if pe < 1 else 1.0
