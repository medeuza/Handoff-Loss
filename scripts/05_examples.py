import argparse
import random
import re
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from handoff import config, lexical as lx, pipeline, scenarios

HOPS = [("source", "h1"), ("h1", "h2"), ("h2", "final")]


def sentence_with(text: str, forms: list[str], width: int = 320) -> str:
    """The sentence (or line) of `text` that contains one of `forms`."""
    for chunk in re.split(r"(?<=[.!?])\s+|\n+", text or ""):
        if lx.contains(chunk, forms):
            c = " ".join(chunk.split())
            return c if len(c) <= width else c[:width] + " ..."
    return "(not found)"


def block(title, rows):
    out = [f"### {title}", ""]
    if not rows:
        return out + ["_no cases_", ""]
    for r in rows:
        out += [f"- **{r['where']}**", f"  - fact ({r['type']}): {r['statement']}"]
        out += [f"  - {k}: {v}" for k, v in r["detail"]]
        out.append("")
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--per-cell", type=int, default=3)
    ap.add_argument("--runs", type=Path, default=config.RESULTS / "runs.jsonl")
    ap.add_argument("--judgments", type=Path, default=config.RESULTS / "judgments_judge1.csv")
    ap.add_argument("--scen-dir", type=Path, default=config.SCEN_DIR)
    ap.add_argument("--out", type=Path, default=config.RESULTS / "examples.md")
    args = ap.parse_args()

    rng = random.Random(0)
    scs = {s["id"]: s for s in scenarios.load_all(None, args.scen_dir)}
    facts = {(sid, f["id"]): f for sid, s in scs.items() for f in s["facts"]}
    runs = {r["run_id"]: r for r in pipeline.read_jsonl(args.runs)}
    df = pd.read_csv(args.judgments)
    lab = df.set_index(["run_id", "stage", "fact"])
    models = list(dict.fromkeys(df["model"]))

    def where(r, extra=""):
        return f"{r['model']} / {r['condition']} / {r['scenario']}{extra}"

    def pick(rows):
        rows = list(rows)
        rng.shuffle(rows)
        return rows[:args.per_cell]

    md = ["# Qualitative examples", "",
          "Automatically sampled (seed 0) from the judged runs; quotes are the judge's evidence.", ""]

    md += ["## Facts lost at a hand-off (free-text pipeline)", ""]
    for m in models:
        for prev, cur in HOPS:
            cases = []
            sub = df[(df.model == m) & (df.condition == "multi_free") & (df.stage == cur)]
            for _, x in sub.iterrows():
                was = "correct" if prev == "source" else lab["label"].get((x.run_id, prev, x.fact))
                if was == "correct" and x.label in ("missing", "distorted"):
                    f = facts[(x.scenario, x.fact)]
                    q_prev = "(source)" if prev == "source" else lab["quote"].get((x.run_id, prev, x.fact))
                    cases.append({"where": where(x, f", {prev} -> {cur}: {x.label}"), "type": x.type,
                                  "statement": f["statement"],
                                  "detail": [(f"{prev} said", q_prev), (f"{cur} says", x.quote if isinstance(x.quote, str) else "-")]})
            md += block(f"{m}: lost between {prev} and {cur} ({len(cases)} cases)", pick(cases))

    md += ["## Distorted facts in shipped deliverables", ""]
    for m in models:
        sub = df[(df.model == m) & (df.label == "distorted")
                 & (df.stage == df.condition.map(lambda c: "final_v" if "verify" in c else "final"))
                 & ~df.condition.str.contains("fault")]
        cases = [{"where": where(x), "type": x.type, "statement": facts[(x.scenario, x.fact)]["statement"],
                  "detail": [("deliverable says", x.quote)]} for _, x in sub.iterrows()]
        md += block(f"{m}: distorted ({len(cases)} cases)", pick(cases))

    md += ["## Injected wrong values that reached the deliverable", ""]
    for m in models:
        cases = []
        for r in runs.values():
            fl = r.get("fault") or {}
            if r["model"] != m or not fl.get("injected") or "verify" in r["condition"]:
                continue
            final = pipeline.stage_text(r, "final")
            if lx.contains(final, [fl["corrupt"]]):
                f = facts[(r["scenario"], fl["fact"])]
                both = lx.contains(final, lx.fact_forms(f))
                cases.append({"where": where(r, f" ({'both values' if both else 'wrong value only'})"),
                              "type": fl["type"], "statement": f["statement"],
                              "detail": [("injected", f"{fl['key']} -> {fl['corrupt']}"),
                                         ("deliverable", sentence_with(final, [fl["corrupt"]]))]})
        md += block(f"{m}: propagated ({len(cases)} cases)", pick(cases))

    md += ["## Facts broken by the verify-and-revise step", ""]
    for m in models:
        cases = []
        sub = df[(df.model == m) & (df.stage == "final_v") & df.condition.str.contains("verify")]
        for _, x in sub.iterrows():
            before = lab["label"].get((x.run_id, "final", x.fact))
            if before == "correct" and x.label != "correct":
                cases.append({"where": where(x, f": correct -> {x.label}"), "type": x.type,
                              "statement": facts[(x.scenario, x.fact)]["statement"],
                              "detail": [("before", lab["quote"].get((x.run_id, "final", x.fact))),
                                         ("after", x.quote if isinstance(x.quote, str) else "-")]})
        md += block(f"{m}: regressions ({len(cases)} cases)", pick(cases))

    md += ["## Judge vs lexical check disagreements (lexical fact types)", ""]
    lexd = df[df.type.isin(config.LEXICAL_TYPES) & df.label.notna()]
    a = lexd[(lexd.label == "correct") & ~lexd.lex_key.astype(bool)]
    b = lexd[(lexd.label == "missing") & lexd.lex_key.astype(bool)]
    for title, sub in [("judge 'correct' but exact value absent", a), ("judge 'missing' but exact value present", b)]:
        cases = []
        for _, x in sub.iterrows():
            f = facts[(x.scenario, x.fact)]
            text = pipeline.stage_text(runs[x.run_id], x.stage)
            cases.append({"where": where(x, f", {x.stage}"), "type": x.type, "statement": f["statement"],
                          "detail": [("value", f["key"]), ("judge quote", x.quote if isinstance(x.quote, str) else "-"),
                                     ("text has", sentence_with(text, lx.fact_forms(f)))]})
        md += block(f"{title} ({len(cases)} of {len(lexd)})", pick(cases))

    args.out.write_text("\n".join(md))
    print(f"wrote {args.out}")


if __name__ == "__main__":
    main()
