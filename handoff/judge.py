from __future__ import annotations

from . import lexical as lx
from . import prompts as P
from .config import LABELS, LEXICAL_TYPES
from .llm import chat, parse_json

JUDGED_STAGES = ["h1", "h2", "final", "final_v"]


def judge_text(text: str, facts: list[dict], judge_model: str) -> tuple[list[dict], float]:
    msgs = [{"role": "system", "content": P.JUDGE_SYSTEM},
            {"role": "user", "content": P.JUDGE_USER.format(text=text, facts=P.format_facts_for_judge(facts))}]
    err = None
    by_id = {}
    cost = 0.0
    for attempt in range(3):
        r = chat(judge_model, msgs, max_tokens=4000, json_mode=True, tag=f"j{attempt}" if attempt else "")
        cost += r.cost
        try:
            js = parse_json(r.text).get("judgments", [])
            by_id = {j.get("id"): j for j in js if isinstance(j, dict)}
            if all(f["id"] in by_id and by_id[f["id"]].get("label") in LABELS for f in facts):
                err = None
                break
            err = "incomplete judgments"
        except Exception as e:
            err = f"parse: {e}"
    out = []
    tn = lx.norm(text)
    for f in facts:
        j = by_id.get(f["id"], {})
        label = j.get("label") if j.get("label") in LABELS else None
        quote = (j.get("quote") or "").strip()
        q = quote.strip('"').strip("'").replace("…", "|||").replace("...", "|||")
        chunks = [lx.norm(c).strip(" \"'.,;:") for c in q.split("|||")]
        chunks = [c for c in chunks if c]
        quote_ok = bool(chunks) and all(c in tn for c in chunks)
        out.append({"id": f["id"], "label": label, "quote": quote,
                    "quote_ok": quote_ok if label and label != "missing" else None,
                    "judge_error": err if label is None else None})
    return out, cost


def lexical_flags(text: str, fact: dict, corrupt_value: str | None = None) -> dict:
    if fact["type"] not in LEXICAL_TYPES:
        return {"lex_key": None, "lex_stale": None, "lex_corrupt": None}
    return {
        "lex_key": lx.contains(text, lx.fact_forms(fact)),
        "lex_stale": lx.contains(text, fact["stale"]) if fact.get("stale") else None,
        "lex_corrupt": lx.contains(text, corrupt_value) if corrupt_value else None,
    }