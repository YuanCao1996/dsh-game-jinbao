#!/usr/bin/env python3
# Analyze Round-4 flash + GPT-Luna game-understanding eval.
import argparse
import collections
import datetime
import json
import math
import statistics

GAMES = ["lol", "lolm", "wzry", "jcc", "jcca"]
GAME_CN = {"lol": "英雄联盟 PC", "lolm": "英雄联盟手游", "wzry": "王者荣耀", "jcc": "金铲铲 PC", "jcca": "金铲铲 App"}
STATE_ORDER = ["lobby", "ready", "champ_select", "loading", "laning", "teamfight", "shop", "dead", "augment", "carousel", "preparation", "combat", "ended"]


def pct(a, q):
    return a[min(len(a) - 1, int(math.ceil(len(a) * q)) - 1)] if a else None


def conf_ece(conf):
    bins = [(0, .6), (.6, .8), (.8, .9), (.9, .98), (.98, 1.01)]
    ece = 0.0
    for lo, hi in bins:
        b = [(c, o) for c, o in conf if lo <= c < hi]
        if b:
            ece += len(b) / len(conf) * abs(statistics.mean(c for c, o in b) - sum(o for c, o in b) / len(b))
    return round(ece, 4)


def summarize(rs, with_conf=True):
    n = len(rs)
    ok = sum(1 for r in rs if r.get("correct"))
    per_game = {}
    for g in GAMES:
        s = [r for r in rs if r.get("game") == g]
        if s:
            per_game[g] = {"n": len(s), "correct": sum(1 for r in s if r.get("correct")),
                           "acc": round(sum(1 for r in s if r.get("correct")) / len(s), 4)}
    per_state = {}
    for st in STATE_ORDER:
        s = [r for r in rs if r.get("label") == st]
        if s:
            per_state[st] = {"n": len(s), "correct": sum(1 for r in s if r.get("correct")),
                             "acc": round(sum(1 for r in s if r.get("correct")) / len(s), 4)}
    lat = sorted(r["ms"] for r in rs if r.get("http_status") == 200 and isinstance(r.get("ms"), (int, float)))
    cost = sum(r.get("computed_list_cost_usd") or 0 for r in rs)
    err = {}
    for r in rs:
        if not r.get("correct"):
            d = err.setdefault(r["id"], {"label": r["label"], "game": r["game"], "preds": []})
            d["preds"].append(r.get("pred"))
    errors = {k: {"label": v["label"], "game": v["game"], "preds": v["preds"], "n": len(v["preds"])}
              for k, v in sorted(err.items(), key=lambda kv: (-len(kv[1]["preds"]), kv[0]))}
    byid = collections.defaultdict(dict)
    for r in rs:
        byid[r["id"]][r["pass"]] = r
    agree = sum(1 for v in byid.values() if len(v) == 2 and v[1].get("pred") == v[2].get("pred"))
    both = sum(1 for v in byid.values() if len(v) == 2 and v[1].get("correct") and v[2].get("correct"))
    one = sum(1 for v in byid.values() if len(v) == 2 and bool(v[1].get("correct")) ^ bool(v[2].get("correct")))
    none = sum(1 for v in byid.values() if len(v) == 2 and not v[1].get("correct") and not v[2].get("correct"))
    out = {
        "n": n, "correct": ok, "acc": round(ok / n, 4) if n else None,
        "macro_endpoint_acc": round(statistics.mean(x["acc"] for x in per_game.values()), 4) if per_game else None,
        "per_game": per_game, "per_state": per_state, "errors": errors,
        "p50_ms": round(statistics.median(lat)) if lat else None,
        "p90_ms": round(pct(lat, .90)) if lat else None,
        "p95_ms": round(pct(lat, .95)) if lat else None,
        "mean_ms": round(statistics.mean(lat)) if lat else None,
        "max_ms": round(max(lat)) if lat else None,
        "pass_agree": agree, "both_correct": both, "one_correct": one, "none_correct": none,
        "cost_total_usd": round(cost, 6),
        "cost_per_call": round(cost / n, 8) if n else None,
        "cost_per_1k": round(cost / n * 1000 * 2, 4) if n else None,
        "cost_per_100k": round(cost / n * 1000 * 2 * 100, 2) if n else None,
        "cost_per_correct": round(cost / ok, 8) if ok else None,
        "avg_in_tokens": round(statistics.mean(r.get("prompt_tokens") or 0 for r in rs), 1),
        "avg_out_tokens": round(statistics.mean(r.get("completion_tokens") or 0 for r in rs), 1),
        "avg_attempts": round(statistics.mean(r.get("attempts") or 1 for r in rs), 2),
        "invalid_json": sum(1 for r in rs if not r.get("valid_json")),
        "http_errors": sum(1 for r in rs if r.get("http_status") != 200 or r.get("error")),
        "empty_content": sum(1 for r in rs if not (r.get("content") or "").strip()),
        "length_finish": sum(1 for r in rs if r.get("finish_reason") == "length"),
        "reasoning_calls": sum(1 for r in rs if (r.get("reasoning_chars") or 0) > 0),
        "confusion": {},
    }
    cm = collections.Counter((r.get("label"), r.get("pred")) for r in rs if not r.get("correct"))
    out["confusion"] = [{"gold": g, "pred": p, "n": c} for (g, p), c in cm.most_common(20)]
    if with_conf:
        conf = [(r.get("confidence"), bool(r.get("correct"))) for r in rs if isinstance(r.get("confidence"), (int, float))]
        out["conf_mean"] = round(statistics.mean(c for c, o in conf), 3) if conf else None
        out["wrong_conf_mean"] = round(statistics.mean(c for c, o in conf if not o), 3) if any(not o for c, o in conf) else None
        out["ece5"] = conf_ece(conf) if conf else None
        out["conf89_error"] = sum(1 for c, o in conf if c >= 0.9 and not o)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--results", default="/tmp/jev-eval/round4_flash_luna/results.json")
    ap.add_argument("--manifest", default="/tmp/jev-eval/round4_flash_luna/manifest.json")
    ap.add_argument("--r3", default="/tmp/jev-eval/round3_summary.json")
    ap.add_argument("--out", default="/tmp/jev-eval/round4_flash_luna/summary.json")
    args = ap.parse_args()
    R = json.load(open(args.results, encoding="utf-8"))
    man = json.load(open(args.manifest, encoding="utf-8"))
    rows = [r for r in R["records"] if r.get("kind") == "call"]
    keys = list(R["models"])
    M = {k: summarize([r for r in rows if r["key"] == k]) for k in keys}
    # ordered rankings
    ranked = sorted(keys, key=lambda k: (-M[k]["acc"], -M[k]["macro_endpoint_acc"], k))
    ranked_macro = sorted(keys, key=lambda k: (-M[k]["macro_endpoint_acc"], -M[k]["acc"], k))
    for i, k in enumerate(ranked, 1):
        M[k]["rank_acc"] = i
    for i, k in enumerate(ranked_macro, 1):
        M[k]["rank_macro"] = i
    # matrices across all models, and per model
    agg_matrix = {}
    for g in GAMES:
        agg_matrix[g] = {}
        for st in STATE_ORDER:
            s = [r for r in rows if r["game"] == g and r["label"] == st]
            if s:
                agg_matrix[g][st] = {"n": len(s), "correct": sum(1 for r in s if r["correct"]),
                                     "acc": round(sum(1 for r in s if r["correct"]) / len(s), 4),
                                     "n_images": sum(1 for m in man if m["game"] == g and m["label"] == st)}
    model_state = {k: M[k]["per_state"] for k in keys}
    # per game/state best model
    best_by_game = {}
    for g in GAMES:
        best_by_game[g] = sorted(keys, key=lambda k: (-(M[k]["per_game"].get(g, {}).get("acc", -1)), k))
    best_by_state = {}
    for st in STATE_ORDER:
        sub = [(k, M[k]["per_state"].get(st, {}).get("acc", -1)) for k in keys if st in M[k]["per_state"]]
        if sub:
            best_by_state[st] = sorted(sub, key=lambda kv: (-kv[1], kv[0]))
    # hard images: aggregate over models/passes
    by_img = collections.defaultdict(lambda: {"n": 0, "ok": 0, "preds": []})
    for r in rows:
        d = by_img[r["id"]]
        d["n"] += 1
        d["ok"] += int(bool(r["correct"]))
        d["preds"].append(r.get("pred"))
    meta = {m["id"]: m for m in man}
    hard = []
    for iid, d in by_img.items():
        m = meta.get(iid, {})
        hard.append({"id": iid, "label": m.get("label"), "game": m.get("game"), "n": d["n"], "ok": d["ok"],
                     "acc": round(d["ok"] / d["n"], 4) if d["n"] else None,
                     "pred_counts": dict(collections.Counter(str(p) for p in d["preds"]))})
    hard.sort(key=lambda x: (x["acc"] if x["acc"] is not None else 1, -x["n"], x["id"]))
    # model agreement on each image (majority/unique)
    # R3 reference
    r3 = {}
    try:
        old = json.load(open(args.r3, encoding="utf-8"))
        for k in keys:
            if k in old.get("models", {}):
                o = old["models"][k]
                r3[k] = {"r3_acc": o.get("acc"), "r3_macro": o.get("macro_endpoint_acc"),
                         "r3_per_game": {g: v.get("acc") for g, v in (o.get("per_game") or {}).items()},
                         "note": "R3 DashScope provider" if k.startswith("qwen") else "R3 OpenCode Go"}
    except Exception as e:
        r3["_error"] = str(e)
    summary = {
        "created_utc": datetime.datetime.utcnow().isoformat() + "Z",
        "round": "round4_flash_luna",
        "dataset": {
            "images": len(man), "passes": 2, "calls_per_model": 2 * len(man),
            "games": dict(collections.Counter(m["game"] for m in man)),
            "labels_by_game": {g: dict(collections.Counter(m["label"] for m in man if m["game"] == g)) for g in GAMES},
            "labels_total": dict(collections.Counter(m["label"] for m in man)),
        },
        "execution": R.get("execution"),
        "models": M,
        "ranking_acc": ranked,
        "ranking_macro": ranked_macro,
        "matrix": agg_matrix,
        "model_state": model_state,
        "best_by_game": best_by_game,
        "best_by_state": best_by_state,
        "hard_images": hard[:40],
        "r3_reference": r3,
        "model_configs": R.get("models"),
    }
    json.dump(summary, open(args.out, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    print("WROTE", args.out)
    # print compact tables
    print("\nOVERALL (acc | macro | per-end | p50/p95 | $/1k imgs)")
    for k in ranked:
        m = M[k]
        print("%-26s %6.1f%% | %6.1f%% | %s | %sms/%sms | $%.4f | invalid=%d http=%d" % (
            k, 100 * m["acc"], 100 * m["macro_endpoint_acc"],
            " ".join("%s %.1f" % (g, 100 * m["per_game"][g]["acc"]) for g in GAMES),
            m["p50_ms"], m["p95_ms"], m["cost_per_1k"], m["invalid_json"], m["http_errors"]))
    print("\nPER-STATE")
    print("%-26s %s" % ("model", " ".join("%-10s" % s for s in STATE_ORDER)))
    for k in ranked:
        print("%-26s %s" % (k, " ".join(("%-10s" % ("%.1f" % (100 * M[k]["per_state"][s]["acc"]))) if s in M[k]["per_state"] else "%-10s" % "-" for s in STATE_ORDER)))
    print("\nTOP HARD IMAGES")
    for h in hard[:20]:
        print(h["id"], h["game"], h["label"], "%d/%d" % (h["ok"], h["n"]), h["pred_counts"])
    print("\nBEST BY GAME")
    for g in GAMES:
        print(g, [(k, M[k]["per_game"][g]["acc"]) for k in best_by_game[g][:3]])
    print("\nR3 REFERENCE", r3)


if __name__ == "__main__":
    main()
