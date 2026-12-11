from __future__ import annotations

import json

from . import lexical as lx
from . import prompts as P
from .config import (DOMAINS, FACT_TYPES, FORMATS, GENERATOR_MODEL, GENERATOR_OPTS,
                     GENERATOR_OPTS_FALLBACK, LEXICAL_TYPES, SCEN_DIR)
from .llm import chat, parse_json


def plan(n: int) -> list[dict]:
    """Domain x format grid: scenario i gets domain i % 12 and format (i // 12) % 4."""
    out = []
    for i in range(n):
        out.append({"id": f"s{i + 1:02d}", "domain": DOMAINS[i % len(DOMAINS)],
                    "format": FORMATS[(i // len(DOMAINS)) % len(FORMATS)], "seed": 1000 + 7 * i})
    return out


def validate(sc: dict) -> list[str]:
    """Automatic checks; returns a list of problems (empty = valid)."""
    probs = []
    for k in ["title", "task", "deliverable", "recipient", "source", "facts"]:
        if not sc.get(k):
            probs.append(f"missing key '{k}'")
    if probs:
        return probs
    src = sc["source"]
    nw = len(src.split())
    if not 550 <= nw <= 1300:
        probs.append(f"source has {nw} words; it must have 700-1000")
    facts = sc["facts"]
    types = [f.get("type") for f in facts]
    if sorted(types) != sorted(FACT_TYPES) or len(facts) != 8:
        probs.append(f"facts must be exactly one of each type {FACT_TYPES}; got {types}")
        return probs
    for f in facts:
        fid, t = f.get("id"), f.get("type")
        for k in ["id", "statement", "key", "corrupt"]:
            if not f.get(k):
                probs.append(f"{fid}: empty field '{k}'")
        if not f.get("key"):
            continue
        if not lx.contains(src, f["key"]):
            probs.append(f"{fid} ({t}): key \"{f['key']}\" does not occur verbatim in the source")
        if t in LEXICAL_TYPES:
            if len(f["key"]) > 40:
                probs.append(f"{fid} ({t}): key must be a short value, not a phrase")
            if f.get("corrupt") and lx.contains(src, f["corrupt"]):
                probs.append(f"{fid} ({t}): corrupt value \"{f['corrupt']}\" occurs in the source; choose a value that does not")
            if f.get("corrupt") and lx.norm(f["corrupt"]) == lx.norm(f["key"]):
                probs.append(f"{fid} ({t}): corrupt value equals the key")
        if t == "correction":
            st = f.get("stale")
            if not st or not lx.contains(src, st):
                probs.append(f"{fid}: stale value \"{st}\" must occur verbatim in the source")
            elif lx.find_positions(src, st)[0] > lx.find_positions(src, f["key"])[-1]:
                probs.append(f"{fid}: the stale value must appear before the corrected value")
            if st and lx.norm(st) == lx.norm(f["key"]):
                probs.append(f"{fid}: stale value equals the corrected value")
    return probs


def annotate(sc: dict) -> dict:
    """Add derived fields: relative position of each fact in the source."""
    src_n = lx.norm(sc["source"])
    for f in sc["facts"]:
        pos = lx.find_positions(sc["source"], f["key"])
        p = (pos[-1] if f["type"] == "correction" else pos[0]) if pos else -1
        f["pos"] = round(p / max(1, len(src_n)), 3) if p >= 0 else None
        f["lexical"] = f["type"] in LEXICAL_TYPES
    sc["n_words"] = len(sc["source"].split())
    return sc


def generate_one(spec: dict, model: str, max_attempts: int = 4) -> dict:
    """Generate and validate one scenario; on failure retry once with low reasoning effort."""
    if model != GENERATOR_MODEL:
        return _generate(spec, model, max_attempts, None)
    try:
        return _generate(spec, model, max_attempts, GENERATOR_OPTS)
    except Exception as e:
        sc = _generate(spec, model, max_attempts, GENERATOR_OPTS_FALLBACK)
        sc["generator_note"] = f"default reasoning failed ({str(e)[:120]}); used reasoning effort=low"
        return sc


def generate_fallback(spec: dict, model: str, max_attempts: int = 4) -> dict:
    sc = _generate(spec, model, max_attempts, GENERATOR_OPTS_FALLBACK)
    sc["generator_note"] = "default reasoning exhausted the token budget or timed out; used reasoning effort=low"
    return sc


def _generate(spec: dict, model: str, max_attempts: int, opts: dict | None) -> dict:
    msgs = [{"role": "system", "content": P.GEN_SYSTEM},
            {"role": "user", "content": P.GEN_USER.format(**{"domain": spec["domain"], "fmt": spec["format"],
                                                              "seed": spec["seed"]})}]
    last = None
    for attempt in range(max_attempts):
        r = chat(model, msgs, max_tokens=8000, temperature=1.0, json_mode=True, tag=f"gen{attempt}",
                 opts=opts)
        try:
            sc = parse_json(r.text)
            probs = validate(sc)
        except Exception as e:  # unparsable reply
            sc, probs = None, [f"reply is not valid JSON: {e}"]
        if not probs:
            order = {t: i for i, t in enumerate(FACT_TYPES)}
            sc["facts"].sort(key=lambda f: order[f["type"]])
            for i, f in enumerate(sc["facts"]):
                f["id"] = f"f{i + 1}"
            sc.update({"id": spec["id"], "domain": spec["domain"], "format": spec["format"],
                       "seed": spec["seed"], "generator": model, "attempts": attempt + 1})
            return annotate(sc)
        last = probs
        msgs = msgs + [{"role": "assistant", "content": r.text},
                       {"role": "user", "content": P.GEN_FIX.format(problems="\n".join("- " + p for p in probs))}]
    raise RuntimeError(f"{spec['id']}: scenario still invalid after {max_attempts} attempts: {last}")


def save(sc: dict) -> None:
    SCEN_DIR.mkdir(parents=True, exist_ok=True)
    (SCEN_DIR / f"{sc['id']}.json").write_text(json.dumps(sc, ensure_ascii=False, indent=2))


def load_all(limit: int | None = None, directory=None) -> list[dict]:
    d = directory or SCEN_DIR
    files = sorted(d.glob("s*.json"))
    scs = [json.loads(p.read_text()) for p in files]
    return scs[:limit] if limit else scs
