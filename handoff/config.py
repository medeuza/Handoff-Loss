"""
Конфигурация экспериментов.
Использовали routerai.ru, стоимость переводили в доллары
по коэффициенту 108.225.
"""

import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
SCEN_DIR = DATA / "scenarios"
RESULTS = ROOT / "results"
FIGURES = RESULTS / "figures"
TABLES = RESULTS / "tables"
CACHE = Path(os.environ.get("HANDOFF_CACHE", ROOT / "cache"))


GENERATOR_MODEL = "anthropic/claude-haiku-5.5"
GENERATOR_OPTS = {"temperature": None}

# На случай превышения лимита токенов или времени ожидания
GENERATOR_OPTS_FALLBACK = {"temperature": None, "reasoning": {"effort": "low"}}

PIPELINE_MODELS = {
    "haiku": "anthropic/claude-haiku-5.5",
    "llama8b": "meta-llama/llama-3.1-8b-instruct",
}

JUDGE_MODEL = "deepseek/deepseek-v4.1-flash-1017#noreason"
JUDGE2_MODEL = "openai/gpt-oss-120b"

# При temperature=None параметр не передаем
MODEL_OPTS = {
    "anthropic/claude-haiku-5.5": {"temperature": None, "reasoning": {"enabled": False}},
    "meta-llama/llama-3.1-8b-instruct": {"temperature": 0.0},
    "deepseek/deepseek-v4.1-flash-1017": {"temperature": 0.0},
    "deepseek/deepseek-v4.1-flash-1017#noreason": {"temperature": 0.0, "reasoning": {"enabled": False}},
    "openai/gpt-oss-120b": {"temperature": 0.0, "reasoning": {"effort": "low"}},
}

# Цены за 1 млн токенов (input, output) в USD на 08.12.2026
PRICES = {
    "anthropic/claude-haiku-5.5": (0.10, 0.50),
    "meta-llama/llama-3.1-8b-instruct": (0.02, 0.04),
    "deepseek/deepseek-v4.1-flash-1017": (0.028, 0.28),
    "openai/gpt-oss-120b": (0.03, 0.15),
}

DEFAULT_MAX_SPEND_USD = 3.0


FACT_TYPES = ["numeric", "date_time", "entity", "negation",
              "conditional", "correction", "buried", "rationale"]

# Типы фактов для эксперимента с заменой значений
LEXICAL_TYPES = ["numeric", "date_time", "entity", "correction"]

DOMAINS = [
    "corporate offsite planning",
    "software release and deployment",
    "database migration project",
    "product marketing campaign launch",
    "office relocation",
    "B2B procurement of lab equipment",
    "wedding catering",
    "academic conference organisation",
    "residential renovation",
    "scientific field trip logistics",
    "commercial photo and video shoot",
    "enterprise customer onboarding",
]

FORMATS = ["meeting transcript", "email thread", "team chat log", "voice-call transcript"]

LABELS = ["correct", "partial", "distorted", "missing"]