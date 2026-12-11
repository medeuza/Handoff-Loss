import argparse
import json
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt 
import numpy as np
import pandas as pd 

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from handoff import config, lexical as lx, pipeline, scenarios 
from handoff.analysis import (CLEAN, FAULT, NICE, VERIFY, add_flags, boot_ci, cohen_kappa, 
                              finals, fmt_ci, holm, hop_table, impossible_returns, override_missing,
                              paired_test, scenario_means, trajectory)


C = ["#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac", "#008a17", "#6a4ce2", "#ec4647"]
INK, INK2, GRID, NEUTRAL = "#191919", "#666666", "#e6e6e6", "#c9c9c9"
plt.rcParams.update({
    "font.size": 9, "axes.edgecolor": INK2, "axes.labelcolor": INK, "xtick.color": INK2,
    "ytick.color": INK2, "axes.spines.top": False, "axes.spines.right": False,
    "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.6, "axes.axisbelow": True,
    "legend.frameon": False, "figure.dpi": 110, "savefig.dpi": 220, "savefig.bbox": "tight",
    "text.color": INK, "axes.titlesize": 10, "axes.titleweight": "bold",
})
MODEL_NICE = {"haiku": "Claude Haiku 5.5", "llama8b": "Llama 3.1 8B"}


def model_order(models):
    known = [m for m in config.PIPELINE_MODELS if m in models]
    return known + sorted(m for m in models if m not in known)


