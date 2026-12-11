import argparse
import sys
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from handoff import config, llm, scenarios  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=48)
    ap.add_argument("--model", default=config.GENERATOR_MODEL)
    ap.add_argument("--workers", type=int, default=8)
    ap.add_argument("--out", type=Path, default=config.SCEN_DIR)
    ap.add_argument("--fallback", action="store_true",
                    help="go straight to the low-reasoning fallback (for ids that failed before)")
    args = ap.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    config.SCEN_DIR = args.out
    scenarios.SCEN_DIR = args.out

    todo = [s for s in scenarios.plan(args.n) if not (args.out / f"{s['id']}.json").exists()]
    print(f"{len(todo)} scenarios to generate with {args.model}")
    failed = []
    with ThreadPoolExecutor(args.workers) as ex:
        gen = scenarios.generate_fallback if args.fallback else scenarios.generate_one
        futs = {ex.submit(gen, s, args.model): s for s in todo}
        for fu in as_completed(futs):
            s = futs[fu]
            try:
                sc = fu.result()
                scenarios.save(sc)
                print(f"  {sc['id']} ok  attempts={sc['attempts']} words={sc['n_words']}  "
                      f"spent=${llm.spent():.2f}  {sc['title']}")
            except Exception as e:
                failed.append(s["id"])
                print(f"  {s['id']} FAILED: {e}")
    print(f"done; failed: {failed}; spent ${llm.spent():.2f}")


if __name__ == "__main__":
    main()
