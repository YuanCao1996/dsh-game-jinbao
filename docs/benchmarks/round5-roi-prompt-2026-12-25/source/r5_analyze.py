#!/usr/bin/env python3
# Analyze Round-5 prompt checklist and ROI A/B.
import collections
import datetime
import json
import statistics

ROOT = "/tmp/jev-eval/round5"
R4 = json.load(open("/tmp/jev-eval/round4_flash_luna/results.json", encoding="utf-8"))
R5F = json.load(open(ROOT + "/results_full_checklist.json", encoding="utf-8"))
R5R = json.load(open(ROOT + "/results_roi_checklist.json", encoding="utf-8"))
MAN = json.load(open(ROOT + "/manifest.json", encoding="utf-8"))
ROI_MAN = json.load(open(ROOT + "/roi_manifest.json", encoding="utf-8"))
ROI_IDS = [m["id"] for m in ROI_MAN]
KEYS = ["kimi-k3.2-flash", "qwen3.8-flash", "glm-5.3-flash", "mimo-v2.6-flash", "gpt-6-luna"]
STATES = ["lobby", "ready", "champ_select", "loading", "laning", "teamfight", "shop", "dead", "augment", "carousel", "preparation", "combat", "ended"]
GAMES = ["lol", "lolm", "wzry", "jcc", "jcca"]


def calls(j):
    return [r for r in j["records"] if r.get("kind") == "call"]


def summarize(rs, keys=KEYS):
    out = {}
    for k in keys:
        s = [r for r in rs if r["key"] == k]
        n = len(s)
        ok = sum(1 for r in s if r.get("correct"))
        per_state = {}
        for st in STATES:
            x = [r for r in s if r["label"] == st]
            if x:
                per_state[st] = {"n": len(x), "ok": sum(1 for r in x if r.get("correct")),
                                 "acc": round(sum(1 for r in x if r.get("correct")) / len(x), 4)}
        per_game = {}
        for g in GAMES:
            x = [r for r in s if r["game"] == g]
            if x:
                per_game[g] = {"n": len(x), "ok": sum(1 for r in x if r.get("correct")),
                               "acc": round(sum(1 for r in x if r.get("correct")) / len(x), 4)}
        lat = sorted(r["ms"] for r in s if r.get("http_status") == 200 and isinstance(r.get("ms"), (int, float)))
        out[k] = {
            "n": n, "ok": ok, "acc": round(ok / n, 4) if n else None,
            "macro_endpoint_acc": round(statistics.mean(x["acc"] for x in per_game.values()), 4) if per_game else None,
            "per_state": per_state, "per_game": per_game,
            "p50_ms": round(statistics.median(lat)) if lat else None,
            "p95_ms": round(lat[min(len(lat) - 1, int(len(lat) * .95) - 1)]) if lat else None,
            "avg_in_tokens": round(statistics.mean(r.get("prompt_tokens") or 0 for r in s), 1),
            "avg_out_tokens": round(statistics.mean(r.get("completion_tokens") or 0 for r in s), 1),
            "invalid_json": sum(1 for r in s if not r.get("valid_json")),
            "http_errors": sum(1 for r in s if r.get("http_status") != 200 or r.get("error")),
            "cost_usd": round(sum(r.get("computed_list_cost_usd") or 0 for r in s), 6),
            "conf_mean": round(statistics.mean(r.get("confidence") for r in s if isinstance(r.get("confidence"), (int, float))), 3) if s else None,
            "wrong_conf_mean": round(statistics.mean(r.get("confidence") for r in s if not r.get("correct") and isinstance(r.get("confidence"), (int, float))), 3) if any(not r.get("correct") for r in s) else None,
        }
    return out


def state_delta(a, b, st):
    """b - a accuracy on state st, pooled across keys."""
    aa = [r for r in a if r["label"] == st]
    bb = [r for r in b if r["label"] == st]
    if not aa or not bb:
        return None
    acc_a = sum(1 for r in aa if r.get("correct")) / len(aa)
    acc_b = sum(1 for r in bb if r.get("correct")) / len(bb)
    return {"n": len(aa), "a_acc": round(acc_a, 4), "b_acc": round(acc_b, 4), "delta_pt": round((acc_b - acc_a) * 100, 1)}


