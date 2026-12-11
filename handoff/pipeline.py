from __future__ import annotations

import hashlib
import json

from . import lexical as lx
from . import prompts as P
from .config import LEXICAL_TYPES
from .llm import Reply, chat, parse_json

MAX_TOK = {"h1": 6000, "h2": 6000, "final": 8000, "verifier": 4000}


def _header(sc):
    return P.TEAM_HEADER.format(task=sc["task"], deliverable=sc["deliverable"], recipient=sc["recipient"])


def _stage(name, reply: Reply, **extra):
    d = {"stage": name, "text": reply.text, "usage": reply.usage()}
    d.update(extra)
    return d


def _multi(sc, model, protocol, h1_override=None):
    """Run intake -> planner -> writer. Returns list of stage dicts."""
    hdr = _header(sc)
    sysm = lambda role: {"role": "system", "content": P.MULTI_SYSTEM.format(role=role)}
    json_mode = protocol == "json"
    stages = []
    if h1_override is None:
        r1 = chat(model, [sysm("intake analyst"),
                          {"role": "user", "content": P.INTAKE_USER.format(
                              header=hdr, protocol=P.PROTOCOLS[protocol], source=sc["source"])}],
                  max_tokens=MAX_TOK["h1"], json_mode=json_mode)
        stages.append(_stage("h1", r1))
        h1 = r1.text
    else:
        h1 = h1_override
    r2 = chat(model, [sysm("planner"),
                      {"role": "user", "content": P.PLANNER_USER.format(
                          header=hdr, protocol=P.PROTOCOLS[protocol], handoff=h1)}],
              max_tokens=MAX_TOK["h2"], json_mode=json_mode)
    stages.append(_stage("h2", r2))
    r3 = chat(model, [sysm("writer"),
                      {"role": "user", "content": P.WRITER_USER.format(
                          header=hdr, writer_extra=P.WRITER_EXTRA[protocol], handoff=r2.text)}],
              max_tokens=MAX_TOK["final"])
    stages.append(_stage("final", r3))
    return stages


def _single(sc, model):
    r = chat(model, [{"role": "system", "content": P.SINGLE_SYSTEM},
                     {"role": "user", "content": P.SINGLE_USER.format(header=_header(sc), source=sc["source"])}],
             max_tokens=MAX_TOK["final"])
    return [_stage("final", r)]


def _staged(sc, model, protocol="free"):
    msgs = [{"role": "system", "content": P.STAGED_SYSTEM},
            {"role": "user", "content": P.STAGED_1.format(header=_header(sc), protocol=P.PROTOCOLS[protocol],
                                                          source=sc["source"])}]
    out = []
    for name, nxt in [("h1", P.STAGED_2.format(protocol=P.PROTOCOLS[protocol])), ("h2", P.STAGED_3), ("final", None)]:
        r = chat(model, msgs, max_tokens=MAX_TOK[name])
        out.append(_stage(name, r))
        if nxt:
            msgs = msgs + [{"role": "assistant", "content": r.text}, {"role": "user", "content": nxt}]
    return out


def _verify(sc, model, final_text):
    """Verifier (sees source + final) and, if it reports issues, a revision by the writer."""
    hdr = _header(sc)
    rv = chat(model, [{"role": "system", "content": P.VERIFIER_SYSTEM},
                      {"role": "user", "content": P.VERIFIER_USER.format(header=hdr, source=sc["source"],
                                                                         final=final_text)}],
              max_tokens=MAX_TOK["verifier"], json_mode=True)
    try:
        issues = parse_json(rv.text).get("issues", [])
        if not isinstance(issues, list):
            issues = []
        parse_ok = True
    except Exception:
        issues, parse_ok = [], False
    stages = [_stage("verifier", rv, n_issues=len(issues), parse_ok=parse_ok)]
    if issues:
        issue_txt = "\n".join(f"{i + 1}. [{it.get('kind', '?')}] {it.get('what', '')} -> "
                              f"{it.get('correct_information', '')}" for i, it in enumerate(issues)
                              if isinstance(it, dict))
        rr = chat(model, [{"role": "system", "content": P.MULTI_SYSTEM.format(role="writer")},
                          {"role": "user", "content": P.REVISER_USER.format(header=hdr, final=final_text,
                                                                            issues=issue_txt)}],
                  max_tokens=MAX_TOK["final"])
        stages.append(_stage("final_v", rr))
    else:
        stages.append({"stage": "final_v", "text": final_text, "usage": None, "unchanged": True})
    return stages


