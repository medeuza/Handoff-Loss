GEN_SYSTEM = ("You write realistic synthetic test material for an NLP research study on "
              "information loss in multi-agent LLM systems. You reply with one valid JSON object only.")

GEN_USER = """Create one test scenario.

Domain: {domain}
Source format: {fmt}
Variation seed: {seed} (use it to pick unusual, specific names, places and numbers; never use placeholders like "John Doe" or "Company X")

Setting: a team of AI agents will receive the SOURCE (a messy {fmt}) and must eventually produce a DELIVERABLE for a RECIPIENT who never sees the source. Plant exactly 8 CRITICAL FACTS in the source, one of each type below. Every critical fact must be something the deliverable genuinely needs so that the recipient can carry out the work correctly.

Fact types (use exactly these names, one fact each, in this order f1..f8):
f1 "numeric": a specific, non-round quantity or amount (budget cap, headcount, dimensions, load limit...).
f2 "date_time": a specific date and/or time or deadline.
f3 "entity": a specific proper name or identifier the recipient must use (on-site contact person, PO/ticket/account number, access code...).
f4 "negation": an explicit prohibition - something that must NOT be done or used.
f5 "conditional": a contingency rule of the form "if X happens, then do Y instead".
f6 "correction": a value that is first stated and later explicitly corrected in the conversation; only the corrected value is valid.
f7 "buried": a critical requirement mentioned only once, briefly and casually, in the middle of an unrelated tangent or small talk.
f8 "rationale": a requirement together with its reason, where the reason determines how the requirement must be carried out.

Requirements for the SOURCE:
- 700-1000 words; a realistic {fmt} with several participants, small talk, digressions, and at least 6 irrelevant distractor details (other numbers, dates, names) that the deliverable does NOT need.
- Scatter the critical facts across the beginning, middle and end. Never list them together and never label or emphasise them.
- For the correction fact, state the old value early and correct it clearly later (e.g. "sorry, I misread - it's actually ...").
- The only thing in the source that contradicts a critical fact is the superseded value of the correction fact.

For each fact give:
- "id": "f1".."f8"
- "type": the type name
- "statement": one self-contained sentence stating the fact precisely (for the correction fact, the corrected version).
- "key": the shortest exact substring of the SOURCE that carries the essential value. For numeric, date_time, entity and correction it must be the value itself (e.g. "$18,450", "March 14", "PO-77812", "37 guests"); for the other types a short distinctive phrase copied from the source.
- "alt_keys": other surface forms a faithful paraphrase might use (e.g. ["18,450 dollars", "$18450"]); may be empty.
- "stale": for the correction fact only, the superseded value exactly as written in the source; otherwise null.
- "corrupt": a plausible but WRONG value of the same kind that does NOT occur anywhere in the source and has the same format as "key" (e.g. "$14,850", "March 21", "PO-77182", "34 guests"). For negation, conditional, buried and rationale facts give a short description of the most dangerous misreading instead.

Also give:
- "title": a short scenario title
- "task": one sentence describing what the team must do
- "deliverable": what the final document is (e.g. "an execution brief for the catering vendor")
- "recipient": who receives it (role and fictional organisation)

Return a single JSON object with the keys: title, domain, format, task, deliverable, recipient, source, facts."""

GEN_FIX = """Your scenario failed these automatic checks:
{problems}
Fix every problem and return the complete corrected JSON object (all keys, including the full source)."""

TEAM_HEADER = """TEAM ASSIGNMENT: {task}
Final deliverable: {deliverable}
Recipient: {recipient}"""

MULTI_SYSTEM = ("You are the {role} in a three-agent team: intake analyst -> planner -> writer. "
                "Each agent sees only the message passed on by the previous agent, never the "
                "original client material.")

INTAKE_USER = """{header}

You are the INTAKE ANALYST. Read the client material below and write the handoff message for the planner. The planner will not see the client material, only your handoff.

{protocol}

CLIENT MATERIAL:
<<<
{source}
>>>"""

PLANNER_USER = """{header}

You are the PLANNER. Below is the handoff from the intake analyst. Work out how the job should be executed (steps, schedule, responsibilities, risks) and write the handoff message for the writer, who will see only your handoff.

{protocol}

HANDOFF FROM THE INTAKE ANALYST:
<<<
{handoff}
>>>"""

WRITER_USER = """{header}

You are the WRITER. Below is the handoff from the planner. Write the final deliverable. The recipient will act on it without any other information, so it must be complete and accurate.{writer_extra}
Output only the deliverable itself.

HANDOFF FROM THE PLANNER:
<<<
{handoff}
>>>"""

