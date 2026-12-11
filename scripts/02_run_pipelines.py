import argparse
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from handoff import config, llm, pipeline, scenarios  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--models", nargs="+", default=list(config.PIPELINE_MODELS))
    ap.add_argument("--conditions", nargs="+", default=pipeline.CONDITIONS)
    ap.add_argument("--limit", type=int, default=None, help="first N scenarios only")
    ap.add_argument("--workers", type=int, default=12)
    ap.add_argument("--scen-dir", type=Path, default=config.SCEN_DIR)
    ap.add_argument("--out", type=Path, default=config.RESULTS / "runs.jsonl")
    args = ap.parse_args()

    scs = scenarios.load_all(args.limit, args.scen_dir)
    models = [(m, config.PIPELINE_MODELS.get(m, m)) for m in args.models]
    print(f"{len(scs)} scenarios x {len(models)} models x {len(args.conditions)} conditions")

    def job(sc, mkey, mid):
        # conditions run in a fixed order inside one job so that shared prefixes hit the cache;
        # a condition that fails (after the client's retries) is reported and skipped
        out, errs = [], []
        for c in args.conditions:
            try:
                out.append(pipeline.run_condition(sc, mkey, mid, c))
            except Exception as e:
                errs.append((c, str(e)[:300]))
        return out, errs

    records, failed = [], []
    t0 = time.time()
    with ThreadPoolExecutor(args.workers) as ex:
        futs = {ex.submit(job, sc, mk, mid): (mk, sc["id"]) for mk, mid in models for sc in scs}
        for i, fu in enumerate(as_completed(futs), 1):
            try:
                recs, errs = fu.result()
                records += recs
                for c, e in errs:
                    failed.append((*futs[fu], c))
                    print(f"  FAILED {futs[fu]} {c}: {e}")
            except Exception as e:
                failed.append(futs[fu])
                print(f"  FAILED {futs[fu]}: {e}")
            if i % 5 == 0 or i == len(futs):
                print(f"  {i}/{len(futs)} jobs  {time.time() - t0:.0f}s  spent=${llm.spent():.2f}", flush=True)

    records.sort(key=lambda r: r["run_id"])
    args.out.parent.mkdir(parents=True, exist_ok=True)
    pipeline.to_jsonl(records, args.out)
    print(f"wrote {len(records)} runs to {args.out}; failed jobs: {failed}; spent ${llm.spent():.2f}")
    if failed:
        sys.exit(1)


if __name__ == "__main__":
    main()
