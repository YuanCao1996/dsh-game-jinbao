#!/usr/bin/env python3
# Shared model harness for Round-6 state / augment eval. Public version: gateway URL and key come from environment variables.
# Reuses the Round-3 147-frame / five-endpoint dataset and prompts.
import datetime
import json
import os
import time
import uuid

import requests

ROOT = os.environ.get("EVAL_ROOT", "/tmp/jev-eval/round6")
ENV_FILES = [p for p in os.environ.get("EVAL_ENV_FILES", "").split(":") if p]
GO_URL = os.environ.get("EVAL_GATEWAY_URL", "https://gateway.example.invalid/v1/chat/completions")
MAX_TOKENS = 512
SESSION = str(uuid.uuid4())

# Public list prices (USD / 1M tokens), 2026-12-25. DeepSeek weekday peak multiplier not applied at the eval window.
MODELS = {
    "deepseek-v4.1-flash": {
        "model": "deepseek-v4.1-flash", "in_price": 0.15, "out_price": 0.60,
        "temperature": 0.0, "extra": {"thinking": {"type": "disabled"}},
        "reasoning_mode": "thinking disabled", "family": "flash",
    },
    "deepseek-v4.1-flash-fast": {
        "model": "deepseek-v4.1-flash-fast", "in_price": 0.30, "out_price": 1.20,
        "temperature": 0.0, "extra": {"thinking": {"type": "disabled"}},
        "reasoning_mode": "thinking disabled", "family": "flash",
    },
    "glm-5.3-flash": {
        "model": "glm-5.3-flash", "in_price": 0.15, "out_price": 0.50,
        "temperature": 0.0, "extra": {"thinking": {"type": "disabled"}},
        "reasoning_mode": "thinking disabled", "family": "flash",
    },
    "hy4-flash": {
        "model": "hy4-flash", "in_price": 0.07, "out_price": 0.281,
        "temperature": 0.0, "extra": {"reasoning_effort": "none"},
        "reasoning_mode": "reasoning_effort none (thinking field empty/length with max 512)",
        "family": "flash",
    },
    "kimi-k3.2-flash": {
        "model": "kimi-k3.2-flash", "in_price": 0.30, "out_price": 1.20,
        "temperature": 0.6, "extra": {"reasoning_effort": "none"},
        "reasoning_mode": "reasoning_effort none; temperature fixed 0.6 (provider rejects 0)",
        "family": "flash",
    },
    "mimo-v2.6-flash": {
        "model": "mimo-v2.6-flash", "in_price": 0.14, "out_price": 0.28,
        "temperature": 0.0, "extra": {"thinking": {"type": "disabled"}, "reasoning_effort": "none"},
        "reasoning_mode": "thinking disabled + reasoning_effort none (otherwise hidden reasoning can take 8-15s)",
        "family": "flash",
    },
    "minimax-m3.1-flash": {
        "model": "minimax-m3.1-flash", "in_price": 0.15, "out_price": 0.60,
        "temperature": 0.0, "extra": {"thinking": {"type": "disabled"}},
        "reasoning_mode": "thinking disabled (provider still emits some reasoning_content; max_tokens 512)",
        "family": "flash",
    },
    "qwen3.8-flash": {
        "model": "qwen3.8-flash", "in_price": 0.15, "out_price": 0.47,
        "temperature": 0.0, "extra": {"thinking": {"type": "disabled"}},
        "reasoning_mode": "thinking disabled", "family": "flash",
    },
    "gpt-6-luna": {
        "model": "gpt-6-luna", "in_price": 0.10, "out_price": 0.50,
        "temperature": 0.0, "extra": {"reasoning_effort": "none"},
        "reasoning_mode": "reasoning_effort none (thinking field rejected by openai-responses)",
        "family": "gpt-luna",
    },
    "gpt-5.6-luna": {
        "model": "gpt-5.6-luna", "in_price": 0.20, "out_price": 1.20,
        "temperature": 0.0, "extra": {"reasoning_effort": "none"},
        "reasoning_mode": "reasoning_effort none (thinking field rejected by openai-responses)",
        "family": "gpt-luna",
    },
}


def load_env(paths):
    env = {}
    for p in paths:
        if not os.path.exists(p):
            continue
        for line in open(p, encoding="utf-8", errors="ignore"):
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            k, v = line.split("=", 1)
            if k.startswith("export "):
                k = k[7:]
            env[k.strip()] = v.strip().strip('"').strip("'")
    return env


