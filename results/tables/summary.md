# Results tables

Scenarios: 48, models: ['haiku', 'llama8b'], judgment rows: 17664, unlabeled: 0

Judge 'missing' overridden to 'correct' (lexical fact whose value string is in the text, superseded value absent): 64 rows

## T2b. Impossible returns in pipelines (raw judge labels). The next agent sees only the previous message, so 'not correct -> correct' is mostly judge noise: a noise floor for per-hop loss

| model | condition | h1->h2: not correct -> correct % | h1->h2: n | h2->final: not correct -> correct % | h2->final: n | h1 missing -> final correct |
|---|---|---|---|---|---|---|
| haiku | multi_free | 31.8 | 22 | 6.1 | 33 | 0 |
| haiku | multi_json | 28.9 | 38 | 32.5 | 40 | 0 |
| haiku | multi_ledger | 25.0 | 24 | 61.4 | 44 | 3 |
| llama8b | multi_free | 5.5 | 163 | 5.7 | 194 | 0 |
| llama8b | multi_json | 8.8 | 171 | 5.5 | 200 | 0 |
| llama8b | multi_ledger | 21.5 | 144 | 20.0 | 140 | 16 |

## T1. Fact recall in the final deliverable

| model | condition | fact recall % [95% CI] | distorted % | partial % | missing % | calls | tokens/scenario | $ per 100 scenarios |
|---|---|---|---|---|---|---|---|---|
| haiku | Single agent (1 call) | 96.9 [95.1, 98.4] | 0.3 | 2.9 | 0.0 | 1.0 | 3469 | 0.104 |
| haiku | Single agent, 3 steps | 92.7 [89.3, 95.6] | 0.8 | 4.9 | 1.6 | 3.0 | 17749 | 0.445 |
| haiku | Multi-agent: free text | 88.0 [85.2, 90.9] | 1.0 | 10.2 | 0.8 | 3.0 | 10962 | 0.325 |
| haiku | Multi-agent: JSON schema | 90.4 [87.5, 93.2] | 0.3 | 9.1 | 0.3 | 3.0 | 15109 | 0.461 |
| haiku | Multi-agent: fact ledger | 93.8 [89.8, 96.9] | 0.3 | 3.6 | 2.3 | 3.0 | 12235 | 0.359 |
| haiku | Single + verifier | 97.9 [96.6, 99.2] | 0.3 | 1.8 | 0.0 | 3.0 | 13050 | 0.318 |
| haiku | Free text + verifier | 94.3 [91.4, 96.6] | 0.8 | 4.9 | 0.0 | 5.0 | 22307 | 0.585 |
| haiku | Fact ledger + verifier | 97.4 [95.6, 99.0] | 0.3 | 2.1 | 0.3 | 5.0 | 24000 | 0.628 |
| llama8b | Single agent (1 call) | 66.1 [60.4, 71.9] | 1.0 | 26.6 | 6.2 | 1.0 | 1668 | 0.004 |
| llama8b | Single agent, 3 steps | 51.6 [46.6, 56.5] | 3.6 | 29.9 | 14.8 | 3.0 | 6424 | 0.016 |
| llama8b | Multi-agent: free text | 48.7 [43.5, 53.6] | 1.6 | 29.4 | 20.3 | 3.0 | 3566 | 0.01 |
| llama8b | Multi-agent: JSON schema | 42.2 [36.5, 47.7] | 2.3 | 29.9 | 25.5 | 3.0 | 4357 | 0.012 |
| llama8b | Multi-agent: fact ledger | 58.3 [53.1, 63.5] | 2.1 | 28.1 | 11.5 | 3.0 | 4811 | 0.013 |
| llama8b | Single + verifier | 71.9 [65.9, 77.3] | 2.3 | 20.6 | 5.2 | 3.0 | 5782 | 0.015 |
| llama8b | Free text + verifier | 54.9 [50.5, 59.1] | 4.2 | 29.4 | 11.5 | 5.0 | 7899 | 0.021 |
| llama8b | Fact ledger + verifier | 63.0 [57.3, 68.8] | 2.9 | 27.3 | 6.8 | 4.9 | 9188 | 0.025 |