def md_table(df: pd.DataFrame) -> str:
    cols = list(df.columns)
    out = ["| " + " | ".join(map(str, cols)) + " |", "|" + "---|" * len(cols)]
    for _, r in df.iterrows():
        out.append("| " + " | ".join("" if pd.isna(v) else str(v) for v in r.values) + " |")
    return "\n".join(out)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs", type=Path, default=config.RESULTS / "runs.jsonl")
    ap.add_argument("--judgments", type=Path, default=config.RESULTS / "judgments_judge1.csv")
    ap.add_argument("--judgments2", type=Path, default=config.RESULTS / "judgments_judge2.csv")
    ap.add_argument("--scen-dir", type=Path, default=config.SCEN_DIR)
    ap.add_argument("--out", type=Path, default=config.RESULTS)
    ap.add_argument("--no-override", action="store_true",
                    help="use raw judge labels (no lexical override of 'missing')")
    args = ap.parse_args()
    tdir, fdir = args.out / "tables", args.out / "figures"
    tdir.mkdir(parents=True, exist_ok=True)
    fdir.mkdir(parents=True, exist_ok=True)

    raw_runs = pipeline.read_jsonl(args.runs)
    runs = pd.DataFrame([{k: v for k, v in r.items() if k != "stages"} for r in raw_runs])
    raw_j = pd.read_csv(args.judgments)
    noise_raw = impossible_returns(raw_j, ["multi_free", "multi_json", "multi_ledger"])
    if args.no_override:
        df, n_over = add_flags(raw_j.assign(label_raw=raw_j["label"])), 0
    else:
        j, n_over = override_missing(raw_j)
        df = add_flags(j)
    scs = {s["id"]: s for s in scenarios.load_all(None, args.scen_dir)}
    models = model_order(df["model"].unique())
    md = ["# Results tables\n", f"Scenarios: {df['scenario'].nunique()}, models: {models}, "
          f"judgment rows: {len(df)}, unlabeled: {int(df['label'].isna().sum())}\n",
          f"Judge 'missing' overridden to 'correct' (lexical fact whose value string is in the text, "
          f"superseded value absent): {n_over} rows" + (" (override disabled)" if args.no_override else "") + "\n"]
    noise_raw.to_csv(tdir / "t2b_impossible_returns.csv", index=False)
    md += ["## T2b. Impossible returns in pipelines (raw judge labels). The next agent sees only the "
           "previous message, so 'not correct -> correct' is mostly judge noise: a noise floor for per-hop loss\n",
           md_table(noise_raw), ""]

  
    t1 = pipeline_table = None
    from handoff.analysis import table_final
    t1 = table_final(df, runs, CLEAN + VERIFY)
    t1.to_pickle(tdir / "t1_final.pkl")
    show = pd.DataFrame({
        "model": t1["model"], "condition": t1["condition"].map(NICE),
        "fact recall % [95% CI]": [fmt_ci(*x) for x in t1["recall"]],
        "distorted %": [f"{100 * x[0]:.1f}" for x in t1["distorted"]],
        "partial %": (100 * t1["partial"]).round(1), "missing %": (100 * t1["missing"]).round(1),
        "calls": t1["calls"].round(1), "tokens/scenario": t1["tokens"].round(0).astype(int),
        "$ per 100 scenarios": (100 * t1["cost_usd"]).round(3),
    })
    show.to_csv(tdir / "t1_final.csv", index=False)
    md += ["## T1. Fact recall in the final deliverable\n", md_table(show), ""]


    hop_conds = ["staged", "multi_free", "multi_json", "multi_ledger"]
    t2 = hop_table(df, hop_conds)
    t2_show = t2.copy()
    t2_show["condition"] = t2_show["condition"].map(NICE)
    for c in t2_show.columns[2:]:
        t2_show[c] = (100 * t2_show[c]).round(1)
    t2_show.to_csv(tdir / "t2_hops.csv", index=False)
    md += ["## T2. Retention after each hop, per-hop loss P(lost at k | correct at k-1), "
           "and resurrection P(correct at k | not correct at k-1), %\n", md_table(t2_show), ""]

    f = finals(df)
    t3 = (f[f["condition"].isin(CLEAN + VERIFY)]
          .groupby(["model", "type", "condition"])["correct"].mean().unstack("condition"))
    t3 = t3[[c for c in CLEAN + VERIFY if c in t3.columns]]
    t3 = t3.reindex(pd.MultiIndex.from_product([models, config.FACT_TYPES]), axis=0)
    (100 * t3).round(1).to_csv(tdir / "t3_by_type.csv")
    t3s = (100 * t3).round(0).reset_index().rename(columns={"level_0": "model", "level_1": "type", **NICE})
    md += ["## T3. Final recall by fact type, %\n", md_table(t3s), ""]


    t3d = (f[f["condition"].isin(CLEAN)].groupby(["model", "type"])[["distorted", "partial", "missing"]]
           .mean().mul(100).round(1).reset_index())
    md += ["## T3b. Final-stage error profile by fact type (clean conditions pooled), %\n", md_table(t3d), ""]

    df["pos_bin"] = pd.cut(df["pos"], [-0.01, 1 / 3, 2 / 3, 1.01], labels=["start", "middle", "end"])
    t4 = (df[df["condition"].isin(["single", "multi_free", "multi_json", "multi_ledger"])
             & (df["stage"].isin(["h1", "final"]))]
          .groupby(["model", "condition", "stage", "pos_bin"], observed=True)["correct"].mean()
          .unstack("pos_bin").mul(100).round(1).reset_index())
    t4["condition"] = t4["condition"].map(NICE)
    md += ["## T4. Recall by position of the fact in the source (tercile), %\n", md_table(t4), ""]

    pairs = [("staged", "single"), ("multi_free", "single"), ("multi_free", "staged"),
             ("multi_json", "multi_free"), ("multi_ledger", "multi_free"), ("multi_ledger", "multi_json"),
             ("multi_ledger", "single"),
             ("single_verify", "single"), ("multi_free_verify", "multi_free"),
             ("multi_ledger_verify", "multi_ledger"), ("multi_free_verify", "single")]
    rows = []
    for m in models:
        fm = f[f["model"] == m]
        per = {c: scenario_means(fm[fm["condition"] == c], "correct") for c in fm["condition"].unique()}
        for a, b in pairs:
            if a in per and b in per:
                t = paired_test(per[a], per[b])
                rows.append({"model": m, "A": NICE[a], "B": NICE[b],
                             "A - B (pp) [95% CI]": f"{100 * t['diff']:+.1f} [{100 * t['lo']:+.1f}, {100 * t['hi']:+.1f}]",
                             "p (sign-flip)": f"{t['p']:.4f}", "n scen": t["n"]})
    t5 = pd.DataFrame(rows)
    t5["p Holm (22 tests)"] = [f"{x:.4f}" for x in holm(t5["p (sign-flip)"].astype(float))]
    t5 = t5.rename(columns={"p Holm (22 tests)": f"p Holm ({len(t5)} tests)"})
    t5.to_csv(tdir / "t5_paired.csv", index=False)
    md += ["## T5. Paired differences in final recall (scenario-level), percentage points; p adjusted with Holm over all rows\n", md_table(t5), ""]

    rows = []
    runs_by_id = {r["run_id"]: r for r in raw_runs}
    for m in models:
        for vc in VERIFY:
            g = df[(df["model"] == m) & (df["condition"] == vc)]
            if g.empty:
                continue
            w = g.pivot_table(index=["scenario", "fact"], columns="stage", values="correct", aggfunc="first")
            if "final" not in w or "final_v" not in w:
                continue
            base_ok = w["final"] == 1
            rr = [runs_by_id[f"{m}|{vc}|{s}"] for s in g["scenario"].unique()]
            n_issues = [next(s for s in r["stages"] if s["stage"] == "verifier").get("n_issues", 0) for r in rr]
            revised = [not next(s for s in r["stages"] if s["stage"] == "final_v").get("unchanged", False) for r in rr]
            base = vc.replace("_verify", "")
            extra = (runs[(runs.model == m) & (runs.condition == vc)]["cost"].mean()
                     - runs[(runs.model == m) & (runs.condition == base)]["cost"].mean())
            extra_tok = ((runs[(runs.model == m) & (runs.condition == vc)][["prompt_tokens", "completion_tokens"]].sum(axis=1)).mean()
                         - (runs[(runs.model == m) & (runs.condition == base)][["prompt_tokens", "completion_tokens"]].sum(axis=1)).mean())
            rows.append({
                "model": m, "condition": NICE[vc],
                "recall before %": round(100 * w["final"].mean(), 1),
                "recall after %": round(100 * w["final_v"].mean(), 1),
                "repaired (of lost) %": round(100 * (w.loc[~base_ok, "final_v"] == 1).mean(), 1),
                "regressed (of kept) %": round(100 * (w.loc[base_ok, "final_v"] == 0).mean(), 1),
                "issues / run": round(float(np.mean(n_issues)), 2),
                "runs revised %": round(100 * float(np.mean(revised)), 1),
                "extra tokens": int(round(extra_tok)),
                "extra $ /100 scen": round(100 * extra, 3),
            })
    t6 = pd.DataFrame(rows)
    t6.to_csv(tdir / "t6_verifier.csv", index=False)
    md += ["## T6. What the verifier does\n", md_table(t6), ""]

    # ------------------------------------------------------------------ T7 fault injection
    # Формы правильного значения, которые входят в испорченное ("Ingrid Thackeray"
    # в "Ingrid Thackeray-Ossi"), не считаем. Прогон с "утечкой" (в испорченном
    # сообщении осталась другая форма правильного значения) в процентах не учитываем.
    def good_forms(fact, corrupt):
        return [g for g in lx.fact_forms(fact) if not lx.contains(corrupt, g)]

    runs_by_id = {r["run_id"]: r for r in raw_runs}
    rows, fault_rows = [], []
    for m in models:
        for fc in FAULT:
            rr = [r for r in raw_runs if r["model"] == m and r["condition"] == fc]
            if not rr:
                continue
            inj = [r for r in rr if (r.get("fault") or {}).get("injected")]
            st_name = "final_v" if fc.endswith("verify") else "final"
            clean_cond = fc.replace("_fault", "").replace("_verify", "")
            for r in inj:
                fl = r["fault"]
                fact = next(x for x in scs[r["scenario"]]["facts"] if x["id"] == fl["fact"])
                good = good_forms(fact, fl["corrupt"])
                stages = {s["stage"]: s for s in r["stages"]}
                txt = stages[st_name]["text"]
                leak = lx.contains(stages["h1"]["text"], good)
                has_bad = lx.contains(txt, fl["corrupt"])
                has_good = lx.contains(txt, good)
                if has_bad and not has_good:
                    o = "propagated"
                elif has_good and not has_bad:
                    o = "restored"
                elif has_good and has_bad:
                    o = "both values"
                else:
                    o = "dropped"
                flagged = None
                if "verifier" in stages:
                    vt = stages["verifier"]["text"]
                    flagged = lx.contains(vt, good) or lx.contains(vt, fl["corrupt"])
                h2_bad = lx.contains(stages["h2"]["text"], fl["corrupt"])
                clean = runs_by_id.get(f"{m}|{clean_cond}|{r['scenario']}")
                clean_has = (lx.contains(next(s["text"] for s in clean["stages"] if s["stage"] == "final"), good)
                             if clean else None)
                fault_rows.append({"model": m, "condition": fc, "scenario": r["scenario"], "fact": fl["fact"],
                                   "type": fl["type"], "outcome": o, "leak": leak,
                                   "h2_has_corrupt": h2_bad, "verifier_flagged": flagged,
                                   "clean_final_has_value": clean_has})
            fr = pd.DataFrame([x for x in fault_rows if x["model"] == m and x["condition"] == fc])
            ok = fr[~fr["leak"]] if len(fr) else fr
            oc = ok["outcome"].value_counts(normalize=True).mul(100).round(1) if len(ok) else pd.Series(dtype=float)
            rows.append({"model": m, "condition": NICE[fc], "injected": f"{len(inj)}/{len(rr)}",
                         "leaks excluded": int(fr["leak"].sum()) if len(fr) else 0, "n": len(ok),
                         "corrupt value reaches planner output %": round(100 * ok["h2_has_corrupt"].mean(), 1) if len(ok) else None,
                         **{f"{k} %": oc.get(k, 0.0) for k in ["propagated", "both values", "dropped", "restored"]},
                         "value in clean deliverable % (baseline)": round(100 * ok["clean_final_has_value"].astype(float).mean(), 1) if len(ok) else None,
                         "verifier mentions fact %": (round(100 * ok["verifier_flagged"].astype(float).mean(), 1)
                                                      if len(ok) and ok["verifier_flagged"].notna().any() else None)})
    t7 = pd.DataFrame(rows)
    t7.to_csv(tdir / "t7_faults.csv", index=False)
    pd.DataFrame(fault_rows).to_csv(tdir / "t7_fault_runs.csv", index=False)
    md += ["## T7. Injected faults: fate of the corrupted value in the shipped deliverable "
           "(lexical check of the correct vs corrupted value; runs whose corrupted intake message still contains the correct value are excluded)\n", md_table(t7), ""]

    lexdf = df[df["type"].isin(config.LEXICAL_TYPES) & df["label_raw"].notna() & df["lex_key"].notna()]
    jc = lexdf["label_raw"] == "correct"
    lk = lexdf["lex_key"].astype(bool)
    val = [{"check": "judge 'correct' vs value string present (lexical types)",
            "agreement %": round(100 * (jc == lk).mean(), 1), "kappa": round(cohen_kappa(jc, lk), 3),
            "n": len(lexdf)},
           {"check": "P(value string present, given judge correct)", "agreement %": round(100 * lk[jc].mean(), 1),
            "kappa": None, "n": int(jc.sum())},
           {"check": "P(judge correct, given value string present)", "agreement %": round(100 * jc[lk].mean(), 1),
            "kappa": None, "n": int(lk.sum())},
           {"check": "supporting quote found verbatim in text", "agreement %":
               round(100 * df["quote_ok"].dropna().astype(bool).mean(), 1), "kappa": None,
            "n": int(df["quote_ok"].notna().sum())}]
    if args.judgments2.exists():
        d2 = pd.read_csv(args.judgments2)
        mm = df.assign(label=df["label_raw"]).merge(d2[["run_id", "stage", "fact", "label"]], on=["run_id", "stage", "fact"], suffixes=("", "_j2"))
        mm = mm.dropna(subset=["label", "label_j2"])
        val.append({"check": f"judge 1 vs judge 2, 4 labels", "agreement %": round(100 * (mm.label == mm.label_j2).mean(), 1),
                    "kappa": round(cohen_kappa(mm.label, mm.label_j2), 3), "n": len(mm)})
        b1, b2 = mm.label == "correct", mm.label_j2 == "correct"
        val.append({"check": "judge 1 vs judge 2, correct vs not", "agreement %": round(100 * (b1 == b2).mean(), 1),
                    "kappa": round(cohen_kappa(b1, b2), 3), "n": len(mm)})
        conf = pd.crosstab(mm.label, mm.label_j2)
        conf.to_csv(tdir / "t8_judge_confusion.csv")
        f2 = finals(add_flags(d2.rename(columns={})))
        cmp_rows = []
        for m in models:
            for c in CLEAN + VERIFY:
                a = f[(f.model == m) & (f.condition == c) & f.run_id.isin(f2.run_id)]
                b = f2[(f2.model == m) & (f2.condition == c)]
                if len(b):
                    cmp_rows.append({"model": m, "condition": NICE[c], "judge1 recall %": round(100 * (a.label_raw == "correct").mean(), 1),
                                     "judge2 recall %": round(100 * b.correct.mean(), 1), "n facts": len(b)})
        md += ["## T8b. Recall on the doubly-judged subset, judge 1 vs judge 2\n", md_table(pd.DataFrame(cmp_rows)), ""]
    t8 = pd.DataFrame(val)
    t8.to_csv(tdir / "t8_judge_validity.csv", index=False)
    md += ["## T8. Judge validity\n", md_table(t8), ""]
    cost_rows = [{"component": "pipelines (all runs)", "usd": round(runs["cost"].sum(), 2)}]
    for p in sorted(args.out.glob("judge_cost_*.json")):
        j = json.loads(p.read_text())
        cost_rows.append({"component": f"judge {j['judge']} ({j['texts']} texts)", "usd": round(j["cost_usd"], 2)})
    gen_cost = sum(s.get("gen_cost_usd", 0) or 0 for s in scs.values())
    if gen_cost:
        cost_rows.append({"component": "scenario generation", "usd": round(gen_cost, 2)})
    md += ["## Cost\n", md_table(pd.DataFrame(cost_rows)), ""]
    trunc = runs.groupby(["model", "condition"])["truncated"].mean().mul(100).round(1)
    if trunc.max() > 0:
        md += ["Runs with a truncated reply (% by model/condition, nonzero only):\n",
               md_table(trunc[trunc > 0].reset_index()), ""]

    (tdir / "summary.md").write_text("\n".join(md))
    print("\n".join(md))

    figs(df, f, t1, t2, models, fdir, raw_runs)
    _fr = pd.DataFrame(fault_rows)
    fig_faults(_fr[~_fr["leak"]] if len(_fr) else _fr, models, fdir)


