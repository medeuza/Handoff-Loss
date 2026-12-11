from __future__ import annotations

import hashlib
import json
import re


def _h(*parts) -> float:
    return int(hashlib.md5("|".join(map(str, parts)).encode()).hexdigest(), 16) % 10_000 / 10_000


def _block(text: str) -> str | None:
    m = re.findall(r"<<<\n(.*?)\n>>>", text, flags=re.S)
    return m[0] if m else None


def mock_reply(model: str, messages: list[dict]) -> str:
    sysm = messages[0]["content"] if messages[0]["role"] == "system" else ""
    user = messages[-1]["content"]
    drop = int(model.split("/")[1]) / 100 if model.split("/")[1].isdigit() else 0.25

    if "synthetic test material" in sysm:
        seed = int(re.search(r"Variation seed: (\d+)", user).group(1))
        return json.dumps(_scenario(seed))

    if "meticulous annotator" in sysm:
        from . import lexical as lx
        text = _block(user) or ""
        out = []
        for m in re.finditer(r'\[(f\d)\] \((\w+)\) .*?: "(.*?)"', user):
            fid, _, key = m.groups()
            ok = lx.contains(text, key)
            out.append({"id": fid, "label": "correct" if ok else "missing", "quote": key if ok else ""})
        return json.dumps({"judgments": out})

    if "quality-assurance verifier" in sysm:
        return json.dumps({"issues": []})

    src = _block(user)
    if src is None:
        src = _block(messages[1]["content"]) or ""
    sents = re.split(r"(?<=[.!?])\s+", src)

    # Имитация потерь информации с заданной вероятностью
    kept = [s for s in sents if _h(model, s, len(messages)) >= drop]
    return " ".join(kept) or sents[0]


def _scenario(seed: int) -> dict:
    n = seed % 97
    facts = [
        ("numeric", f"The budget cap is ${17000 + n * 13:,}.", f"${17000 + n * 13:,}", f"${15000 + n * 7:,}", None),
        ("date_time", f"Delivery is due on March {3 + n % 20}.", f"March {3 + n % 20}", f"April {3 + n % 20}", None),
        ("entity", f"The on-site contact is Ilse Varga-{n}.", f"Ilse Varga-{n}", f"Ilse Vargo-{n}", None),
        ("negation", "Do not use the north loading dock.", "do not use the north loading dock", "use the north dock", None),
        ("conditional", "If it rains, move the setup to Hall B.", "if it rains, move the setup to Hall B", "ignore rain", None),
        ("correction", f"Headcount is {40 + n} people.", f"{40 + n} people", f"{90 + n} people", f"{60 + n} people"),
        ("buried", "All badges must be printed in 14pt type.", "printed in 14pt type", "any size", None),
        ("rationale", "Use matte paper because the stage lights cause glare.", "because the stage lights cause glare", "glossy", None),
    ]
    filler = ["We chatted about the weather for a while.", "Someone mentioned the 2019 project with 12 people.",
              "Coffee was late again this morning.", "Tom said the old printer is still broken.",
              "The parking garage closes at 9 pm on Fridays.", "Nobody remembered the wifi password."]
    parts = []
    for i, (t, stmt, key, corrupt, stale) in enumerate(facts):
        parts.append(filler[i % len(filler)])
        if t == "correction":
            parts.insert(1, f"Headcount will be {stale}.")
            parts.append(f"Sorry, correction: headcount is {key}.")
        else:
            parts.append(stmt)
    src = " ".join(parts) + " " + " ".join(filler * 12)
    return {
        "title": f"Mock scenario {seed}", "domain": "mock", "format": "mock",
        "task": "Prepare the event.", "deliverable": "an execution brief", "recipient": "the vendor",
        "source": src,
        "facts": [{"id": f"f{i + 1}", "type": t, "statement": stmt, "key": key, "alt_keys": [],
                   "stale": stale, "corrupt": corrupt} for i, (t, stmt, key, corrupt, stale) in enumerate(facts)],
    }