def main():
    r4 = calls(R4)
    f = calls(R5F)
    r = calls(R5R)
    r4_keys = [x for x in r4 if x["key"] in KEYS]
    r4_roi = [x for x in r4_keys if x["id"] in ROI_IDS]
    f_roi = [x for x in f if x["id"] in ROI_IDS]
    out = {
        "created_utc": datetime.datetime.utcnow().isoformat() + "Z",
        "round": "round5_roi_prompt_ab",
        "design": {
            "baseline": "R4 full-frame + R3 prompt (same 5 models, same 147 frames, 2 passes)",
            "full_checklist": "full-frame + R3 prompt + state checklist (all 147 frames)",
            "roi_checklist": "ROI crop + checklist (35 frames: dead 7, carousel 4, preparation 9, champ_select 15)",
            "keys": KEYS,
            "roi_ids": ROI_IDS,
            "note": "Sequential A/B: R4 baseline -> full checklist (prompt effect); full checklist subset -> ROI checklist (crop effect given checklist). ROI images are targeted crops resized to 512px wide; not a held-out set.",
        },
        "full": {
            "r4_baseline": summarize(r4_keys),
            "full_checklist": summarize(f),
            "state_pooled_delta": {st: state_delta(r4_keys, f, st) for st in STATES},
            "per_model_acc": {k: {"r4": round(sum(1 for x in r4_keys if x["key"] == k and x["correct"]) / 294, 4),
                                    "full_checklist": round(sum(1 for x in f if x["key"] == k and x["correct"]) / 294, 4)} for k in KEYS},
            "per_model_state": {k: {st: {"r4": (sum(1 for x in r4_keys if x["key"] == k and x["label"] == st and x["correct"]) / max(1, sum(1 for x in r4_keys if x["key"] == k and x["label"] == st))),
                                           "full": (sum(1 for x in f if x["key"] == k and x["label"] == st and x["correct"]) / max(1, sum(1 for x in f if x["key"] == k and x["label"] == st)))}
                                      for st in STATES} for k in KEYS},
        },
        "roi_subset": {
            "n_frames": len(ROI_IDS),
            "r4_baseline": summarize(r4_roi),
            "full_checklist": summarize(f_roi),
            "roi_checklist": summarize(r),
            "pooled": {
                "r4": {"n": len(r4_roi), "ok": sum(1 for x in r4_roi if x["correct"]), "acc": round(sum(1 for x in r4_roi if x["correct"]) / len(r4_roi), 4)},
                "full_checklist": {"n": len(f_roi), "ok": sum(1 for x in f_roi if x["correct"]), "acc": round(sum(1 for x in f_roi if x["correct"]) / len(f_roi), 4)},
                "roi_checklist": {"n": len(r), "ok": sum(1 for x in r if x["correct"]), "acc": round(sum(1 for x in r if x["correct"]) / len(r), 4)},
            },
            "state_pooled": {st: {"r4": state_delta(r4_roi, r4_roi, st), "full_vs_r4": state_delta(r4_roi, f_roi, st), "roi_vs_full": state_delta(f_roi, r, st)} for st in STATES if any(x["label"] == st for x in r)},
            "per_model_acc": {k: {"r4": round(sum(1 for x in r4_roi if x["key"] == k and x["correct"]) / max(1, sum(1 for x in r4_roi if x["key"] == k)), 4),
                                    "full": round(sum(1 for x in f_roi if x["key"] == k and x["correct"]) / max(1, sum(1 for x in f_roi if x["key"] == k)), 4),
                                    "roi": round(sum(1 for x in r if x["key"] == k and x["correct"]) / max(1, sum(1 for x in r if x["key"] == k)), 4)} for k in KEYS},
        },
    }
    # ROI examples: cases changed between full and ROI (pooled)
    by = collections.defaultdict(lambda: {"full": [], "roi": []})
    for x in f_roi:
        by[x["id"]]["full"].append(x)
    for x in r:
        by[x["id"]]["roi"].append(x)
    examples = []
    for cid, d in by.items():
        fok = sum(1 for x in d["full"] if x["correct"])
        rok = sum(1 for x in d["roi"] if x["correct"])
        if fok != rok:
            examples.append({"id": cid, "label": d["full"][0]["label"] if d["full"] else None, "full_ok": fok, "roi_ok": rok,
                             "full_preds": dict(collections.Counter(x["pred"] for x in d["full"])),
                             "roi_preds": dict(collections.Counter(x["pred"] for x in d["roi"]))})
    examples.sort(key=lambda x: (x["roi_ok"] - x["full_ok"]))
    out["roi_examples"] = examples
    # invalid / errors details
    out["errors"] = {"full": {"invalid": sum(1 for x in f if not x["valid_json"]), "http": sum(1 for x in f if x["http_status"] != 200 or x.get("error"))},
                     "roi": {"invalid": sum(1 for x in r if not x["valid_json"]), "http": sum(1 for x in r if x["http_status"] != 200 or x.get("error"))}}
    json.dump(out, open(ROOT + "/summary.json", "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    print("WROTE", ROOT + "/summary.json")
    print("\nFULL (R4 -> checklist) per model:")
    for k in KEYS:
        a = out["full"]["r4_baseline"][k]; b = out["full"]["full_checklist"][k]
        print("%-24s %5.1f%% -> %5.1f%% (%+.1fpt) | macro %5.1f -> %5.1f | tokens in %.0f->%.0f" % (
            k, 100 * a["acc"], 100 * b["acc"], 100 * (b["acc"] - a["acc"]), 100 * a["macro_endpoint_acc"], 100 * b["macro_endpoint_acc"], a["avg_in_tokens"], b["avg_in_tokens"]))
    print("\nFULL pooled state deltas (R4 -> checklist):")
    for st in STATES:
        d = out["full"]["state_pooled_delta"][st]
        if d:
            print("%-14s n=%3d %5.1f%% -> %5.1f%% (%+.1fpt)" % (st, d["n"], 100 * d["a_acc"], 100 * d["b_acc"], d["delta_pt"]))
    print("\nROI SUBSET pooled:")
    print(out["roi_subset"]["pooled"])
    for st, d in out["roi_subset"]["state_pooled"].items():
        if d["full_vs_r4"]:
            print("%-14s n=%3d R4 %.1f%% | full+check %.1f%% (%+.1f) | ROI+check %.1f%% (%+.1f vs full)" % (
                st, d["full_vs_r4"]["n"], 100 * d["full_vs_r4"]["a_acc"], 100 * d["full_vs_r4"]["b_acc"], d["full_vs_r4"]["delta_pt"], 100 * d["roi_vs_full"]["b_acc"], d["roi_vs_full"]["delta_pt"]))
    print("\nROI per model (r4 / full / roi):")
    for k in KEYS:
        print(k, out["roi_subset"]["per_model_acc"][k])
    print("\nROI examples (full -> roi):")
    for e in examples[:15]:
        print(e)


if __name__ == "__main__":
    main()
