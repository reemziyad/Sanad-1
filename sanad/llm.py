"""The model client (Day 1, Labs 1.2–1.4), kept small and optional.

Provider is chosen from the environment:
- `openrouter` when OPENROUTER_API_KEY is set (free models, OpenAI-compatible API),
- `local` for any OpenAI-compatible server (Ollama, llama.cpp, vLLM) at LOCAL_BASE_URL,
- `offline` otherwise: no model is called; Sanad uses its rules and extractive answers.

Retries: 429 and 5xx are retried with exponential backoff (0.5 s, 1 s), then the fallback models
are tried in order, then the caller falls back to rules (Lab 1.4).
"""
import os
import time
from dataclasses import dataclass, field

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:  # python-dotenv is optional
    pass


class LLMError(Exception):
    pass


PROVIDER = os.getenv("LLM_PROVIDER") or ("openrouter" if os.getenv("OPENROUTER_API_KEY") else "offline")
BASE_URLS = {"openrouter": "https://openrouter.ai/api/v1",
             "local": os.getenv("LOCAL_BASE_URL", "http://127.0.0.1:11434/v1")}
MODEL = os.getenv("LLM_MODEL", "google/gemma-4-31b-it:free" if PROVIDER == "openrouter" else os.getenv("LOCAL_MODEL", "qwen3:4b"))
FALLBACKS = [m for m in os.getenv("LLM_FALLBACKS", "").split(",") if m]
TIMEOUT = float(os.getenv("LLM_TIMEOUT", "20"))
RETRYABLE = {429, 500, 502, 503, 504}


@dataclass
class Ledger:
    """Counts calls and tokens, for the cost per 1,000 requests in the README."""
    calls: int = 0
    input_tokens: int = 0
    output_tokens: int = 0
    errors: list = field(default_factory=list)

    def reset(self):
        self.calls = self.input_tokens = self.output_tokens = 0
        self.errors.clear()


LEDGER = Ledger()


def enabled() -> bool:
    return PROVIDER in BASE_URLS


def _client():
    from openai import OpenAI  # imported here so offline mode needs no openai package
    key = os.getenv("OPENROUTER_API_KEY") if PROVIDER == "openrouter" else os.getenv("LOCAL_API_KEY", "none")
    return OpenAI(base_url=BASE_URLS[PROVIDER], api_key=key, timeout=TIMEOUT, max_retries=0)


def _call(**kwargs) -> str:
    if not enabled():
        raise LLMError("offline")
    from openai import APIStatusError, APITimeoutError, APIConnectionError
    client = _client()
    for model in [MODEL, *FALLBACKS]:
        for attempt in range(3):
            try:
                r = client.chat.completions.create(model=model, temperature=0, **kwargs)
                LEDGER.calls += 1
                if r.usage:
                    LEDGER.input_tokens += r.usage.prompt_tokens or 0
                    LEDGER.output_tokens += r.usage.completion_tokens or 0
                return r.choices[0].message.content or ""
            except APIStatusError as e:
                LEDGER.errors.append(e.status_code)
                if e.status_code not in RETRYABLE:
                    raise LLMError(f"status {e.status_code}") from e
            except (APITimeoutError, APIConnectionError) as e:
                LEDGER.errors.append(type(e).__name__)
            if attempt < 2:
                time.sleep(0.5 * 2 ** attempt)
    raise LLMError("all models failed")


def complete_json(messages: list[dict], schema: dict) -> str:
    try:
        return _call(messages=messages, response_format={
            "type": "json_schema", "json_schema": {"name": "EmergencyMessage", "schema": schema}})
    except LLMError as e:
        if str(e).startswith("status 400"):  # model without json_schema support: ask in plain text
            return _call(messages=messages)
        raise


def complete_text(messages: list[dict]) -> str:
    return _call(messages=messages)


def describe() -> dict:
    return {"provider": PROVIDER, "model": MODEL if enabled() else "rules (no model)"}