## T2. Retention after each hop, per-hop loss P(lost at k | correct at k-1), and resurrection P(correct at k | not correct at k-1), %

| model | condition | ret_h1 | loss_h1 | ret_h2 | loss_h2 | resurrect_h2 | ret_final | loss_final | resurrect_final |
|---|---|---|---|---|---|---|---|---|---|
| haiku | Multi-agent: free text | 94.3 | 5.7 | 91.4 | 5.0 | 31.8 | 88.0 | 4.3 | 6.1 |
| haiku | Multi-agent: JSON schema | 90.1 | 9.9 | 89.6 | 3.8 | 28.9 | 90.4 | 2.9 | 32.5 |
| haiku | Multi-agent: fact ledger | 94.0 | 6.0 | 89.1 | 6.9 | 26.1 | 93.8 | 2.0 | 59.5 |
| haiku | Single agent, 3 steps | 94.5 | 5.5 | 80.5 | 16.5 | 28.6 | 92.7 | 4.5 | 81.3 |
| llama8b | Multi-agent: free text | 57.6 | 42.4 | 49.5 | 18.1 | 5.5 | 48.7 | 7.4 | 5.7 |
| llama8b | Multi-agent: JSON schema | 55.5 | 44.5 | 48.2 | 20.2 | 8.8 | 42.2 | 18.4 | 5.5 |
| llama8b | Multi-agent: fact ledger | 67.4 | 32.6 | 65.1 | 10.0 | 13.6 | 58.3 | 20.0 | 17.9 |
| llama8b | Single agent, 3 steps | 51.8 | 48.2 | 36.5 | 46.7 | 18.4 | 51.6 | 14.3 | 32.0 |

## T3. Final recall by fact type, %

| model | type | Single agent (1 call) | Single agent, 3 steps | Multi-agent: free text | Multi-agent: JSON schema | Multi-agent: fact ledger | Single + verifier | Free text + verifier | Fact ledger + verifier |
|---|---|---|---|---|---|---|---|---|---|
| haiku | numeric | 100.0 | 94.0 | 96.0 | 98.0 | 96.0 | 100.0 | 98.0 | 100.0 |
| haiku | date_time | 98.0 | 96.0 | 90.0 | 96.0 | 96.0 | 98.0 | 94.0 | 100.0 |
| haiku | entity | 96.0 | 98.0 | 96.0 | 96.0 | 98.0 | 98.0 | 98.0 | 98.0 |
| haiku | negation | 100.0 | 94.0 | 92.0 | 98.0 | 96.0 | 100.0 | 94.0 | 100.0 |
| haiku | conditional | 100.0 | 96.0 | 88.0 | 100.0 | 96.0 | 100.0 | 96.0 | 98.0 |
| haiku | correction | 100.0 | 92.0 | 92.0 | 96.0 | 98.0 | 100.0 | 98.0 | 100.0 |
| haiku | buried | 94.0 | 90.0 | 83.0 | 81.0 | 90.0 | 96.0 | 92.0 | 96.0 |
| haiku | rationale | 88.0 | 83.0 | 69.0 | 58.0 | 81.0 | 92.0 | 85.0 | 88.0 |
| llama8b | numeric | 75.0 | 58.0 | 50.0 | 46.0 | 75.0 | 79.0 | 67.0 | 77.0 |
| llama8b | date_time | 71.0 | 69.0 | 58.0 | 62.0 | 71.0 | 75.0 | 62.0 | 69.0 |
| llama8b | entity | 69.0 | 62.0 | 42.0 | 21.0 | 62.0 | 77.0 | 44.0 | 65.0 |
| llama8b | negation | 73.0 | 42.0 | 44.0 | 42.0 | 48.0 | 75.0 | 48.0 | 67.0 |
| llama8b | conditional | 75.0 | 50.0 | 65.0 | 54.0 | 75.0 | 77.0 | 71.0 | 75.0 |
| llama8b | correction | 79.0 | 71.0 | 79.0 | 71.0 | 77.0 | 77.0 | 77.0 | 75.0 |
| llama8b | buried | 60.0 | 50.0 | 40.0 | 35.0 | 46.0 | 71.0 | 54.0 | 48.0 |
| llama8b | rationale | 27.0 | 10.0 | 12.0 | 6.0 | 12.0 | 44.0 | 17.0 | 29.0 |

