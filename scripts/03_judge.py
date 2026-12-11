import argparse
import json
import random
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from handoff import config, judge, llm, pipeline, scenarios  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--judge", default=config.JUDGE_MODEL)
    ap.add_argument("--name", default="judge1")
    ap.add_argument("--runs", type=Path, default=config.RESULTS / "runs.jsonl")
    ap.add_argument("--scen-dir", type=Path, default=config.SCEN_DIR)
    ap.add_argument("--sample", type=float, default=1.0, help="fraction of distinct texts to judge")
    ap.add_argument("--workers", type=int, default=12)
    ap.add_argument("--out-dir", type=Path, default=config.RESULTS)
    ap.add_argument("--skip-conditions", nargs="*", default=[c for c in pipeline.CONDITIONS if "fault" in c],
                    help="conditions not sent to the judge (fault runs are scored lexically in 04_analyze)")
    args = ap.parse_args()

    scs = {s["id"]: s for s in scenarios.load_all(None, args.scen_dir)}
    runs = pipeline.read_jsonl(args.runs)

    # items: (run, stage). Identical texts of one scenario are judged once.
    items = [(r, s) for r in runs if r["condition"] not in args.skip_conditions
             for s in r["stages"] if s["stage"] in judge.JUDGED_STAGES]
    texts = sorted({(r["scenario"], s["text"]) for r, s in items})
    if args.sample < 1.0:
        rng = random.Random(0)
        texts = rng.sample(texts, int(round(len(texts) * args.sample)))
    keep = set(texts)
    print(f"{len(items)} stage texts, {len(texts)} distinct to judge with {args.judge}")

    results, cost = {}, 0.0
    t0 = time.time()
    with ThreadPoolExecutor(args.workers) as ex:
        futs = {ex.submit(judge.judge_text, txt, scs[sid]["facts"], args.judge): (sid, txt) for sid, txt in texts}
        for i, fu in enumerate(as_completed(futs), 1):
            results[futs[fu]], c = fu.result()
            cost += c
            if i % 50 == 0 or i == len(futs):
                print(f"  {i}/{len(futs)}  {time.time() - t0:.0f}s  spent=${llm.spent():.2f}", flush=True)

    rows = []
    for r, s in items:
        key = (r["scenario"], s["text"])
        if key not in keep:
            continue
        sc = scs[r["scenario"]]
        fault = r.get("fault") or {}
        for f, j in zip(sc["facts"], results[key]):
            is_fault = bool(fault.get("injected")) and fault.get("fact") == f["id"]
            lex = judge.lexical_flags(s["text"], f, fault.get("corrupt") if is_fault else None)
            rows.append({
                "run_id": r["run_id"], "model": r["model"], "condition": r["condition"],
                "scenario": r["scenario"], "domain": sc["domain"], "format": sc["format"],
                "stage": s["stage"], "fact": f["id"], "type": f["type"], "pos": f.get("pos"),
                "label": j["label"], "quote": j["quote"], "quote_ok": j["quote_ok"],
                "judge_error": j["judge_error"], "is_fault_fact": is_fault, **lex,
                "judge": args.judge,
            })
    df = pd.DataFrame(rows)
    out = args.out_dir / f"judgments_{args.name}.csv"
    df.to_csv(out, index=False)
    (args.out_dir / f"judge_cost_{args.name}.json").write_text(json.dumps(
        {"judge": args.judge, "texts": len(texts), "cost_usd": cost}, indent=1))
    print(f"wrote {len(df)} rows to {out}; unlabeled={df['label'].isna().sum()}; "
          f"judge cost ${cost:.2f} (spent now ${llm.spent():.2f})")


if __name__ == "__main__":
    main()