def choose_fault(sc: dict, h1: str):
    """Pick the fact to corrupt: the first lexical fact (in a scenario-specific
    deterministic order) whose primary value occurs verbatim in h1."""
    cands = [f for f in sc["facts"] if f["type"] in LEXICAL_TYPES]
    seed = int(hashlib.md5(sc["id"].encode()).hexdigest(), 16)
    k = seed % len(cands)
    cands = cands[k:] + cands[:k]
    for f in cands:
        new, n = lx.replace_value(h1, f["key"], f["corrupt"])
        if n > 0:
            return f, new, n
    return None, h1, 0


def run_condition(sc: dict, model_key: str, model: str, condition: str) -> dict:
    rec = {"run_id": f"{model_key}|{condition}|{sc['id']}", "model": model_key, "model_id": model,
           "condition": condition, "scenario": sc["id"], "fault": None}
    parts = condition.split("_")
    if condition == "single":
        rec["stages"] = _single(sc, model)
    elif condition == "single_verify":
        st = _single(sc, model)
        rec["stages"] = st + _verify(sc, model, st[-1]["text"])
    elif condition == "staged":
        rec["stages"] = _staged(sc, model)
    elif parts[0] == "multi":
        protocol = parts[1]
        fault = "fault" in parts
        verify = "verify" in parts
        if fault:
            base = _multi(sc, model, protocol)            # cached: same h1 as the clean run
            h1 = base[0]["text"]
            fact, h1_bad, n = choose_fault(sc, h1)
            if fact is None:
                rec["fault"] = {"injected": False}
                stages = base
            else:
                rec["fault"] = {"injected": True, "fact": fact["id"], "type": fact["type"],
                                "key": fact["key"], "corrupt": fact["corrupt"], "n_replaced": n}
                stages = [{"stage": "h1", "text": h1_bad, "usage": base[0]["usage"], "corrupted": True}]
                stages += _multi(sc, model, protocol, h1_override=h1_bad)
        else:
            stages = _multi(sc, model, protocol)
        if verify:
            stages = stages + _verify(sc, model, stages[-1]["text"])
        rec["stages"] = stages
    else:
        raise ValueError(f"unknown condition {condition}")

    used = [s["usage"] for s in rec["stages"] if s.get("usage")]
    rec["calls"] = len(used)
    rec["prompt_tokens"] = sum(u["prompt_tokens"] for u in used)
    rec["completion_tokens"] = sum(u["completion_tokens"] for u in used)
    rec["reasoning_tokens"] = sum(u.get("reasoning_tokens", 0) for u in used)
    rec["cost"] = sum(u["cost"] for u in used)
    rec["truncated"] = any(u.get("finish_reason") == "length" for u in used)
    return rec


def stage_text(rec: dict, stage: str) -> str | None:
    for s in rec["stages"]:
        if s["stage"] == stage:
            return s["text"]
    return None


CONDITIONS = [
    "single", "staged",
    "multi_free", "multi_json", "multi_ledger",
    "single_verify", "multi_free_verify", "multi_ledger_verify",
    "multi_free_fault", "multi_free_fault_verify",
    "multi_ledger_fault", "multi_ledger_fault_verify",
]


def to_jsonl(records, path):
    with open(path, "w") as fh:
        for r in records:
            fh.write(json.dumps(r, ensure_ascii=False) + "\n")


def read_jsonl(path):
    with open(path) as fh:
        return [json.loads(l) for l in fh if l.strip()]