## T3b. Final-stage error profile by fact type (clean conditions pooled), %

| model | type | distorted | partial | missing |
|---|---|---|---|---|
| haiku | buried | 0.8 | 10.4 | 1.2 |
| haiku | conditional | 0.4 | 3.3 | 0.4 |
| haiku | correction | 0.8 | 2.1 | 1.7 |
| haiku | date_time | 0.0 | 4.6 | 0.4 |
| haiku | entity | 0.4 | 2.5 | 0.4 |
| haiku | negation | 0.8 | 2.5 | 0.8 |
| haiku | numeric | 0.8 | 0.8 | 1.7 |
| haiku | rationale | 0.0 | 22.9 | 1.2 |
| llama8b | buried | 0.8 | 32.9 | 20.0 |
| llama8b | conditional | 1.2 | 26.2 | 8.8 |
| llama8b | correction | 3.8 | 9.2 | 11.7 |
| llama8b | date_time | 0.8 | 27.5 | 5.4 |
| llama8b | entity | 0.8 | 25.0 | 22.9 |
| llama8b | negation | 7.9 | 17.9 | 24.6 |
| llama8b | numeric | 1.7 | 15.4 | 22.1 |
| llama8b | rationale | 0.0 | 76.2 | 10.0 |

## T4. Recall by position of the fact in the source (tercile), %

| model | condition | stage | start | middle | end |
|---|---|---|---|---|---|
| haiku | Multi-agent: free text | final | 91.5 | 88.1 | 84.9 |
| haiku | Multi-agent: free text | h1 | 96.2 | 91.2 | 96.6 |
| haiku | Multi-agent: JSON schema | final | 95.3 | 91.2 | 84.9 |
| haiku | Multi-agent: JSON schema | h1 | 97.2 | 89.3 | 84.9 |
| haiku | Multi-agent: fact ledger | final | 95.3 | 92.5 | 94.1 |
| haiku | Multi-agent: fact ledger | h1 | 99.1 | 90.6 | 94.1 |
| haiku | Single agent (1 call) | final | 96.2 | 96.9 | 97.5 |
| llama8b | Multi-agent: free text | final | 49.1 | 47.2 | 50.4 |
| llama8b | Multi-agent: free text | h1 | 61.3 | 54.1 | 58.8 |
| llama8b | Multi-agent: JSON schema | final | 44.3 | 37.1 | 47.1 |
| llama8b | Multi-agent: JSON schema | h1 | 64.2 | 50.3 | 54.6 |
| llama8b | Multi-agent: fact ledger | final | 69.8 | 52.2 | 56.3 |
| llama8b | Multi-agent: fact ledger | h1 | 81.1 | 62.3 | 62.2 |
| llama8b | Single agent (1 call) | final | 68.9 | 66.0 | 63.9 |

## T5. Paired differences in final recall (scenario-level), percentage points; p adjusted with Holm over all rows