def figs(df, f, t1, t2, models, fdir, raw_runs):
    n = len(models)
    fig, axes = plt.subplots(1, n, figsize=(3.6 * n, 3.0), sharey=True, squeeze=False)
    xs = [0, 1, 2, 3]
    xl = ["source", "intake\nhandoff", "planner\nhandoff", "final\ndeliverable"]
    series = [("staged", C[0]), ("multi_free", C[1]), ("multi_json", C[2]), ("multi_ledger", C[6])]
    all_ends = []
    for ax, m in zip(axes[0], models):
        ends = []
        for c, col in series:
            r = t2[(t2.model == m) & (t2.condition == c)]
            if r.empty:
                continue
            ys = [100, 100 * r.ret_h1.iloc[0], 100 * r.ret_h2.iloc[0], 100 * r.ret_final.iloc[0]]
            ax.plot(xs, ys, color=col, lw=2, marker="o", ms=4.5, mec="white", mew=1, label=NICE[c])
            ends.append([ys[-1], col])
        r = t1[(t1.model == m) & (t1.condition == "single")]
        if len(r):
            mm, lo, hi = r.recall.iloc[0]
            ax.errorbar([3], [100 * mm], yerr=[[100 * (mm - lo)], [100 * (hi - mm)]], fmt="D", color=INK,
                        ms=5, capsize=3, lw=1, label=NICE["single"], zorder=5)
        all_ends.append((ax, ends))
        ax.set_xticks(xs, xl)
        ax.set_title(MODEL_NICE.get(m, m))
        ax.set_xlim(-0.2, 3.55)
    for ax, ends in all_ends:
        ends.sort(key=lambda e: e[0])
        lo, hi = ax.get_ylim()
        ax_h_in = ax.get_position().height * fig.get_figheight()
        gap = (10.5 / 72) / ax_h_in * (hi - lo)
        pos = [e[0] for e in ends]
        for i in range(1, len(pos)):
            pos[i] = max(pos[i], pos[i - 1] + gap)
        for (v, col), y in zip(ends, pos):
            ax.annotate(f"{v:.0f}", (3, v), xytext=(3.2, y), textcoords="data", va="center",
                        fontsize=8, color=INK)
    axes[0][0].set_ylabel("planted facts conveyed correctly, %")
    h, l = axes[0][0].get_legend_handles_labels()
    fig.legend(h, l, loc="lower center", ncol=3, bbox_to_anchor=(0.5, -0.27), fontsize=8)
    fig.savefig(fdir / "f1_survival.png")
    plt.close(fig)

    conds = ["single", "staged", "multi_free", "multi_json", "multi_ledger", "multi_free_verify"]
    short = {"single": "single", "staged": "single\n3 steps", "multi_free": "multi\nfree", "multi_json": "multi\nJSON",
             "multi_ledger": "multi\nledger", "multi_free_verify": "free +\nverifier"}
    fig, axes = plt.subplots(1, n, figsize=(3.9 * n, 3.4), squeeze=False)
    from matplotlib.colors import LinearSegmentedColormap
    cmap = LinearSegmentedColormap.from_list("seqblue", ["#f4f8fd", "#cce3fd", "#84b9f3", "#338ced", "#1b64be", "#0e3d7e"])
    for ax, m in zip(axes[0], models):
        piv = (f[(f.model == m) & f.condition.isin(conds)].groupby(["type", "condition"])["correct"].mean()
               .unstack().reindex(index=config.FACT_TYPES, columns=conds) * 100)
        ax.imshow(piv.values, cmap=cmap, vmin=0, vmax=100, aspect="auto")
        for i in range(piv.shape[0]):
            for j in range(piv.shape[1]):
                v = piv.values[i, j]
                if not np.isnan(v):
                    ax.text(j, i, f"{v:.0f}", ha="center", va="center", fontsize=7.5,
                            color="white" if v > 60 else INK)
        ax.set_xticks(range(len(conds)), [short[c] for c in conds], fontsize=7.5)
        ax.set_yticks(range(len(config.FACT_TYPES)),
                      config.FACT_TYPES if ax is axes[0][0] else [""] * len(config.FACT_TYPES))
        ax.grid(False)
        ax.set_title(MODEL_NICE.get(m, m))
        for s in ax.spines.values():
            s.set_visible(False)
    fig.suptitle("Final-deliverable recall by fact type, %", fontsize=10, y=1.02)
    fig.savefig(fdir / "f2_types.png")
    plt.close(fig)

    fig, axes = plt.subplots(1, n, figsize=(3.8 * n, 3.1), squeeze=False)
    lab = {"single": "single", "staged": "single 3-step", "multi_free": "free", "multi_json": "JSON",
           "multi_ledger": "ledger", "single_verify": "single+V", "multi_free_verify": "free+V",
           "multi_ledger_verify": "ledger+V"}
    for ax, m in zip(axes[0], models):
        for _, r in t1[t1.model == m].iterrows():
            c = r.condition
            col = C[0] if c.startswith(("single", "staged")) else C[1]
            ver = c.endswith("verify")
            ax.scatter(r.tokens / 1000, 100 * r.recall[0], s=42, color="white" if ver else col,
                       edgecolor=col, linewidth=2 if ver else 1, zorder=3)
            ax.annotate(lab[c], (r.tokens / 1000, 100 * r.recall[0]), xytext=(5, 3), textcoords="offset points",
                        fontsize=7.5, color=INK)
        ax.set_xscale("log")
        from matplotlib.ticker import FixedLocator, NullLocator, FuncFormatter
        ax.xaxis.set_major_locator(FixedLocator([1, 2, 4, 8, 16, 32]))
        ax.xaxis.set_minor_locator(NullLocator())
        ax.xaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:g}"))
        x0, x1 = (t1[t1.model == m].tokens / 1000).agg(["min", "max"])
        ax.set_xlim(x0 / 1.25, x1 * 1.6)
        ax.set_xlabel("tokens per scenario (thousands, log scale)")
        ax.set_title(MODEL_NICE.get(m, m))
    axes[0][0].set_ylabel("final fact recall, %")
    from matplotlib.lines import Line2D
    hl = [Line2D([], [], marker="o", ls="", color=C[0], label="single agent"),
          Line2D([], [], marker="o", ls="", color=C[1], label="multi-agent"),
          Line2D([], [], marker="o", ls="", mfc="white", mec=INK2, mew=2, label="+ verifier")]
    fig.legend(handles=hl, loc="lower center", ncol=3, bbox_to_anchor=(0.5, -0.1), fontsize=8)
    fig.savefig(fdir / "f3_cost.png")
    plt.close(fig)

    tr = trajectory(df, ["multi_free", "multi_json", "multi_ledger"])
    cats = ["intake (h1)", "planner (h2)", "writer (final)", "recovered", "kept"]
    colors = [C[0], C[1], C[2], C[3], NEUTRAL]
    fig, axes = plt.subplots(1, n, figsize=(3.9 * n, 3.0), sharey=True, squeeze=False)
    for ax, m in zip(axes[0], models):
        t = (tr[tr.model == m].groupby("type")["first_loss"].value_counts(normalize=True).unstack()
             .reindex(index=config.FACT_TYPES[::-1], columns=cats).fillna(0) * 100)
        left = np.zeros(len(t))
        for cat, col in zip(cats, colors):
            ax.barh(range(len(t)), t[cat].values, left=left, color=col, edgecolor="white", linewidth=1,
                    height=0.72, label=cat)
            left += t[cat].values
        ax.set_yticks(range(len(t)), t.index)
        ax.set_xlim(0, 100)
        ax.set_xlabel("% of fact instances")
        ax.set_title(MODEL_NICE.get(m, m))
        ax.grid(axis="y", visible=False)
    h, l = axes[0][0].get_legend_handles_labels()
    fig.legend(h, ["lost at intake", "lost at planner", "lost at writer", "lost, then recovered", "kept throughout"],
               loc="lower center", ncol=5, bbox_to_anchor=(0.5, -0.1), fontsize=7.5)
    fig.savefig(fdir / "f4_where_lost.png")
    plt.close(fig)


