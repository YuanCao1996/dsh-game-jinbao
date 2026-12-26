#!/usr/bin/env python3
# Round-9 LoL Summoner's Rift 20-frame state pilot (R6 MOBA prompt, same label set).
import argparse, base64, datetime, json, os, re, sys, threading, time
import requests
ROOT = "/tmp/jev-eval/round9/sr"
CASES = "/tmp/jev-eval/round9/sr/sr_cases.json"
sys.path.insert(0, "/tmp/jev-eval/round4")
import r4_models as E
SYSTEM = "你是游戏画面状态分类器。只输出一个 JSON 对象，不要解释、不要 Markdown。"
USER = '''这是《英雄联盟》的一张真实截图。请判断当前最主要、可交互或可感知的游戏状态。只输出 JSON：
{"state":"<label>","confidence":0.0}

可选 state：
- lobby：游戏大厅/主界面/组队房间/匹配排队等待（尚未匹配成功或进入选人）
- ready：已匹配到对局，等待点击确认/接受/准备就绪倒计时
- champ_select：英雄选择/禁用/备战选人界面（英雄卡、候选栏、禁用栏等）
- loading：对局加载画面或 VS 加载展示页，尚无完整对局 HUD
- laning：对局内非团战阶段（对线、清线、补刀、走位、游走、推塔等）
- jungle：打野/刷野：玩家在野区清理野怪或拿 buff（非对线补刀、非多人团战、非大型资源团）
- teamfight：对局内多人交战/团战/技能与伤害数字密集/连续击杀播报
- shop：游戏内装备商店或购买/装备面板打开（即使同时阵亡）
- dead：玩家已阵亡：画面变灰/阵亡提示/等待复活倒计时/查看死亡回放等
- augment：强化符文/海克斯/技能强化等选择面板打开（三选一或多选一）
- ended：对局结束/结算/赛后展示（胜利/失败、数据面板、第X名、3D英雄展示等）
- unknown：无法判断

判定优先级（同时出现时）：augment > shop > dead > ready > champ_select > loading > teamfight > jungle > laning；lobby/ended 只在明确出现时选。
注意：截图是脱敏缩略图，部分文字/头像/聊天可能被马赛克遮挡；请按可见 UI 结构判断，不要仅因遮挡或分辨率选择 unknown。
confidence 为 0 到 1 的小数。'''
LABELS = ['lobby','ready','champ_select','loading','laning','jungle','teamfight','shop','dead','augment','ended','unknown']
def extract(content):
    if not content: return None
    s = content.strip(); s = re.sub(r'^```(?:json)?\s*', '', s); s = re.sub(r'\s*```$', '', s)
    m = re.search(r'\{.*\}', s, re.S)
    if not m: return None
    try:
        o = json.loads(m.group(0)); return o if isinstance(o, dict) else None
    except Exception: return None
def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--passes', type=int, default=2); ap.add_argument('--threads', type=int, default=10)
    ap.add_argument('--out', default=os.path.join(ROOT, 'results.json')); args = ap.parse_args()
    cases = json.load(open(CASES, encoding='utf-8')); env = E.load_env(E.ENV_FILES); E.SESSION = 'r9sr-' + str(E.uuid.uuid4())
    lock = threading.Lock(); records = []; t0 = time.time()
    def worker(key):
        cfg = E.MODELS[key]; sess = requests.Session()
        for p in range(1, args.passes + 1):
            for c in cases:
                b64 = base64.b64encode(open(c['image']['path'], 'rb').read()).decode()
                r = E.call_model(sess, cfg, env, b64, USER, SYSTEM)
                obj = extract(r.get('content')); pred = obj.get('state') if isinstance(obj, dict) else None
                pred = str(pred).strip().lower() if pred is not None else None
                gt = c['ground_truth']['state']; ok = pred == gt
                r.update({'kind':'call','pass':p,'key':key,'id':c['id'],'pred_obj':obj,'pred_state':pred,'ground_truth':gt,'correct':bool(ok),'valid_json':obj is not None,'valid_label':pred in LABELS})
                with lock:
                    records.append(r)
                if len(records) % 40 == 0: print('[progress] records=%d elapsed=%ds last=%s %s pred=%s gt=%s' % (len(records), time.time()-t0, key, c['id'], pred, gt), flush=True)
        print('=== %s done elapsed %ds ===' % (key, time.time()-t0), flush=True)
    ths=[]
    for key in E.MODELS:
        th=threading.Thread(target=worker,args=(key,),daemon=True); th.start(); ths.append(th)
        while sum(1 for t in ths if t.is_alive()) >= max(1,args.threads): time.sleep(0.2)
    for th in ths: th.join()
    out={'created_utc':datetime.datetime.utcnow().isoformat()+'Z','round':'round9_sr_state_20','task':'state-recognition-sr','cases':cases,'passes':args.passes,'models':E.MODELS,'system':SYSTEM,'user':USER,'records':records}
    json.dump(out,open(args.out,'w',encoding='utf-8'),ensure_ascii=False,indent=2); print('WROTE',args.out,'records',len(records),'elapsed',round(time.time()-t0),flush=True)
if __name__=='__main__': main()
