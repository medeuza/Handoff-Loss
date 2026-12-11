"""
Клиент для работы с LLM API.
Ответы сохраняем в кэш, чтобы повторно не тратить деньги
и получать те же результаты при повторном запуске экспериментов.
"""

from __future__ import annotations

import hashlib
import json
import os
import random
import threading
import time
from dataclasses import asdict, dataclass

from .config import CACHE, DEFAULT_MAX_SPEND_USD, MODEL_OPTS, PRICES, ROOT


@dataclass
class Reply:
    text: str
    model: str
    prompt_tokens: int = 0
    completion_tokens: int = 0
    reasoning_tokens: int = 0
    cost: float = 0.0
    latency: float = 0.0
    finish_reason: str | None = None
    provider: str | None = None
    cached: bool = False

    def usage(self) -> dict:
        d = asdict(self)
        d.pop("text")
        return d


_lock = threading.Lock()
_spent = 0.0


def load_env() -> None:
    path = ROOT / ".env"
    if not path.exists():
        return
    for line in path.read_text().splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))


def _new_client(timeout: float = 120):
    # Создаем новый клиент, чтобы можно было закрыть зависшее соединение
    load_env()
    import openai
    key = os.environ.get("OPENROUTER_API_KEY")
    if not key:
        raise RuntimeError("OPENROUTER_API_KEY is not set: put it in .env (see .env.example)")
    base = os.environ.get("LLM_BASE_URL", "https://openrouter.ai/api/v1")
    http = openai.DefaultHttpxClient()
    return openai.OpenAI(base_url=base, api_key=key, http_client=http, timeout=timeout, max_retries=0), http


def spent() -> float:
    return _spent


def _cache_path(payload: dict):
    blob = json.dumps(payload, sort_keys=True, ensure_ascii=False)
    h = hashlib.sha256(blob.encode()).hexdigest()
    return CACHE / h[:2] / f"{h}.json"


def chat(model: str, messages: list[dict], *, max_tokens: int = 2000,
         temperature: float | None = 0.0, json_mode: bool = False,
         tag: str = "", use_cache: bool = True, opts: dict | None = None) -> Reply:
    opts = dict(MODEL_OPTS.get(model, {}) if opts is None else opts)
    if "temperature" in opts:
        temperature = opts.pop("temperature")
    payload = {"model": model, "messages": messages, "max_tokens": max_tokens,
               "temperature": temperature, "json_mode": json_mode, "opts": opts, "tag": tag}
    path = _cache_path(payload)
    if use_cache and path.exists():
        d = json.loads(path.read_text())
        d["cached"] = True
        return Reply(**d)

    if model.startswith("mock/"):
        from .mock import mock_reply
        reply = Reply(text=mock_reply(model, messages), model=model)
    else:
        reply = _call_openrouter(model, messages, max_tokens, temperature, json_mode, opts)

    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(f".tmp{threading.get_ident()}")
    tmp.write_text(json.dumps(asdict(reply), ensure_ascii=False, indent=1))
    tmp.replace(path)
    return reply


def _call_openrouter(model, messages, max_tokens, temperature, json_mode, opts) -> Reply:
    global _spent
    import openai

    limit = float(os.environ.get("MAX_SPEND_USD", DEFAULT_MAX_SPEND_USD))
    if _spent > limit:
        raise RuntimeError(f"spending limit reached: ${_spent:.2f} > ${limit:.2f}")

    extra = {"usage": {"include": True}}
    if "reasoning" in opts:
        extra["reasoning"] = opts["reasoning"]
    if "provider" in opts:
        extra["provider"] = opts["provider"]

    # Суффикс после # нужен только для выбора параметров модели
    kw = {"model": model.split("#")[0], "messages": messages, "max_tokens": max_tokens,
          "extra_body": extra}
    if temperature is not None:
        kw["temperature"] = temperature
    if json_mode and opts.get("json_mode", True):
        kw["response_format"] = {"type": "json_object"}

    last_err = None
    note = None
    attempt, upstream_left = 0, 10
    while attempt < 4:
        try:
            t0 = time.time()
            deadline = 90 + 0.03 * max_tokens
            client, http = _new_client(timeout=deadline)
            watchdog = threading.Timer(deadline, http.close)
            watchdog.start()
            try:
                r = client.chat.completions.create(**kw)
            finally:
                watchdog.cancel()
                http.close()
            dt = time.time() - t0
            if not r.choices:
                err = getattr(r, "error", None) or r
                if "restricted" in str(err) or "content policy" in str(err):
                    raise _NoRetry(f"no choices in response: {err}")
                raise _UpstreamError(f"no choices in response: {err}")
            ch = r.choices[0]
            text = ch.message.content or ""
            if not text.strip():
                if ch.finish_reason == "content_filter":
                    raise _NoRetry(f"empty completion (finish_reason=content_filter)")
                raise RuntimeError(f"empty completion (finish_reason={ch.finish_reason})")
            u = r.usage
            pt = getattr(u, "prompt_tokens", 0) or 0
            ct = getattr(u, "completion_tokens", 0) or 0
            det = getattr(u, "completion_tokens_details", None)
            rt = (getattr(det, "reasoning_tokens", 0) or 0) if det else 0
            cost = getattr(u, "cost", None)
            if cost is None and getattr(u, "model_extra", None):
                cost = u.model_extra.get("cost")

            # Если API не вернул стоимость, считаем по количеству токенов
            if cost is not None:
                cost = float(cost) / float(os.environ.get("LLM_COST_UNITS_PER_USD", 1.0))
            else:
                pin, pout = PRICES.get(model.split("#")[0], (0.0, 0.0))
                cost = (pt * pin + ct * pout) / 1e6
            provider = getattr(r, "provider", None) or (r.model_extra or {}).get("provider")
            if note:
                provider = f"{provider} ({note})"
            with _lock:
                _spent += float(cost)
            return Reply(text=text, model=getattr(r, "model", model) or model,
                         prompt_tokens=pt, completion_tokens=ct, reasoning_tokens=rt,
                         cost=float(cost), latency=dt, finish_reason=ch.finish_reason,
                         provider=provider)
        except (openai.BadRequestError, openai.AuthenticationError,
                openai.PermissionDeniedError, openai.NotFoundError, _NoRetry) as e:
            raise
        except openai.APIStatusError as e:
            if e.status_code == 402:
                raise
            last_err = e
        except _UpstreamError as e:
            last_err = e
            if "reasoning_effort" in str(e) and extra.get("reasoning", {}).get("enabled") is False:
                # Если нельзя отключить reasoning, ставим минимальный уровень
                extra["reasoning"] = {"effort": "low"}
                note = "reasoning fallback: effort=low"
                continue
            upstream_left -= 1
            if upstream_left > 0:
                time.sleep(1 + 2 * random.random())
                continue
        except Exception as e:
            last_err = e
        time.sleep(min(60.0, 2 ** attempt + random.random()))
        attempt += 1
    raise RuntimeError(f"{model}: giving up after retries: {last_err}")


class _UpstreamError(RuntimeError):
    pass


class _NoRetry(RuntimeError):
    pass


def parse_json(text: str):
    t = text.strip()
    if t.startswith("```"):
        t = t.split("\n", 1)[1] if "\n" in t else t[3:]
        if t.rstrip().endswith("```"):
            t = t.rstrip()[:-3]
    try:
        return json.loads(t)
    except json.JSONDecodeError:
        pass
    start = t.find("{")
    end = t.rfind("}")
    if start >= 0 and end > start:
        return json.loads(t[start:end + 1])
    raise ValueError("no JSON object found in reply")