| model | A | B | A - B (pp) [95% CI] | p (sign-flip) | n scen | p Holm (22 tests) |
|---|---|---|---|---|---|---|
| haiku | Single agent, 3 steps | Single agent (1 call) | -4.2 [-7.3, -1.3] | 0.0134 | 48 | 0.1608 |
| haiku | Multi-agent: free text | Single agent (1 call) | -8.9 [-11.7, -6.2] | 0.0000 | 48 | 0.0000 |
| haiku | Multi-agent: free text | Single agent, 3 steps | -4.7 [-7.6, -1.3] | 0.0091 | 48 | 0.1183 |
| haiku | Multi-agent: JSON schema | Multi-agent: free text | +2.3 [-0.8, +5.5] | 0.1852 | 48 | 0.7026 |
| haiku | Multi-agent: fact ledger | Multi-agent: free text | +5.7 [+1.0, +9.9] | 0.0159 | 48 | 0.1749 |
| haiku | Multi-agent: fact ledger | Multi-agent: JSON schema | +3.4 [-1.6, +7.6] | 0.1767 | 48 | 0.7026 |
| haiku | Multi-agent: fact ledger | Single agent (1 call) | -3.1 [-7.0, +0.0] | 0.1234 | 48 | 0.7026 |
| haiku | Single + verifier | Single agent (1 call) | +1.0 [+0.3, +2.1] | 0.1248 | 48 | 0.7026 |
| haiku | Free text + verifier | Multi-agent: free text | +6.2 [+3.6, +9.1] | 0.0000 | 48 | 0.0000 |
| haiku | Fact ledger + verifier | Multi-agent: fact ledger | +3.6 [+0.5, +7.6] | 0.0492 | 48 | 0.3936 |
| haiku | Free text + verifier | Single agent (1 call) | -2.6 [-5.7, +0.0] | 0.1171 | 48 | 0.7026 |
| llama8b | Single agent, 3 steps | Single agent (1 call) | -14.6 [-20.6, -8.9] | 0.0000 | 48 | 0.0000 |
| llama8b | Multi-agent: free text | Single agent (1 call) | -17.4 [-24.2, -10.9] | 0.0000 | 48 | 0.0000 |
| llama8b | Multi-agent: free text | Single agent, 3 steps | -2.9 [-8.1, +2.6] | 0.3484 | 48 | 0.7026 |
| llama8b | Multi-agent: JSON schema | Multi-agent: free text | -6.5 [-13.0, +0.3] | 0.0756 | 48 | 0.5292 |
| llama8b | Multi-agent: fact ledger | Multi-agent: free text | +9.6 [+3.9, +15.6] | 0.0032 | 48 | 0.0480 |
| llama8b | Multi-agent: fact ledger | Multi-agent: JSON schema | +16.1 [+10.2, +22.1] | 0.0001 | 48 | 0.0018 |
| llama8b | Multi-agent: fact ledger | Single agent (1 call) | -7.8 [-14.8, -1.0] | 0.0367 | 48 | 0.3303 |
| llama8b | Single + verifier | Single agent (1 call) | +5.7 [+2.6, +8.9] | 0.0013 | 48 | 0.0208 |
| llama8b | Free text + verifier | Multi-agent: free text | +6.2 [+2.3, +10.2] | 0.0050 | 48 | 0.0700 |
| llama8b | Fact ledger + verifier | Multi-agent: fact ledger | +4.7 [+1.3, +8.6] | 0.0204 | 48 | 0.2040 |
| llama8b | Free text + verifier | Single agent (1 call) | -11.2 [-17.2, -4.9] | 0.0012 | 48 | 0.0204 |

## T6. What the verifier does

| model | condition | recall before % | recall after % | repaired (of lost) % | regressed (of kept) % | issues / run | runs revised % | extra tokens | extra $ /100 scen |
|---|---|---|---|---|---|---|---|---|---|
| haiku | Single + verifier | 96.9 | 97.9 | 33.3 | 0.0 | 7.62 | 100.0 | 9582 | 0.214 |
| haiku | Free text + verifier | 88.0 | 94.3 | 58.7 | 0.9 | 10.15 | 97.9 | 11345 | 0.261 |
| haiku | Fact ledger + verifier | 93.8 | 97.4 | 66.7 | 0.6 | 8.31 | 100.0 | 11764 | 0.268 |
| llama8b | Single + verifier | 66.1 | 71.9 | 23.8 | 3.5 | 9.79 | 95.8 | 4114 | 0.011 |
| llama8b | Free text + verifier | 48.7 | 54.9 | 20.3 | 8.6 | 10.96 | 95.8 | 4332 | 0.012 |
| llama8b | Fact ledger + verifier | 58.3 | 63.0 | 18.1 | 4.9 | 9.65 | 89.6 | 4377 | 0.012 |

## T7. Injected faults: fate of the corrupted value in the shipped deliverable (lexical check of the correct vs corrupted value; runs whose corrupted intake message still contains the correct value are excluded)

