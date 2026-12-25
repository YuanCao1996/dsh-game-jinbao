#!/usr/bin/env python3
# Runs on the production host, read-only with respect to app/server state.
# Images were privacy-redacted locally (512x288, chat and right overlay mosaiced).
import argparse
import base64
import datetime
import json
import os
import random
import sys
import time
import uuid

import requests

ROOT = "/tmp/jev-eval"
ENV_FILES = ["/etc/jinbao-desktop/runtime.env", "/etc/jinbao-desktop/vision.env"]

SYSTEM = "你是英雄联盟对局画面状态分类器。只输出一个 JSON 对象，不要解释、不要 Markdown。"

USER = """请判断这张截图当前最主要、可交互/可感知的游戏状态。只输出 JSON：
{"state":"<label>","confidence":0.0}

标签：
- lobby：客户端大厅/组队房间/排队，尚未进入英雄选择
- champ_select：英雄选择/准备界面（选人、备选席、换英雄）
- loading：对局加载画面，尚无完整游戏 HUD
- laning：对局内非交战状态（对线、补刀、清线、走位、推塔）
- teamfight：对局内多人交战/团战/技能特效密集/击杀或团灭播报
- shop：游戏内商店/装备购买面板打开（即使玩家同时阵亡）
- augment：强化符文/海克斯选择面板打开（三选一或四选一）
- dead：玩家已阵亡，显示阵亡提示/等待复活倒计时（且未打开商店或强化面板）
- ended：对局结束/结算画面（胜利/失败/数据面板）
- unknown：确实无法判断

优先级：augment > shop > dead > champ_select > loading > teamfight > laning；lobby/ended 只在明确出现时选。
截图已做隐私脱敏：左侧聊天区、右侧叠加层被马赛克遮挡；请只依据可见游戏画面判断，不要因为遮挡就选 unknown。
confidence 是 0 到 1 的小数，表示你对该标签的把握。
"""

# Prices are published list prices fetched 2026-12-20:
# DashScope Beijing (Qwen): https://www.alibabacloud.com/help/en/model-studio/model-pricing
# OpenCode Go: https://opencode.ai/inference/go/v1/models
# DeepSeek weekday peak UTC 01:00-04:00 and 06:00-10:00 is x2.
MODELS = {
    "qwen3.7-flash": {
        "provider": "dashscope", "model": "qwen3.7-flash", "in_price": 0.028, "out_price": 0.110,
        "price_note": "DashScope Beijing, <=32K tier",
    },
    "qwen3.8-flash": {
        "provider": "dashscope", "model": "qwen3.8-flash", "in_price": 0.113, "out_price": 0.382,
        "price_note": "DashScope Beijing, <=1M tier",
    },
    "deepseek-v4.1-flash": {
        "provider": "go", "model": "deepseek-v4.1-flash", "in_price": 0.15, "out_price": 0.60,
        "price_note": "OpenCode Go list; weekday peak x2",
    },
    "deepseek-v4.1-flash-fast": {
        "provider": "go", "model": "deepseek-v4.1-flash-fast", "in_price": 0.30, "out_price": 1.20,
        "price_note": "OpenCode Go list; weekday peak x2",
    },
}

DS_URL = "https://dashscope.aliyuncs.com/compatible-mode/v1/chat/completions"
GO_URL = "https://opencode.ai/inference/go/openai/v1/chat/completions"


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


def peak_now_utc(now=None):
    now = now or datetime.datetime.utcnow()
    if now.weekday() >= 5:
        return False
    h = now.hour
    return (1 <= h < 4) or (6 <= h < 10)


def effective_price(cfg, now=None):
    f = 2.0 if cfg["provider"] == "go" and peak_now_utc(now) else 1.0
    return cfg["in_price"] * f, cfg["out_price"] * f, f


def call_model(session, cfg, env, image_b64, user_text=USER):
    now = datetime.datetime.utcnow()
    datestamp = now.strftime("%Y-%m-%dT%H:%M:%SZ")
    if cfg["provider"] == "dashscope":
        url = DS_URL
        headers = {
            "Authorization": "Bearer " + env["DESKTOP_DASHSCOPE_API_KEY"],
            "Content-Type": "application/json",
            "User-Agent": "jinbao-model-eval/1.0",
        }
        body = {
            "model": cfg["model"],
            "messages": [
                {"role": "system", "content": SYSTEM},
                {"role": "user", "content": [
                    {"type": "image_url", "image_url": {"url": "data:image/jpeg;base64," + image_b64}},
                    {"type": "text", "text": user_text},
                ]},
            ],
            "temperature": 0.0,
            "max_tokens": 120,
            "stream": False,
            "enable_thinking": False,
        }
    else:
        url = GO_URL
        headers = {
            "Authorization": "Bearer " + env["DESKTOP_OPENCODE_GO_API_KEY"],
            "Content-Type": "application/json",
            "User-Agent": "curl/8.5.0",
            "x-opencode-session": SESSION,
        }
        body = {
            "model": cfg["model"],
            "messages": [
                {"role": "system", "content": SYSTEM},
                {"role": "user", "content": [
                    {"type": "image_url", "image_url": {"url": "data:image/jpeg;base64," + image_b64}},
                    {"type": "text", "text": user_text},
                ]},
            ],
            "temperature": 0.0,
            "max_tokens": 120,
            "stream": False,
            "thinking": {"type": "disabled"},
        }
    start = time.perf_counter()
    error = None
    status = None
    data = None
    raw_text = ""
    try:
        resp = session.post(url, headers=headers, json=body, timeout=90)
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
        "key": cfg["model"], "provider": cfg["provider"], "utc": datestamp,
        "http_status": status, "ms": round(elapsed, 1), "error": error,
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
        if isinstance(usage.get("opencode"), dict):
            oc = usage["opencode"]
            out["opencode"] = {
                "billing_source": oc.get("billing_source"),
                "list_cost": oc.get("list_cost"),
                "allowance": oc.get("allowance"),
            }
        pin, pout, factor = effective_price(cfg, now)
        if isinstance(out.get("prompt_tokens"), (int, float)) and isinstance(out.get("completion_tokens"), (int, float)):
            out["computed_list_cost_usd"] = round(
                out["prompt_tokens"] * pin / 1e6 + out["completion_tokens"] * pout / 1e6, 9
            )
        out["peak_factor"] = factor
    return out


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
    s = str(value).strip().lower()
    s = s.replace("\u3000", " ")
    return ALIASES.get(s, s)


