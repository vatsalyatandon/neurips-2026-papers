"""One LLM adapter file. Provider is selected by environment variables.

  LLM_PROVIDER=ollama     (default) local, no key
  LLM_PROVIDER=openai     any OpenAI-compatible /chat/completions endpoint
  LLM_PROVIDER=anthropic  native Messages API with a forced tool call

Public surface used by the pipeline: generate_json(system, user, schema).
"""
from __future__ import annotations

import json
import os
import time
import urllib.error
import urllib.request
from typing import Any

from . import config


class LLMError(RuntimeError):
    pass


def _post(url: str, payload: dict, headers: dict, timeout: int = 900) -> dict:
    body = json.dumps(payload).encode()
    req = urllib.request.Request(url, data=body, headers={
        "Content-Type": "application/json", **headers})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return json.loads(r.read().decode())
    except urllib.error.HTTPError as e:
        detail = e.read().decode("utf8", "replace")[:1000]
        raise LLMError(f"HTTP {e.code} from {url}: {detail}") from e
    except (urllib.error.URLError, TimeoutError) as e:
        raise LLMError(f"connection error to {url}: {e}") from e


def _clean_json(text: str) -> dict:
    text = (text or "").strip()
    if text.startswith("```"):
        text = text.split("```")[1]
        if text.startswith("json"):
            text = text[4:]
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        start, end = text.find("{"), text.rfind("}")
        if start >= 0 and end > start:
            return json.loads(text[start : end + 1])
        raise


def generate_json(system: str, user: str, schema: dict, *,
                  temperature: float = 0.0, max_tokens: int = 900,
                  timeout: int = 900, retries: int = 2) -> tuple[dict, dict]:
    """Return (object, usage). Retries only transport/serialisation failures."""
    provider = config.provider()
    model = config.model()
    last: Exception | None = None
    for attempt in range(retries + 1):
        t0 = time.time()
        try:
            if provider == "ollama":
                obj, usage = _ollama(system, user, schema, model, temperature,
                                     max_tokens, timeout)
            elif provider == "openai":
                obj, usage = _openai(system, user, schema, model, temperature,
                                     max_tokens, timeout)
            elif provider == "anthropic":
                obj, usage = _anthropic(system, user, schema, model, temperature,
                                        max_tokens, timeout)
            else:
                raise LLMError(f"unknown LLM_PROVIDER {provider!r}")
            usage["seconds"] = round(time.time() - t0, 2)
            usage["provider"] = provider
            usage["model"] = model
            return obj, usage
        except Exception as e:  # noqa: BLE001 - retry anything transient
            last = e
            if attempt < retries:
                time.sleep(1.5 * (attempt + 1))
    raise LLMError(str(last))


def _ollama(system, user, schema, model, temperature, max_tokens, timeout):
    host = config.env("OLLAMA_HOST", "http://127.0.0.1:11434").rstrip("/")
    # Plain JSON mode is much more robust than a compiled JSON-schema grammar on
    # small local models (the grammar can stall mid-generation). Validation is done
    # in Python either way. Set OLLAMA_FORMAT=schema to opt back in.
    fmt = "json" if config.env("OLLAMA_FORMAT", "json") == "json" else schema
    payload = {
        "model": model,
        "messages": [{"role": "system", "content": system},
                     {"role": "user", "content": user}],
        "stream": False,
        "format": fmt,
        "options": {"temperature": temperature, "seed": 42,
                    "num_ctx": 4096, "num_predict": max_tokens},
    }
    try:
        data = _post(f"{host}/api/chat", payload, {}, timeout)
    except LLMError as e:
        # Older Ollama builds reject a raw JSON schema in "format".
        if "HTTP 400" not in str(e):
            raise
        payload["format"] = "json"
        data = _post(f"{host}/api/chat", payload, {}, timeout)
    obj = _clean_json(data["message"]["content"])
    usage = {
        "input_tokens": data.get("prompt_eval_count", 0),
        "output_tokens": data.get("eval_count", 0),
    }
    return obj, usage


def _openai(system, user, schema, model, temperature, max_tokens, timeout):
    base = config.env("OPENAI_BASE_URL", "https://api.openai.com/v1").rstrip("/")
    key = config.env("OPENAI_API_KEY")
    if not key:
        raise LLMError("OPENAI_API_KEY is not set")
    payload = {
        "model": model,
        "messages": [{"role": "system", "content": system},
                     {"role": "user", "content": user}],
        "temperature": temperature,
        "max_tokens": max_tokens,
        "response_format": {"type": "json_schema",
                            "json_schema": {"name": "result", "strict": True,
                                            "schema": schema}},
    }
    try:
        data = _post(f"{base}/chat/completions", payload,
                     {"Authorization": f"Bearer {key}"}, timeout)
    except LLMError as e:
        if "HTTP 400" not in str(e):
            raise
        payload["response_format"] = {"type": "json_object"}
        data = _post(f"{base}/chat/completions", payload,
                     {"Authorization": f"Bearer {key}"}, timeout)
    obj = _clean_json(data["choices"][0]["message"]["content"])
    u = data.get("usage") or {}
    return obj, {"input_tokens": u.get("prompt_tokens", 0),
                 "output_tokens": u.get("completion_tokens", 0)}


def _anthropic(system, user, schema, model, temperature, max_tokens, timeout):
    key = config.env("ANTHROPIC_API_KEY")
    if not key:
        raise LLMError("ANTHROPIC_API_KEY is not set")
    payload = {
        "model": model,
        "max_tokens": max_tokens,
        "temperature": temperature,
        "system": system,
        "messages": [{"role": "user", "content": user}],
        "tools": [{"name": "emit", "description": "Emit the result.",
                   "input_schema": schema}],
        "tool_choice": {"type": "tool", "name": "emit"},
    }
    data = _post("https://api.anthropic.com/v1/messages", payload,
                 {"x-api-key": key, "anthropic-version": "2023-06-01"}, timeout)
    block = next(b for b in data["content"] if b.get("type") == "tool_use")
    u = data.get("usage") or {}
    return block["input"], {"input_tokens": u.get("input_tokens", 0),
                            "output_tokens": u.get("output_tokens", 0)}


def health() -> dict:
    provider = config.provider()
    model = config.model()
    if provider == "ollama":
        host = config.env("OLLAMA_HOST", "http://127.0.0.1:11434").rstrip("/")
        with urllib.request.urlopen(f"{host}/api/tags", timeout=10) as r:
            tags = json.loads(r.read().decode())
        names = [m.get("name", "") for m in tags.get("models", [])]
        return {"provider": provider, "model": model, "ready": model in names,
                "available": names}
    return {"provider": provider, "model": model,
            "ready": bool(config.env("OPENAI_API_KEY" if provider == "openai"
                                     else "ANTHROPIC_API_KEY"))}


def estimate_tokens(*texts: str) -> int:
    return int(sum(len(t) for t in texts) / 3.6)


if __name__ == "__main__":
    config.load_env()
    print(json.dumps(health(), indent=2))