| model | condition | injected | leaks excluded | n | corrupt value reaches planner output % | propagated % | both values % | dropped % | restored % | value in clean deliverable % (baseline) | verifier mentions fact % |
|---|---|---|---|---|---|---|---|---|---|---|---|
| haiku | Free text, fault injected | 48/48 | 4 | 44 | 90.9 | 88.6 | 0.0 | 9.1 | 2.3 | 100.0 |  |
| haiku | Free text, fault + verifier | 47/47 | 4 | 43 | 90.7 | 0.0 | 4.7 | 4.7 | 90.7 | 100.0 | 95.3 |
| haiku | Fact ledger, fault injected | 48/48 | 4 | 44 | 100.0 | 93.2 | 2.3 | 4.5 | 0.0 | 95.5 |  |
| haiku | Fact ledger, fault + verifier | 47/47 | 4 | 43 | 100.0 | 0.0 | 2.3 | 0.0 | 97.7 | 95.3 | 100.0 |
| llama8b | Free text, fault injected | 47/48 | 0 | 47 | 91.5 | 78.7 | 2.1 | 19.1 | 0.0 | 89.4 |  |
| llama8b | Free text, fault + verifier | 47/48 | 0 | 47 | 91.5 | 27.7 | 4.3 | 10.6 | 57.4 | 89.4 | 80.9 |
| llama8b | Fact ledger, fault injected | 48/48 | 0 | 48 | 100.0 | 93.8 | 0.0 | 6.2 | 0.0 | 97.9 |  |
| llama8b | Fact ledger, fault + verifier | 48/48 | 0 | 48 | 100.0 | 29.2 | 2.1 | 8.3 | 60.4 | 97.9 | 91.7 |

## T8b. Recall on the doubly-judged subset, judge 1 vs judge 2

| model | condition | judge1 recall % | judge2 recall % | n facts |
|---|---|---|---|---|
| haiku | Single agent (1 call) | 98.8 | 98.8 | 80 |
| haiku | Single agent, 3 steps | 96.9 | 98.4 | 64 |
| haiku | Multi-agent: free text | 89.2 | 93.3 | 120 |
| haiku | Multi-agent: JSON schema | 87.5 | 96.9 | 64 |
| haiku | Multi-agent: fact ledger | 100.0 | 100.0 | 80 |
| haiku | Single + verifier | 96.2 | 97.5 | 80 |
| haiku | Free text + verifier | 95.8 | 97.9 | 96 |
| haiku | Fact ledger + verifier | 95.3 | 100.0 | 64 |
| llama8b | Single agent (1 call) | 58.8 | 76.2 | 80 |
| llama8b | Single agent, 3 steps | 52.5 | 60.0 | 40 |
| llama8b | Multi-agent: free text | 50.0 | 60.9 | 64 |
| llama8b | Multi-agent: JSON schema | 36.5 | 48.1 | 104 |
| llama8b | Multi-agent: fact ledger | 58.3 | 72.2 | 72 |
| llama8b | Single + verifier | 70.0 | 83.8 | 80 |
| llama8b | Free text + verifier | 56.8 | 63.6 | 88 |
| llama8b | Fact ledger + verifier | 65.6 | 78.1 | 64 |

## T8. Judge validity

| check | agreement % | kappa | n |
|---|---|---|---|
| judge 'correct' vs value string present (lexical types) | 86.5 | 0.474 | 8832 |
| P(value string present, given judge correct) | 96.5 |  | 7168 |
| P(judge correct, given value string present) | 88.0 |  | 7864 |
| supporting quote found verbatim in text | 89.8 |  | 16305 |
| judge 1 vs judge 2, 4 labels | 88.0 | 0.663 | 3560 |
| judge 1 vs judge 2, correct vs not | 89.4 | 0.684 | 3560 |

## Cost

| component | usd |
|---|---|
| pipelines (all runs) | 2.57 |
| judge deepseek/deepseek-v4.1-flash-1017#noreason (1525 texts) | 0.67 |
| judge openai/gpt-oss-120b (305 texts) | 0.21 |

Runs with a truncated reply (% by model/condition, nonzero only):

| model | condition | truncated |
|---|---|---|
| llama8b | multi_free_fault_verify | 4.2 |
| llama8b | multi_free_verify | 6.2 |
| llama8b | multi_ledger_fault | 6.2 |
| llama8b | multi_ledger_fault_verify | 16.7 |
| llama8b | multi_ledger_verify | 10.4 |
| llama8b | single_verify | 4.2 |
