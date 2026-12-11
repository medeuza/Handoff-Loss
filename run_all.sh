#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
PY=${PYTHON:-python}
$PY scripts/01_generate_scenarios.py --n 48 
$PY scripts/02_run_pipelines.py || echo "note: some runs could not be completed (see above); continuing"
$PY scripts/03_judge.py                               
$PY scripts/03_judge.py --judge openai/gpt-oss-120b --sample 0.2 --name judge2
$PY scripts/04_analyze.py
$PY scripts/05_examples.py