def summarize(records, manifest):
    labels = sorted(set(m["label"] for m in manifest))
    by = {}
    for r in records:
        if r.get("kind") != "call" or r.get("pass") is None:
            continue
        by.setdefault(r["key"], []).append(r)
    for key, rows in by.items():
        ok = [r for r in rows if r.get("correct")]
        valid = [r for r in rows if r.get("pred") is not None]
        lat = sorted(r["ms"] for r in rows if r.get("http_status") == 200 and r.get("ms") is not None)
        p50 = lat[len(lat) // 2] if lat else None
        p95 = lat[min(len(lat) - 1, int(len(lat) * 0.95))] if lat else None
        cost = sum((r.get("computed_list_cost_usd") or 0) for r in rows)
        prompt = [r.get("prompt_tokens") for r in rows if isinstance(r.get("prompt_tokens"), (int, float))]
        comp = [r.get("completion_tokens") for r in rows if isinstance(r.get("completion_tokens"), (int, float))]
        print(f"{key}: n={len(rows)} acc={len(ok)/max(1,len(rows)):.3f} valid={len(valid)/max(1,len(rows)):.3f} "
              f"p50={p50:.0f}ms p95={p95:.0f}ms cost=${cost:.6f} tok_in_avg={(sum(prompt)/len(prompt) if prompt else -1):.1f} tok_out_avg={(sum(comp)/len(comp) if comp else -1):.1f}")
        for lab in labels:
            sub = [r for r in rows if r["label"] == lab]
            if sub:
                print(f"   {lab:12s} {sum(1 for r in sub if r.get('correct'))}/{len(sub)}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--smoke", action="store_true")
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--passes", type=int, default=2)
    ap.add_argument("--keys", default="")
    ap.add_argument("--out", default=os.path.join(ROOT, "results.json"))
    args = ap.parse_args()
    manifest = json.load(open(os.path.join(ROOT, "manifest.json"), encoding="utf-8"))
    if args.limit:
        manifest = manifest[:args.limit]
    env = load_env(ENV_FILES)
    keys = args.keys.split(",") if args.keys else list(MODELS)
    global SESSION
    SESSION = str(uuid.uuid4())
    sessions = {k: requests.Session() for k in keys}
    records = []
    # warmup one call per model; not included in scored rows
    for key in keys:
        cfg = MODELS[key]
        img = base64.b64encode(open(os.path.join(ROOT, "images", manifest[0]["id"] + ".jpg"), "rb").read()).decode()
        w = call_model(sessions[key], cfg, env, img)
        w.update({"kind": "warmup", "pass": 0, "id": manifest[0]["id"], "label": manifest[0]["label"]})
        records.append(w)
        print("WARM", key, w.get("http_status"), w.get("ms"), str(w.get("error"))[:120], str(w.get("content"))[:120], flush=True)

    t0 = time.time()
    for p in range(1, args.passes + 1):
        order = list(manifest)
        random.Random(1000 + p).shuffle(order)
        for idx, item in enumerate(order):
            img = base64.b64encode(open(os.path.join(ROOT, "images", item["id"] + ".jpg"), "rb").read()).decode()
            model_order = list(keys)
            shift = idx % len(model_order)
            model_order = model_order[shift:] + model_order[:shift]
            for key in model_order:
                cfg = MODELS[key]
                r = call_model(sessions[key], cfg, env, img)
                r.update({"kind": "call", "pass": p, "id": item["id"], "label": item["label"], "note": item.get("note", "")})
                pred, conf, obj = parse_prediction(r.get("content"))
                r["pred"] = pred
                r["confidence"] = conf
                r["valid_json"] = obj is not None
                r["correct"] = bool(pred == item["label"])
                records.append(r)
                print(f"P{p} {item['id']} {key}: pred={pred} gold={item['label']} ok={r['correct']} {r.get('ms')}ms", flush=True)
        print(f"=== pass {p} done elapsed {time.time()-t0:.0f}s ===", flush=True)

    result = {
        "created_utc": datetime.datetime.utcnow().isoformat() + "Z",
        "dataset": {"images": len(manifest), "passes": args.passes, "labels": sorted(set(m["label"] for m in manifest)),
                    "source": "redacted 512x288 real captures; Jev not callable from CN egress"},
        "models": {k: MODELS[k] for k in keys},
        "jev": {"status": "not_callable_from_server", "detail": "OpenCode Go returned 403 RegionError: This model is not available in your country", "probe": "2026-12-20, Beijing egress 123.57.130.211"},
        "records": records,
    }
    json.dump(result, open(args.out, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    print("WROTE", args.out, "records", len(records), flush=True)
    summarize(records, manifest)


if __name__ == "__main__":
    main()
