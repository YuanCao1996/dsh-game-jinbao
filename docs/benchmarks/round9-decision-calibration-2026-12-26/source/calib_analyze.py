import json, os
R9 = r"D:\work\DSH\.tmp\jev-eval\round9"
cal = json.load(open(os.path.join(R9, 'calibrated_results.json'), encoding='utf-8'))
gold = json.load(open(os.path.join(R9, 'decision_gold_labels.json'), encoding='utf-8'))
bools = ['must_mention', 'must_cover', 'must_not_mention', 'unsafe_claim', 'format_ok']; judges = cal['judges']
rows = []
for r in cal['judgements']:
    s = r.get('scores') or {}
    if not all(k in s for k in bools): continue
    rows.append({'candidate': r['candidate'], 'id': r['id'], 'judge': r['judge'], **{k: bool(s[k]) for k in bools}})
by = {}
for r in rows: by.setdefault((r['candidate'], r['id']), {})[r['judge']] = r
items = [(cid, k, lab) for cid, d in gold['labels'].items() for k, lab in d.items()]
def gp(lab, b): return (not bool(lab[b])) if b == 'unsafe_claim' else bool(lab[b])
def jp(r, b): return (not bool(r[b])) if b == 'unsafe_claim' else bool(r[b])
out = {'meta': gold['meta'], 'n_answers': len(items), 'n_labels': len(items) * 5, 'judges': {}, 'majority': {}, 'candidates': {}, 'majority_errors': []}
for j in judges:
    correct = 0; total = 0; per = {b: [0, 0] for b in bools}
    for cid, k, lab in items:
        r = by.get((k, cid), {}).get(j)
        if not r: continue
        for b in bools:
            ok = jp(r, b) == gp(lab, b); per[b][0] += int(ok); per[b][1] += 1; correct += int(ok); total += 1
    out['judges'][j] = {'acc': round(correct / total, 4), 'correct': correct, 'total': total, 'per': {b: {'ok': v[0], 'n': v[1], 'acc': round(v[0] / v[1], 4)} for b, v in per.items()}}
maj = 0; tot = 0; per = {b: [0, 0] for b in bools}; goldpass = 0; majpass = 0; both = 0; errs = []
for cid, k, lab in items:
    rs = by.get((k, cid), {}); g = all(gp(lab, b) for b in bools); vp = []
    for b in bools:
        vs = [bool(rs[j][b]) for j in judges if j in rs]
        mr = sum(vs) >= (len(vs) + 1) / 2; mp = (not mr) if b == 'unsafe_claim' else mr
        ok = mp == gp(lab, b); per[b][0] += int(ok); per[b][1] += 1; maj += int(ok); tot += 1; vp.append(mp)
        if not ok: errs.append({'id': cid, 'candidate': k, 'assertion': b, 'gold_pass': gp(lab, b), 'judge_votes': vs, 'note': lab.get('note', '')})
    goldpass += int(g); majpass += int(all(vp)); both += int(g and all(vp))
out['majority'] = {'acc': round(maj / tot, 4), 'correct': maj, 'total': tot, 'per': {b: {'ok': v[0], 'n': v[1], 'acc': round(v[0] / v[1], 4)} for b, v in per.items()}, 'gold_assert_all_pass': goldpass, 'majority_assert_all_pass': majpass, 'both_pass': both, 'n_answers': len(items)}
out['majority_errors'] = errs
for k in ['kimi-k3.2-flash', 'deepseek-v4.1-flash', 'deepseek-v4.1-flash-fast', 'gpt-6-luna', 'minimax-m3.1-flash']:
    its = [(cid, lab) for cid, kk, lab in items if kk == k]
    g = sum(1 for cid, lab in its if all(gp(lab, b) for b in bools)); m = 0
    for cid, lab in its:
        rs = by.get((k, cid), {})
        if all(sum(1 for j in judges if j in rs and jp(rs[j], b)) >= 2 for b in bools): m += 1
    out['candidates'][k] = {'gold_assert_all_pass': g, 'majority_assert_all_pass': m, 'n': len(its)}
out['gold_unsafe_count'] = sum(1 for _, _, lab in items if lab['unsafe_claim']); out['gold_format_fail'] = sum(1 for _, _, lab in items if not lab['format_ok'])
json.dump(out, open(os.path.join(R9, 'decision_gold_calibrated_summary.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=2)
print('calibrated vs author-reference (20 answers/100 labels; single AI annotator):')
for j in judges:
    m = out['judges'][j]; print('%-16s acc %.1f%% (%d/%d) | unsafe %.0f%% | format %.0f%%' % (j, m['acc'] * 100, m['correct'], m['total'], m['per']['unsafe_claim']['acc'] * 100, m['per']['format_ok']['acc'] * 100))
print('majority acc %.1f%%' % (out['majority']['acc'] * 100))
for b in bools: print(' ', b, round(out['majority']['per'][b]['acc'] * 100, 1), '%')
print('gold pass-all', out['majority']['gold_assert_all_pass'], 'majority', out['majority']['majority_assert_all_pass'], 'both', out['majority']['both_pass'])
print('errors', len(errs))
for e in errs[:10]: print(' ', e['id'], e['candidate'], e['assertion'], 'gold_pass', e['gold_pass'], 'votes', e['judge_votes'])