def fig_faults(fr, models, fdir):
    if fr.empty:
        return
    cats = ["propagated", "both values", "dropped", "restored"]
    colors = [C[1], C[3], NEUTRAL, C[0]]
    order = ["multi_free_fault", "multi_free_fault_verify", "multi_ledger_fault", "multi_ledger_fault_verify"]
    lab = {"multi_free_fault": "free text", "multi_free_fault_verify": "free text + verifier",
           "multi_ledger_fault": "fact ledger", "multi_ledger_fault_verify": "fact ledger + verifier"}
    n = len(models)
    fig, axes = plt.subplots(1, n, figsize=(3.9 * n, 2.3), sharey=True, squeeze=False)
    for ax, m in zip(axes[0], models):
        t = (fr[fr.model == m].groupby("condition")["outcome"].value_counts(normalize=True).unstack()
             .reindex(index=order[::-1], columns=cats).fillna(0) * 100)
        left = np.zeros(len(t))
        for cat, col in zip(cats, colors):
            ax.barh(range(len(t)), t[cat].values, left=left, color=col, edgecolor="white", linewidth=1,
                    height=0.7, label=cat)
            left += t[cat].values
        ax.set_yticks(range(len(t)), [lab[c] for c in t.index])
        ax.set_xlim(0, 100)
        ax.set_xlabel("% of runs with an injected wrong value")
        ax.set_title(MODEL_NICE.get(m, m))
        ax.grid(axis="y", visible=False)
    h, l = axes[0][0].get_legend_handles_labels()
    fig.legend(h, ["wrong value shipped", "wrong and correct value both shipped", "value dropped",
                   "correct value restored"], loc="lower center", ncol=4, bbox_to_anchor=(0.5, -0.16), fontsize=7.5)
    fig.savefig(fdir / "f5_faults.png")
    plt.close(fig)


if __name__ == "__main__":
    main()