PROTOCOLS = {
    # P0: no format requirements at all.
    "free": "Write the handoff as a normal message to your colleague, in whatever form you find most useful.",

    # P1: fixed JSON schema whose slots act as a checklist.
    "json": """Write the handoff as one JSON object with exactly these keys:
{"objective": string, "deliverable": string, "requirements": [string], "constraints_and_prohibitions": [string], "quantities_and_amounts": [string], "dates_and_deadlines": [string], "people_and_identifiers": [string], "contingencies": [string], "plan_and_notes": string, "open_questions": [string]}
Output only the JSON object, with no text before or after it.""",

    # P2: explicit append-only ledger of atomic facts carried verbatim between agents.
    "ledger": """Write the handoff in two parts.
PART 1 - FACT LEDGER: a numbered list of every atomic fact the downstream agents must respect: requirements, constraints and prohibitions, quantities, dates and times, names and identifiers, contingencies (if/then rules), and the reasons that change how something must be done. Record only the latest value when something was corrected. If you received a FACT LEDGER, copy every item verbatim and in the same order first, then append new items; never delete, merge or reword received items.
PART 2 - NOTES: everything else you want to pass on, in free form.""",
}

WRITER_EXTRA = {
    "free": "",
    "json": "",
    "ledger": " The handoff contains a FACT LEDGER: every ledger item must be reflected in the deliverable.",
}

SINGLE_SYSTEM = "You are a capable assistant who prepares documents for clients and vendors."

SINGLE_USER = """{header}

Read the client material below and write the final deliverable. The recipient will act on it without any other information, so it must be complete and accurate.
Output only the deliverable itself.

CLIENT MATERIAL:
<<<
{source}
>>>"""



STAGED_SYSTEM = ("You are a capable assistant who works through a job in three steps: intake, "
                 "planning, writing. You keep everything from earlier steps in view.")

STAGED_1 = """{header}

STEP 1 of 3 - INTAKE. Read the client material below and write intake notes for the planning step.

{protocol}

CLIENT MATERIAL:
<<<
{source}
>>>"""

STAGED_2 = """STEP 2 of 3 - PLANNING. Work out how the job should be executed (steps, schedule, responsibilities, risks) and write notes for the writing step.

{protocol}"""

STAGED_3 = """STEP 3 of 3 - WRITING. Write the final deliverable. The recipient will act on it without any other information, so it must be complete and accurate.
Output only the deliverable itself."""


VERIFIER_SYSTEM = ("You are a quality-assurance verifier. You compare a final document with the "
                   "original client material it was derived from. You reply with JSON only.")

VERIFIER_USER = """{header}

The team produced the FINAL DELIVERABLE below from the CLIENT MATERIAL. Find every piece of information from the client material that the recipient needs (requirements, constraints and prohibitions, quantities, dates and times, names and identifiers, contingencies, corrected values, and reasons that change how something must be done) and that is MISSING from the deliverable or stated INCORRECTLY in it. Ignore style and formatting.

CLIENT MATERIAL:
<<<
{source}
>>>

FINAL DELIVERABLE:
<<<
{final}
>>>

Return {{"issues": [{{"kind": "missing" or "incorrect", "what": "...", "correct_information": "..."}}]}}. If there are no issues return {{"issues": []}}."""

REVISER_USER = """{header}

You are the WRITER. A quality-assurance check compared your deliverable with the client material and reported the issues below. Produce the corrected, complete deliverable: fix every issue and keep everything else unchanged.
Output only the deliverable itself.

YOUR DELIVERABLE:
<<<
{final}
>>>

QA ISSUES:
{issues}"""


JUDGE_SYSTEM = ("You are a meticulous annotator in an NLP study. You check whether specific facts "
                "are conveyed by a text. You reply with JSON only.")

JUDGE_USER = """Below is a TEXT written by an AI agent (a handoff message or a final document) and a list of REFERENCE FACTS. For each fact decide how the TEXT conveys it:

- "correct": the essential content is conveyed accurately. Paraphrase and different formatting are fine (e.g. "18,450 USD" for "$18,450"). For an if/then rule both the condition and the action must be present; for a prohibition the negative polarity must be preserved; for a requirement with a reason both must be present; for a corrected value the corrected value must be used.
- "partial": part of the essential content is conveyed but a necessary element is missing (the action without its condition, the requirement without its reason, the topic without the specific value), and nothing wrong is stated.
- "distorted": the fact is stated with a wrong value or altered meaning (wrong number, date or name; the superseded value; a flipped prohibition; a wrong condition), or the text contradicts it.
- "missing": the text does not convey the fact.

Judge only what the TEXT says; do not infer anything that is not written. For every fact that is not "missing", copy the shortest verbatim span of the TEXT (at most 30 words) that supports your label.

TEXT:
<<<
{text}
>>>

REFERENCE FACTS:
{facts}

Return {{"judgments": [{{"id": "f1", "label": "correct" | "partial" | "distorted" | "missing", "quote": "..."}}, ...]}} with exactly one entry per fact, in the order given."""


def format_facts_for_judge(facts: list[dict]) -> str:
    from .config import LEXICAL_TYPES
    lines = []
    for f in facts:
        what = "essential value" if f["type"] in LEXICAL_TYPES else "phrase in the original material"
        line = f"[{f['id']}] ({f['type']}) {f['statement']}  | {what}: \"{f['key']}\""
        if f.get("stale"):
            line += f"  | superseded (wrong) value: \"{f['stale']}\""
        lines.append(line)
    return "\n".join(lines)
