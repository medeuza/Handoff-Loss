import json
import sys
from concurrent.futures import ThreadPoolExecutor
from itertools import combinations

sys.path.insert(0, ".")
from handoff import config, judge, llm, scenarios 
from handoff.analysis import cohen_kappa 

RUNS = sys.argv[1]
JUDGES = ["deepseek/deepseek-v4.1-flash-1017", "deepseek/deepseek-v4.1-flash-1017#noreason", "openai/gpt-oss-120b"]
scs = {s["id"]: s for s in scenarios.load_all(3)}
runs = [json.loads(l) for l in open(RUNS)]
texts = sorted({(r["scenario"], s["text"]) for r in runs if r["scenario"] in scs
                for s in r["stages"] if s["stage"] in judge.JUDGED_STAGES})
print(len(texts), "distinct texts")

res = {}
for jm in JUDGES:
    before = llm.spent()
    with ThreadPoolExecutor(10) as ex:
        out = list(ex.map(lambda t: judge.judge_text(t[1], scs[t[0]]["facts"], jm), texts))
    res[jm] = [x for o, _ in out for x in o]
    errs = sum(bool(x["judge_error"]) for x in res[jm])
    qok = sum(bool(x["quote_ok"]) for x in res[jm] if x["label"] in ("correct", "partial", "distorted"))
    nq = sum(1 for x in res[jm] if x["label"] in ("correct", "partial", "distorted"))
    cost = sum(c for _, c in out)
    print(f"{jm:45s} cost ${cost:.4f} (${cost / len(texts):.5f}/text)  judge_errors={errs}  quotes verified {qok}/{nq}")

lexref = []
for sid, t in texts:
    for f in scs[sid]["facts"]:
        lexref.append(judge.lexical_flags(t, f, None)["lex_key"] if f["type"] in config.LEXICAL_TYPES else None)

for jm in JUDGES:
    labs = [x["label"] for x in res[jm]]
    pairs = [(l, k) for l, k in zip(labs, lexref) if k is not None and l]
    agree = sum((l in ("correct", "partial")) == k for l, k in pairs) / len(pairs)
    miss_but_present = sum(l == "missing" and k for l, k in pairs)
    corr_but_absent = sum(l == "correct" and not k for l, k in pairs)
    dist = {L: labs.count(L) for L in config.LABELS}
    print(f"{jm:45s} lexical agreement {agree:.3f} (n={len(pairs)}), missing-but-present={miss_but_present}, "
          f"correct-but-absent={corr_but_absent}, labels={dist}")

for a, b in combinations(JUDGES, 2):
    la = [x["label"] for x in res[a]]
    lb = [x["label"] for x in res[b]]
    ok = [(x, y) for x, y in zip(la, lb) if x and y]
    k4 = cohen_kappa([x for x, _ in ok], [y for _, y in ok])
    kb = cohen_kappa([x == "correct" for x, _ in ok], [y == "correct" for _, y in ok])
    raw = sum(x == y for x, y in ok) / len(ok)
    print(f"{a.split('/')[1]:32s} vs {b.split('/')[1]:32s} raw {raw:.3f}  kappa4 {k4:.3f}  kappa(correct vs not) {kb:.3f}")
print("spent this process", round(llm.spent(), 4))