def call_model(session, cfg, env, image_b64, user_text, system_text):
    now = datetime.datetime.utcnow()
    datestamp = now.strftime("%Y-%m-%dT%H:%M:%SZ")
    headers = {
        "Authorization": "Bearer " + (env.get("EVAL_API_KEY") or env.get("API_KEY", "")),
        "Content-Type": "application/json",
        "User-Agent": "jinbao-model-eval-r6/1.0",
        "x-eval-session": SESSION,
    }
    body = {
        "model": cfg["model"],
        "messages": [
            {"role": "system", "content": system_text},
            {"role": "user", "content": [
                {"type": "image_url", "image_url": {"url": "data:image/jpeg;base64," + image_b64}},
                {"type": "text", "text": user_text},
            ]},
        ],
        "max_tokens": MAX_TOKENS,
        "stream": False,
    }
    if cfg.get("temperature") is not None:
        body["temperature"] = cfg["temperature"]
    body.update(cfg.get("extra") or {})
    start = time.perf_counter()
    error = None
    status = None
    data = None
    raw_text = ""
    try:
        resp = session.post(GO_URL, headers=headers, json=body, timeout=120)
        elapsed = (time.perf_counter() - start) * 1000.0
        status = resp.status_code
        raw_text = resp.text[:2000]
        try:
            data = resp.json()
        except Exception:
            data = None
    except Exception as e:
        elapsed = (time.perf_counter() - start) * 1000.0
        error = type(e).__name__ + ": " + str(e)[:300]
    out = {
        "key": cfg["model"], "provider": "gateway", "utc": datestamp,
        "http_status": status, "ms": round(elapsed, 1), "error": error,
        "request_config": {
            "max_tokens": MAX_TOKENS,
            "temperature": cfg.get("temperature"),
            "extra": cfg.get("extra") or {},
            "reasoning_mode": cfg.get("reasoning_mode"),
        },
    }
    if error is None and status != 200:
        try:
            out["error_body"] = (data.get("error", {}) if isinstance(data, dict) else raw_text)[:500]
        except Exception:
            out["error_body"] = raw_text[:500]
        return out
    if error is None and isinstance(data, dict):
        choices = data.get("choices") or []
        msg = choices[0].get("message", {}) if choices else {}
        content = msg.get("content") or ""
        if isinstance(content, list):
            content = "".join(str(x.get("text", "")) for x in content if isinstance(x, dict))
        out["finish_reason"] = choices[0].get("finish_reason") if choices else None
        out["content"] = str(content)[:1000]
        out["reasoning_chars"] = len(str(msg.get("reasoning_content") or ""))
        usage = data.get("usage") or {}
        out["prompt_tokens"] = usage.get("prompt_tokens")
        out["completion_tokens"] = usage.get("completion_tokens")
        out["total_tokens"] = usage.get("total_tokens")
        if isinstance(usage.get("usage_meta"), dict):
            oc = usage["usage_meta"]
            out["usage_meta"] = {
                "billing_source": oc.get("billing_source"),
                "list_cost": oc.get("list_cost"),
                "allowance": oc.get("allowance"),
            }
        if isinstance(out.get("prompt_tokens"), (int, float)) and isinstance(out.get("completion_tokens"), (int, float)):
            out["computed_list_cost_usd"] = round(
                out["prompt_tokens"] * cfg["in_price"] / 1e6 + out["completion_tokens"] * cfg["out_price"] / 1e6, 9
            )
    return out


ALIASES = {
    "lobby": "lobby", "大厅": "lobby", "queue": "lobby",
    "champ_select": "champ_select", "champselect": "champ_select", "champ select": "champ_select",
    "champ-select": "champ_select", "champion_select": "champ_select", "champion select": "champ_select",
    "select": "champ_select", "选人": "champ_select", "选秀": "champ_select", "准备": "champ_select",
    "loading": "loading", "load": "loading", "加载": "loading",
    "laning": "laning", "lane": "laning", "对线": "laning", "发育": "laning",
    "teamfight": "teamfight", "team_fight": "teamfight", "team fight": "teamfight", "fight": "teamfight", "团战": "teamfight",
    "shop": "shop", "store": "shop", "item_shop": "shop", "出装": "shop", "商店": "shop",
    "augment": "augment", "augment_select": "augment", "augment select": "augment", "强化": "augment", "海克斯": "augment",
    "dead": "dead", "death": "dead", "respawning": "dead", "阵亡": "dead",
    "ended": "ended", "end": "ended", "post_game": "ended", "postgame": "ended", "结束": "ended", "结算": "ended",
    "unknown": "unknown", "不确定": "unknown",
}


def normalize_label(value):
    if value is None:
        return None
    s = str(value).strip().lower().replace("\u3000", " ")
    return ALIASES.get(s, s)


def parse_prediction(content):
    if not content:
        return None, None, None
    text = content.strip()
    if text.startswith("```"):
        text = text.strip("`")
        if text.lower().startswith("json"):
            text = text[4:]
    candidates = [text]
    a, b = text.find("{"), text.rfind("}")
    if a >= 0 and b > a:
        candidates.append(text[a:b + 1])
    for cand in candidates:
        try:
            obj = json.loads(cand)
            if isinstance(obj, dict) and "state" in obj:
                label = normalize_label(obj.get("state"))
                conf = obj.get("confidence")
                try:
                    conf = float(conf) if conf is not None else None
                except Exception:
                    conf = None
                return label, conf, obj
        except Exception:
            pass
    return None, None, None
