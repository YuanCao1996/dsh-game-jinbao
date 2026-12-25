#!/usr/bin/env python3
# Round-3 expanded benchmark: 147 frames, 5 endpoints (LoL PC, LOLM, 王者荣耀, JCC PC, JCC App).
# Four chat models run on four worker threads in parallel; per-model order is serial and shuffled per pass.
# Latency therefore reflects multi-model concurrent load, not an isolated single-request baseline.
import argparse, base64, datetime, json, os, random, statistics, sys, threading, time, uuid
import requests
sys.path.insert(0, "/tmp/jev-eval")
import eval_models as E

ROOT = "/tmp/jev-eval/round3"

MOBA_LABELS = ("lobby", "ready", "champ_select", "loading", "laning", "teamfight", "shop", "dead", "augment", "ended", "unknown")
JCC_LABELS = ("lobby", "ready", "preparation", "augment", "carousel", "combat", "ended", "unknown")
JCCA_LABELS = ("lobby", "ready", "loading", "preparation", "augment", "carousel", "combat", "ended", "unknown")

MOBA_PROMPT = """这是《{game_cn}》的一张真实截图。请判断当前最主要、可交互或可感知的游戏状态。只输出 JSON：
{{"state":"<label>","confidence":0.0}}

可选 state：
- lobby：游戏大厅/主界面/组队房间/匹配排队等待（尚未匹配成功或进入选人）
- ready：已匹配到对局，等待点击确认/接受/准备就绪倒计时
- champ_select：英雄选择/禁用/备战选人界面（英雄卡、候选栏、禁用栏等）
- loading：对局加载画面或 VS 加载展示页，尚无完整对局 HUD
- laning：对局内非团战阶段（对线、清线、补刀、走位、打野、游走、推塔等）
- teamfight：对局内多人交战/团战/技能与伤害数字密集/连续击杀播报
- shop：游戏内装备商店或购买/装备面板打开（即使同时阵亡）
- dead：玩家已阵亡：画面变灰/阵亡提示/等待复活倒计时/查看死亡回放等
- augment：强化符文/海克斯/技能强化等选择面板打开（三选一或多选一）
- ended：对局结束/结算/赛后展示（胜利/失败、数据面板、第X名、3D英雄展示等）
- unknown：无法判断

判定优先级（同时出现时）：augment > shop > dead > ready > champ_select > loading > teamfight > laning；lobby/ended 只在明确出现时选。
注意：截图是脱敏缩略图，部分文字/头像/聊天可能被马赛克遮挡；请按可见 UI 结构判断，不要仅因遮挡或分辨率选择 unknown。
confidence 为 0 到 1 的小数。"""

JCC_PROMPT = """这是《金铲铲之战》PC 版的一张真实截图。请判断当前最主要、可交互或可感知的游戏状态。只输出 JSON：
{{"state":"<label>","confidence":0.0}}

可选 state：
- lobby：游戏大厅/主界面/组队房间/匹配排队，尚未开始对局
- ready：已匹配到对局，等待接受对局/准备确认
- preparation：对局内备战/购买/布阵阶段：棋盘、商店、购买经验或刷新按钮可见，棋子尚未进入大规模自动交战
- augment：强化符文选择面板打开（三选一或多选一）
- carousel：共享选秀阶段（圆形选秀台/轮盘，玩家化身围绕选秀圈选英雄）
- combat：对局内战斗阶段：多枚棋子正在自动交战或技能/伤害数字密集
- ended：对局结算/名次展示/赛后总结（第1名、胜利、结算数据等）
- unknown：无法判断

判定优先级（同时出现时）：augment > carousel > ready > combat > preparation；lobby/ended 只在明确出现时选。
注意：截图是脱敏缩略图，部分文字/头像/聊天可能被马赛克遮挡；请按可见 UI 结构判断，不要仅因遮挡或分辨率选择 unknown。
confidence 为 0 到 1 的小数。"""

JCCA_PROMPT = """这是《金铲铲之战》手机 App 版（横屏）的一张真实截图。请判断当前最主要、可交互或可感知的游戏状态。只输出 JSON：
{{"state":"<label>","confidence":0.0}}

可选 state：
- lobby：游戏大厅/主界面/组队房间（开始游戏、活动、商城等），尚未开始对局
- ready：已匹配到对局，出现“对局已找到/接受/拒绝”确认或倒计时
- loading：对局加载画面：插画与提示文案/进度条（尚无完整棋盘 HUD）
- preparation：对局内备战/购买/布阵阶段：棋盘与棋子、底部商店或购买经验可见，棋子尚未大规模自动交战，没有密集伤害数字
- augment：强化符文选择面板打开（如三选一卡牌、“请选择一个强化符文”）
- carousel：共享选秀阶段：圆形选秀台/轮盘，玩家小小英雄围绕选秀圈，英雄或装备环形排列，可出现“轮到你了！”
- combat：对局内战斗阶段：多枚棋子正在自动交战，血条变化、技能特效或伤害数字密集
- ended：对局结算/名次展示/赛后总结（第1名、第2名、第5名、胜利/失败等）
- unknown：无法判断

判定优先级（同时出现时）：augment > carousel > loading > ready > combat > preparation；lobby/ended 只在明确出现时选。
注意：截图是脱敏缩略图，部分昵称/聊天/右侧玩家栏可能被马赛克遮挡；请按可见 UI 结构判断，不要仅因遮挡或分辨率选择 unknown。
confidence 为 0 到 1 的小数。"""

E.SYSTEM = "你是游戏画面状态分类器。只输出一个 JSON 对象，不要解释、不要 Markdown。"


def prompt_for(item):
    if item["game"] == "jcc":
        return JCC_PROMPT
    if item["game"] == "jcca":
        return JCCA_PROMPT
    return MOBA_PROMPT.format(game_cn=item["game_cn"])


def call_with_retry(sess, cfg, env, b64, user_text, attempts=3):
    last = None
    n = 0
    for k in range(attempts):
        n += 1
        r = E.call_model(sess, cfg, env, b64, user_text=user_text)
        last = r
        pred, conf, obj = E.parse_prediction(r.get("content"))
        if r.get("error") is None and r.get("http_status") == 200 and obj is not None:
            r["attempts"] = n
            return r
        if r.get("http_status") in (400, 401, 403, 404):
            break
        if k + 1 < attempts:
            time.sleep(1.5 * (k + 1))
    if last is not None:
        last["attempts"] = n
    return last


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--passes", type=int, default=2)
    ap.add_argument("--out", default="/tmp/jev-eval/round3_results.json")
    ap.add_argument("--threads", type=int, default=0, help="0=one thread per model")
    args = ap.parse_args()
    manifest = json.load(open(os.path.join(ROOT, "manifest.json"), encoding="utf-8"))
    env = E.load_env(E.ENV_FILES)
    E.SESSION = str(uuid.uuid4())
    keys = list(E.MODELS)
    lock = threading.Lock()
    records = []
    t0 = time.time()

    def worker(key):
        cfg = E.MODELS[key]
        sess = requests.Session()
        warm_item = manifest[0]
        b64 = base64.b64encode(open(os.path.join(ROOT, "images", "r3_" + warm_item["id"] + ".jpg"), "rb").read()).decode()
        w = call_with_retry(sess, cfg, env, b64, prompt_for(warm_item))
        w.update({"kind": "warmup", "pass": 0, "id": warm_item["id"], "label": warm_item["label"],
                  "game": warm_item["game"], "game_cn": warm_item.get("game_cn")})
        with lock:
            records.append(w)
        print("WARM", key, w.get("http_status"), w.get("ms"), w.get("attempts"), str(w.get("error"))[:100], flush=True)
        for p in range(1, args.passes + 1):
            order = list(manifest)
            random.Random(7000 + p).shuffle(order)
            for item in order:
                b64 = base64.b64encode(open(os.path.join(ROOT, "images", "r3_" + item["id"] + ".jpg"), "rb").read()).decode()
                r = call_with_retry(sess, cfg, env, b64, prompt_for(item))
                pred, conf, obj = E.parse_prediction(r.get("content"))
                r.update({"kind": "call", "pass": p, "id": item["id"], "label": item["label"],
                          "game": item["game"], "game_cn": item.get("game_cn"), "note": item.get("note", ""),
                          "pred": pred, "confidence": conf, "valid_json": obj is not None,
                          "correct": bool(pred == item["label"])})
                with lock:
                    records.append(r)
                    if len(records) % 20 == 0:
                        print(f"[progress] records={len(records)} elapsed={time.time()-t0:.0f}s last={key} {item['id']} {pred}/{item['label']} {r.get('ms')}ms", flush=True)
            print(f"=== {key} pass {p} done elapsed {time.time()-t0:.0f}s ===", flush=True)

    threads = []
    for key in keys:
        th = threading.Thread(target=worker, args=(key,), name=key, daemon=True)
        th.start()
        threads.append(th)
    for th in threads:
        th.join()
    out = {"created_utc": datetime.datetime.utcnow().isoformat() + "Z",
           "dataset": "round3 expanded 147 frames (LoL 34, LOLM 42, 王者荣耀 30, JCC PC 21, JCC App 20)",
           "execution": {"mode": "4 chat models concurrent, per-model requests serial", "threads": len(keys),
                         "passes": args.passes, "note": "latency measured under concurrent multi-model load; not an isolated baseline"},
           "prompt_versions": {"moba": MOBA_PROMPT, "jcc": JCC_PROMPT, "jcca": JCCA_PROMPT},
           "labels": {"moba": MOBA_LABELS, "jcc": JCC_LABELS, "jcca": JCCA_LABELS},
           "models": E.MODELS, "records": records}
    json.dump(out, open(args.out, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    print("WROTE", args.out, "records", len(records), "elapsed", round(time.time() - t0), flush=True)


if __name__ == "__main__":
    main()
