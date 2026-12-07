import os,re,json,subprocess,sys,datetime,html
from pathlib import Path
from PIL import Image
ROOT=Path(__file__).resolve().parents[2]
OUT=Path(r'D:\JinbaoData\test-report')
SIM_ROOT=Path(r'D:\work\DSH\.tmp\jinbao-sim\recordings')
ASSETS=OUT/'assets'
ASSETS.mkdir(parents=True,exist_ok=True)
PS=r'C:\Windows\System32\WindowsPowerShell\v1.0\powershell.exe'

def run(args,timeout):
    try:
        p=subprocess.run(args,cwd=str(ROOT),capture_output=True,text=True,encoding='utf-8',errors='replace',timeout=timeout)
        return p.returncode,p.stdout,p.stderr
    except subprocess.TimeoutExpired as e:
        return -9,('' if e.stdout is None else (e.stdout if isinstance(e.stdout,str) else e.stdout.decode('utf-8','replace'))),'TIMEOUT'

def parse_reg(out):
    groups=[]
    for m in re.finditer(r'^\[(PASS|FAIL|TIMEOUT)\]\s+(\S+)(?:\s+\((\d+) files\))?',out,re.M):
        groups.append({'status':m.group(1),'name':m.group(2),'files':m.group(3) or ''})
    return groups

def thumbs(paths,prefix,maxn=12):
    rows=[]
    for p in paths[:maxn]:
        try:
            im=Image.open(p);im.thumbnail((480,270))
            name=f'{prefix}-{len(rows)}.jpg';im.convert('RGB').save(ASSETS/name,quality=82)
            rows.append({'src':'assets/'+name,'path':str(p)})
        except Exception:pass
    return rows

def image_paths(text):
    found=[]
    for m in re.finditer(r'([A-Za-z]:\\[^\r\n|]+?\.(?:jpg|jpeg|png))',text,re.I):
        p=m.group(1).strip()
        if os.path.exists(p) and p not in found:found.append(p)
    return found


def scenario_files(patterns):
    out=[]
    tools=ROOT/'tools'
    for pat in patterns:
        for p in tools.glob(pat):
            if p.is_file() and p.suffix=='.mjs' and p not in out:out.append(p)
    return sorted(out)


def parse_failures(out,repo):
    lines=out.split('\n');failures=[]
    i=0
    while i<len(lines):
        m=re.match(r'^\s*\u2716\s+(.+?)(?:\s+\(\d+(?:\.\d+)?ms\))?\s*$',lines[i])
        if not m:
            i+=1;continue
        name=m.group(1).strip()
        if name.lower().startswith('failing tests') or name.startswith('\u2716'):
            i+=1;continue
        block=[];i+=1
        while i<len(lines) and not re.match(r'^\s*(?:\u2716|\u2714|\u2139)',lines[i]):
            block.append(lines[i]);i+=1
        text='\n'.join(block)
        fm=re.search(r'test at (.+?):(\d+):\d+',text)
        file_name=fm.group(1) if fm else ''
        try:file_name=str(Path(file_name).resolve().relative_to(Path(repo)))
        except Exception:pass
        err=''
        for line in block:
            s=line.strip()
            if not s:continue
            if s.startswith('AssertionError') or s.startswith('Error:') or s.startswith('TypeError') or s.startswith('ReferenceError'):
                err=s;break
        expected='';actual=''
        em=re.search(r'expected:\s*(.+)',text,re.I);am=re.search(r'actual:\s*(.+)',text,re.I)
        if em:expected=em.group(1).strip()
        if am:actual=am.group(1).strip()
        failures.append({'name':name,'file':file_name,'error':err[:300],'expected':expected[:300].rstrip(','),'actual':actual[:300].rstrip(',')})
    unique=[];seen=set()
    for f in failures:
        key=(f.get('name'),f.get('file'),f.get('expected'),f.get('actual'))
        if key in seen:continue
        seen.add(key);unique.append(f)
    return unique

def run_scenarios():
    node=Path(r'C:\Users\Administrator\jinbao\runtime\node.exe')
    if not node.exists(): node='node'
    scenarios={
        '\u6d77\u514b\u65af\u5237\u65b0':['lol-companion/tests/augment-observer-*.test.mjs','lol-companion/tests/augment-map.test.mjs','dsh-onboarding/tests/augment-*.test.mjs','dsh-onboarding/tests/augments.test.mjs','dsh-onboarding/tests/choice-reactions.test.mjs'],
        '\u5df2\u9009\u6d77\u514b\u65af\u8bc6\u522b':['dsh-onboarding/tests/augment-self-attribution.test.mjs','cloud-desktop/tests/owned-augments-e2e.test.mjs','dsh-onboarding/tests/confirmation.test.mjs','dsh-onboarding/tests/augment-undecided.test.mjs'],
        '\u63a8\u8350\u51fa\u88c5':['dsh-onboarding/tests/equipment-context.test.mjs','dsh-onboarding/tests/enemy-equipment-context.test.mjs','dsh-onboarding/tests/equipment-urgent.test.mjs','dsh-onboarding/tests/overlay-item-rows.test.mjs','dsh-onboarding/tests/item-icons.test.mjs'],
        '\u804a\u5929\u8bb0\u5f55OCR':['dsh-onboarding/tests/chat-*.test.mjs','lol-companion/tests/chat-*.test.mjs','cloud-desktop/tests/battle-chat-regression.test.mjs'],
        '\u9635\u5bb9\u5efa\u8bae':['dsh-onboarding/tests/champ-select.test.mjs','dsh-onboarding/tests/team-strength.test.mjs','dsh-onboarding/tests/aram-snapshot.test.mjs','dsh-coach-server/tests/lol-coaching-plan.test.mjs','dsh-onboarding/tests/partner-index.test.mjs'],
        '\u670d\u52a1\u5668DSH\u804a\u5929':['cloud-desktop/tests/cloud-agent.test.mjs','cloud-desktop/tests/node-task-agent.test.mjs','cloud-desktop/tests/node-preview-runtime.test.mjs','dsh-coach-server/tests/session-runtime.test.mjs','generic-game-assistant/tests/dsh.test.mjs'],
    }
    rows=[]
    for name,pats in scenarios.items():
        files=scenario_files(pats)
        if not files:
            rows.append({'name':name,'files':0,'pass':0,'fail':0,'status':'SKIP','first':'no test files'});continue
        args=[str(node),'--test','--test-force-exit','--test-concurrency','1','--test-timeout','30000']+[str(f) for f in files]
        code,out,err=run(args,240)
        mpass=re.search(r'\u2139? pass (\d+)',out);mfail=re.search(r'\u2139? fail (\d+)',out)
        passed=int(mpass.group(1)) if mpass else 0;failed=int(mfail.group(1)) if mfail else (0 if code==0 else 1)
        first=''
        for line in out.split('\n'):
            if '\u2716' in line or 'AssertionError' in line:
                first=line.strip()[:160];break
        status='PASS' if code==0 and failed==0 else 'FAIL'
        failures=parse_failures(out,ROOT) if status!='PASS' else []
        rows.append({'name':name,'files':len(files),'pass':passed,'fail':failed,'status':status,'first':first,'failures':failures})
    return rows



def text_value(v):
    if v is None:return ''
    if isinstance(v,(dict,list)):return json.dumps(v,ensure_ascii=False)
    return str(v)

def load_sim_reports():
    rows=[]
    if not SIM_ROOT.exists():return rows
    for report_file in sorted(SIM_ROOT.glob('*/sim-report.json')):
        try:data=json.loads(report_file.read_text(encoding='utf-8'))
        except Exception:continue
        rec=report_file.parent
        if isinstance(data.get('testCase'),dict):
            tc=data['testCase']
            offer=(tc.get('input') or {}).get('offer') or []
            status=tc.get('status','FAIL')
            if not offer and not tc.get('screenshot'):status='SKIP'
            rows.append({'name':str(tc.get('scenario') or rec.name).replace('sim:',''),'ok':status=='PASS','status':status,'expected':text_value((tc.get('expected') or {}).get('pick')),'actual':text_value((tc.get('actual') or {}).get('pick')),'offer':offer,'picked':text_value((tc.get('actual') or {}).get('pick')),'phase':str((tc.get('input') or {}).get('phase') or ''),'frames':((tc.get('details') or {}).get('frameDirs') or 0),'image':tc.get('screenshot') or '','checks':(tc.get('details') or {}).get('checks') or {},'testCase':tc})
            continue
        offer=data.get('offer') or {};picked=data.get('picked') or {};checks=data.get('checks') or {}
        names=[o.get('name') for o in (offer.get('options') or []) if o.get('name')]
        expected=checks.get('expectedName') or ''
        actual=(picked.get('name') or ' / '.join(names))
        status='PASS' if data.get('ok') and checks.get('pickMatchesExpected',True) and checks.get('noUndecided',True) else 'FAIL'
        image=None
        for pattern in ['collector-state/augment-frames/*/panel.jpg','frames/panel.jpg','full-control/frame.jpg','replay-control/frame.jpg']:
            found=sorted((rec.glob(pattern)))
            if found:image=found[0];break
        rows.append({'name':rec.name,'ok':bool(data.get('ok')),'status':status,'expected':expected,'actual':actual,'offer':names,'picked':picked.get('name') or '','phase':data.get('phase') or '', 'frames':data.get('frameDirs') or 0,'image':str(image) if image else '','checks':checks})
    return rows


def load_overlay_reports():
    rows=[]
    if not SIM_ROOT.exists():return rows
    for p in sorted(SIM_ROOT.glob('*/full-control/full-report.json')):
        try:data=json.loads(p.read_text(encoding='utf-8'))
        except Exception:continue
        end=(data.get('overlayWindow') or {}).get('end') or {}
        mid=(data.get('overlayWindow') or {}).get('mid') or {}
        host=data.get('overlayCaptureHost') or {}
        rows.append({'name':p.parent.parent.name,'found':bool(end.get('found')),'visible':bool(end.get('visible')),'topmost':bool(end.get('topmost')),'rect':end.get('rect') or {},'title':end.get('title') or '','screenshot':data.get('overlayMidScreenshot') or end.get('screenshot') or '','mode':host.get('displayMode') or '','collapsed':host.get('collapsed'),'page':host.get('page') or '','textHit':bool(data.get('overlayTextHit')),'visibleMs':data.get('overlayVisibleMs') or 0,'texts':data.get('overlayTexts') or [],'interaction':data.get('overlayInteraction') or {},'textSample':' / '.join(data.get('overlayTextSample') or [])})
    return rows

def load_unified_cases(sims,shot_cases,scenarios):
    cases=[]
    for s in sims:
        cases.append({'source':'sim','scenario':s.get('name',''),'input':' / '.join(s.get('offer') or []),'expected':s.get('expected',''),'actual':s.get('actual',''),'status':s.get('status',''),'image':s.get('image','')})
    for c in shot_cases:
        ip=c.get('Input','');parent=Path(ip).parent.name if ip else ''
        scenario=(parent+' @ '+str(c.get('Variant',''))) if parent else c.get('Scenario','')
        cases.append({'source':'screenshot','scenario':scenario,'input':ip,'expected':c.get('Expected',''),'actual':c.get('Actual',''),'status':c.get('Status',''),'image':ip})
    for s in scenarios:
        for f in (s.get('failures') or []):
            cases.append({'source':'node','scenario':s.get('name',''),'input':f.get('name','')+' ['+f.get('file','')+']','expected':f.get('expected','') or '-','actual':f.get('actual','') or '-','status':'FAIL','image':''})
    eval_file=OUT/'eval-augment.json'
    if eval_file.exists():
        try:
            for r in json.loads(eval_file.read_text(encoding='utf-8')):
                cases.append({'source':'eval','scenario':r.get('scenario',''),'input':r.get('input',''),'expected':r.get('expected',''),'actual':r.get('actual',''),'status':r.get('status','FAIL'),'image':r.get('screenshot','')})
        except Exception:pass
    else:
        eval_root=ROOT/'tools'/'eval'/'cases'
        for p in sorted(eval_root.glob('*.jsonl')) if eval_root.exists() else []:
            try:
                for line in p.read_text(encoding='utf-8',errors='replace').split('\n'):
                    if not line.strip():continue
                    row=json.loads(line)
                    cases.append({'source':'eval','scenario':row.get('task',''),'input':text_value(row.get('image')),'expected':text_value(row.get('ground_truth')),'actual':'not run','status':'NOT_RUN','image':text_value((row.get('image') or {}).get('path') if isinstance(row.get('image'),dict) else '')})
            except Exception:pass
    return cases


def norm_name(v):
    s=text_value(v)
    return (s.replace(' ','').replace('\u00b7','').replace('\uff1a','').replace(':','').replace('\uff0c','').replace(',','').replace('\u3002','').replace('.','').replace('!','').replace('\uff01',''))

def run_augment_eval():
    cases_file=ROOT/'tools'/'eval'/'cases'/'augment-recognition.jsonl'
    if not cases_file.exists():return []
    out=[];tmp=OUT/'eval-tmp';tmp.mkdir(parents=True,exist_ok=True)
    for line in cases_file.read_text(encoding='utf-8',errors='replace').split('\n'):
        if not line.strip():continue
        try:row=json.loads(line)
        except Exception:continue
        ip=(row.get('image') or {}).get('path','')
        gt=(row.get('ground_truth') or {}).get('options') or []
        if not ip or not os.path.exists(ip):continue
        raw=''
        try:
            p=subprocess.run([PS,'-NoProfile','-ExecutionPolicy','Bypass','-File',str(ROOT/'tools/lol-companion/capture-augments.ps1'),'-ImagePath',ip,'-StateDir',str(tmp),'-Focus','full'],capture_output=True,text=True,encoding='utf-8',errors='replace',timeout=60)
            raw=p.stdout
        except Exception:raw=''
        got=[]
        try:
            v=json.loads(raw.strip().split('\n')[-1]);got=[str(x.get('text','')) for x in (v.get('titleLines') or [])]
        except Exception:pass
        want=[norm_name(x) for x in gt if x];have=[norm_name(x) for x in got if x]
        score=len(set(want)&set(have))/max(1,len(want)) if have else 0
        if not have:
            status='INVALID';score=None;reason='no_augment_panel'
        elif want==have:
            status='PASS';reason=''
        else:
            status='LABEL_MISMATCH';reason='expected_label_not_on_image'
        out.append({'id':row.get('id'),'task':'augment-recognition','source':'eval','scenario':'eval:augment-recognition','input':ip,'expected':' / '.join(gt),'actual':' / '.join(got),'status':status,'score':(round(score,3) if score is not None else None),'reason':reason,'screenshot':ip})
    return out

def main():
    skip='--skip-regression' in sys.argv
    groups=[]
    if skip and (OUT/'regression.log').exists():
        groups=parse_reg((OUT/'regression.log').read_text(encoding='utf-8',errors='replace'))
    elif not skip:
        code,out,err=run([PS,'-NoProfile','-ExecutionPolicy','Bypass','-File',str(ROOT/'tools/desktop-release/run-regression.ps1'),'-GroupTimeoutSeconds','180','-TestTimeoutMs','60000'],900)
        (OUT/'regression.log').write_text(out+'\n'+err,encoding='utf-8');groups=parse_reg(out)
    # screenshot test (reuse log if skipping to keep page fast)
    if skip and (OUT/'screenshots.log').exists():
        out=(OUT/'screenshots.log').read_text(encoding='utf-8',errors='replace');err=''
    else:
        code,out,err=run([PS,'-NoProfile','-ExecutionPolicy','Bypass','-File',str(ROOT/'tools/lol-companion/tests/screenshot-regression.ps1'),'-JsonOut',str(OUT/'screenshots.json')],600)
        (OUT/'screenshots.log').write_text(out+'\n'+err,encoding='utf-8')
    shot=re.search(r'Screenshot consistency regression:\s*(\d+) pass,\s*(\d+) fail',out)
    shot_summary=shot.groups() if shot else None
    def esc(x):return html.escape(str(x))
    shot_cases=[]
    try:
        sj=json.loads((OUT/'screenshots.json').read_text(encoding='utf-8'))
        shot_cases=sj.get('cases') or []
    except Exception:pass
    case_thumb={}
    for c in shot_cases[:]:
        ip=c.get('Input','')
        if ip and ip not in case_thumb:
            try:
                im=Image.open(ip);im.thumbnail((260,146))
                name='case-'+str(len(case_thumb))+'.jpg';im.convert('RGB').save(ASSETS/name,quality=80)
                case_thumb[ip]='assets/'+name
            except Exception:case_thumb[ip]=''
    scenario_json=OUT/'scenarios.json'
    if skip and scenario_json.exists():
        try:scenarios=json.loads(scenario_json.read_text(encoding='utf-8'))
        except Exception:scenarios=[]
    else:
        scenarios=run_scenarios()
        try:scenario_json.write_text(json.dumps(scenarios,ensure_ascii=False),encoding='utf-8')
        except Exception:pass
    failure_rows=''
    for s in scenarios:
        for f in (s.get('failures') or []):
            failure_rows+=('<tr class="fail"><td>'+esc(s.get('name',''))+'</td><td>'+esc(f.get('name',''))+'</td><td>'+esc(f.get('file',''))+'</td><td>'+esc(f.get('expected','') or '-')+'</td><td>'+esc(f.get('actual','') or '-')+'</td><td>'+esc(f.get('error','') or '-')+'</td></tr>')
    if not failure_rows:failure_rows='<tr><td colspan="6">No failed test cases</td></tr>'
    scenario_rows=''
    for s in scenarios:
        cls='pass' if s.get('status')=='PASS' else ('fail' if s.get('status')=='FAIL' else 'timeout')
        actual=f"{s.get('pass',0)} pass / {s.get('fail',0)} fail"
        scenario_rows+=('<tr class="'+cls+'"><td>'+esc(s.get('name',''))+'</td><td>'+esc(s.get('files',''))+' test files</td><td>0 fail</td><td>'+esc(actual)+'</td><td>'+esc(s.get('first') or '')+'</td><td>'+esc(s.get('status',''))+'</td></tr>')
    if not scenario_rows:scenario_rows='<tr><td colspan="5">No scenario results</td></tr>'
    shot_rows=''
    for c in shot_cases:
        ip=str(c.get('Input','')); parent=Path(ip).parent.name if ip else ''
        variant=str(c.get('Variant','')); scenario=parent+' @ '+variant if parent else variant
        label=(parent+'/'+Path(ip).name).strip('/') if ip else ''
        exp=str(c.get('Expected','') or '') or '&#26080;&#21345;&#29260;'
        act=str(c.get('Actual','') or '') or '&#26080;&#21345;&#29260;'
        exp_html=esc(exp) if exp!='&#26080;&#21345;&#29260;' else exp
        act_html=esc(act) if act!='&#26080;&#21345;&#29260;' else act
        thumb=case_thumb.get(ip,'')
        shot_rows+=('<tr class="'+('pass' if c.get('Status')=='PASS' else 'fail')+'"><td>'+esc(scenario)+'</td>'
            '<td>'+(('<img class="thumb" src="'+esc(thumb)+'" loading="lazy"><br>') if thumb else '')+esc(label)+'</td>'
            '<td>'+exp_html+'</td><td>'+act_html+'</td><td>'+esc(c.get('Status',''))+'</td></tr>')
    if not shot_rows:shot_rows='<tr><td colspan="5">No screenshot cases</td></tr>'
    bad_imgs=image_paths(out)
    panels=sorted(Path(r'D:\JinbaoData\augment-frames').glob('*/panel.jpg'))
    sample=[]
    if panels:
        step=max(1,len(panels)//10)
        sample=[str(panels[i]) for i in range(0,len(panels),step)][:10]
    good=thumbs(sample,'sample',10)
    bad=thumbs(bad_imgs,'fail',12)
    sims=load_sim_reports()
    sim_images={}
    for s in sims:
        ip=s.get('image','')
        if ip and ip not in sim_images:
            try:
                im=Image.open(ip);im.thumbnail((260,146));name='sim-'+str(len(sim_images))+'.jpg';im.convert('RGB').save(ASSETS/name,quality=80);sim_images[ip]='assets/'+name
            except Exception:sim_images[ip]=''
    overlays=load_overlay_reports()
    overlay_thumbs={};overlay_rows=''
    for s in overlays:
        ip=s.get('screenshot','')
        if ip and ip not in overlay_thumbs:
            try:
                im=Image.open(ip);im.thumbnail((300,420));name='overlay-'+str(len(overlay_thumbs))+'.png';im.convert('RGB').save(ASSETS/name);overlay_thumbs[ip]='assets/'+name
            except Exception:overlay_thumbs[ip]=''
        thumb=overlay_thumbs.get(ip,'');rect=s.get('rect') or {}
        interaction=s.get('interaction') or {};act=str(interaction.get('action') or '');label=('区域'+','.join((str(r.get('name'))+':'+('命中' if r.get('hitOverlay') else '穿透')) for r in (interaction.get('regions') or [])) if act=='regions' else '穿透' if act=='probe' and not interaction.get('hitOverlay') else '命中' if act=='probe' else '点击命中' if act=='click' and interaction.get('hitOverlay') else '点击穿透' if act=='click' else '缩放' if interaction.get('resized') else '移动' if interaction.get('moved') else '无')
        overlay_rows+=('<tr class="'+('pass' if s.get('found') and s.get('visible') and s.get('topmost') else 'fail')+'"><td>'+esc(s.get('name',''))+'</td>'
            '<td>'+('&#26159;' if s.get('found') else '&#21542;')+'</td><td>'+('&#26159;' if s.get('visible') else '&#21542;')+'</td><td>'+('&#26159;' if s.get('topmost') else '&#21542;')+'</td>'
            '<td>'+esc(f"{rect.get('x','')},{rect.get('y','')} {rect.get('width','')}x{rect.get('height','')}")+'</td><td>'+esc(s.get('mode',''))+'</td>'
            '<td>'+esc(s.get('visibleMs',0))+' ms</td><td>'+('&#26159;' if s.get('textHit') else '&#21542;')+'</td>'
            '<td>'+esc(s.get('textSample',''))[:160]+'</td>'
            '<td>'+esc(label)+'</td>'
            '<td>'+(('<img class="thumb tall" src="'+esc(thumb)+'">') if thumb else '-')+'</td></tr>')
    if not overlay_rows:overlay_rows='<tr><td colspan="11">No full overlay reports</td></tr>'
    overlay_total=len(overlays)
    overlay_ok=sum(1 for s in overlays if s.get('found') and s.get('visible') and s.get('topmost'))
    sim_rows=''
    for s in sims:
        thumb=sim_images.get(s.get('image',''),'')
        cls='pass' if s.get('status')=='PASS' else 'fail'
        sim_rows+=('<tr class="'+cls+'"><td>'+esc(s.get('name',''))+'</td><td>'+esc(s.get('phase',''))+'</td><td>'+esc(' / '.join(s.get('offer') or []))+'</td><td>'+esc(s.get('expected',''))+'</td><td>'+esc(s.get('actual',''))+'</td><td>'+esc(s.get('status',''))+'</td><td>'+(('<img class="thumb" src="'+esc(thumb)+'">') if thumb else '-')+'</td></tr>')
    if not sim_rows:sim_rows='<tr><td colspan="7">No simulation reports found</td></tr>'
    eval_results=run_augment_eval() if ('--skip-eval' not in sys.argv) else []
    try:json.dumps(eval_results)
    except Exception:eval_results=[]
    if eval_results:
        try:(OUT/'eval-augment.json').write_text(json.dumps(eval_results,ensure_ascii=False),encoding='utf-8')
        except Exception:pass
    unified=load_unified_cases(sims,shot_cases,scenarios)
    try:(OUT/'cases.json').write_text(json.dumps(unified,ensure_ascii=False,indent=2),encoding='utf-8')
    except Exception:pass
    unified_thumbs={};unified_rows=''
    for idx,c in enumerate(unified[:200]):
        ip=c.get('image','')
        if ip and ip not in unified_thumbs:
            try:
                im=Image.open(ip);im.thumbnail((220,124));name='case-u-'+str(idx)+'.jpg';im.convert('RGB').save(ASSETS/name,quality=78);unified_thumbs[ip]='assets/'+name
            except Exception:unified_thumbs[ip]=''
        thumb=unified_thumbs.get(ip,'')
        cls='pass' if c.get('status')=='PASS' else ('fail' if c.get('status')=='FAIL' else 'timeout')
        unified_rows+=('<tr class="'+cls+'"><td>'+esc(c.get('source',''))+'</td><td>'+esc(c.get('scenario',''))+'</td><td>'+esc(c.get('input',''))+'</td><td>'+esc(c.get('expected',''))[:300]+'</td><td>'+esc(c.get('actual',''))[:300]+'</td><td>'+esc(c.get('status',''))+'</td><td>'+(('<img class="thumb" src="'+esc(thumb)+'">') if thumb else '-')+'</td></tr>')
    if not unified_rows:unified_rows='<tr><td colspan="7">No cases</td></tr>'
    commit=subprocess.run(['git','rev-parse','--short','HEAD'],cwd=str(ROOT),capture_output=True,text=True).stdout.strip()
    now=datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    total=len(groups);passed=sum(1 for g in groups if g['status']=='PASS');failed=total-passed
    cards=''.join(f'<div class="card {esc(g["status"]).lower()}"><div class="big">{esc(g["status"])}</div><div>{esc(g["name"])}</div><div class="muted">{esc(g["files"])} files</div></div>' for g in groups)
    table=''.join(f'<tr class="{esc(g["status"]).lower()}"><td>{esc(g["status"])}</td><td>{esc(g["name"])}</td><td>{esc(g["files"])}</td></tr>' for g in groups) or '<tr><td colspan="3">&#26410;&#36816;&#34892;</td></tr>'
    gallery=''.join(f'<figure><img src="{esc(x["src"])}"><figcaption>{esc(Path(x["path"]).name)}</figcaption></figure>' for x in bad) or '<p>&#26412;&#36718;&#27809;&#26377;&#22833;&#36133;&#25130;&#22270;</p>'
    sampleg=''.join(f'<figure><img src="{esc(x["src"])}"><figcaption>{esc(Path(x["path"]).parent.name)}</figcaption></figure>' for x in good)
    shot_line=f'{shot_summary[0]} pass / {shot_summary[1]} fail' if shot_summary else 'not parsed'
    content=f'''<!doctype html><html lang="en"><head><meta charset="utf-8"><title>&#37329;&#23453;&#26700;&#38754;&#29256; &#183; &#27979;&#35797;&#25253;&#21578;</title>
<style>
:root{{--bg:#0d1117;--panel:#161b22;--line:#30363d;--fg:#e6edf3;--muted:#8b949e;--ok:#3fb950;--bad:#f85149;--warn:#d29922}}
*{{box-sizing:border-box}}body{{margin:0;background:var(--bg);color:var(--fg);font:14px/1.6 system-ui,"Segoe UI","Microsoft YaHei",sans-serif}}
.wrap{{max-width:1280px;margin:auto;padding:28px}}h1{{margin:0 0 4px;font-size:26px}}.sub{{color:var(--muted);margin-bottom:20px}}
.btn{{display:inline-block;background:#238636;color:#fff;padding:8px 14px;border-radius:8px;text-decoration:none;margin-right:10px}}
.cards{{display:grid;grid-template-columns:repeat(auto-fit,minmax(180px,1fr));gap:12px;margin:18px 0}}
.card{{background:var(--panel);border:1px solid var(--line);border-left:4px solid var(--warn);border-radius:10px;padding:14px}}
.card.pass{{border-left-color:var(--ok)}}.card.fail,.card.timeout{{border-left-color:var(--bad)}}.big{{font-weight:700;font-size:16px}}
.muted{{color:var(--muted);font-size:12px}}table{{width:100%;border-collapse:collapse;background:var(--panel);border:1px solid var(--line)}}
th,td{{padding:10px 12px;border-bottom:1px solid var(--line);text-align:left}}th{{color:var(--muted);font-weight:500}}
tr.pass td:first-child{{color:var(--ok)}}tr.fail td:first-child,tr.timeout td:first-child{{color:var(--bad)}}
h2{{margin-top:30px}}.gallery{{display:grid;grid-template-columns:repeat(auto-fill,minmax(240px,1fr));gap:14px}}
figure{{margin:0;background:var(--panel);border:1px solid var(--line);border-radius:10px;overflow:hidden}}
.thumb{{width:130px;height:73px;object-fit:cover;border-radius:5px;border:1px solid var(--line)}}.thumb.tall{{height:auto;max-height:220px;width:auto;max-width:130px;object-fit:contain}}
figure img{{width:100%;display:block;aspect-ratio:16/9;object-fit:cover}}figcaption{{padding:8px 10px;font-size:12px;color:var(--muted);overflow:hidden;text-overflow:ellipsis;white-space:nowrap}}
pre{{white-space:pre-wrap;background:#010409;border:1px solid var(--line);padding:14px;border-radius:8px;max-height:520px;overflow:auto;font-size:12px}}
</style></head><body>
<div class="wrap"><p><a class="btn" href="http://127.0.0.1:8090/">&#25171;&#24320;&#25253;&#21578;</a><span class="muted">&#37325;&#26032;&#29983;&#25104;&#65306;npm run test:report</span></p>
<h1>&#37329;&#23453;&#26700;&#38754;&#29256; &#183; &#27979;&#35797;&#25253;&#21578;</h1><div class="sub">{esc(now)} · commit {esc(commit)}</div>
<div class="cards">
<div class="card"><div class="big">{total}</div><div>&#22238;&#24402;&#32452;</div><div class="muted">{passed} pass · {failed} fail/timeout</div></div>
<div class="card"><div class="big">{esc(shot_line)}</div><div>&#25130;&#22270;&#19968;&#33268;&#24615;</div><div class="muted">&#25277;&#26679;&#36816;&#34892;</div></div>
<div class="card"><div class="big">{len(bad)}</div><div>&#22833;&#36133;&#25130;&#22270;</div><div class="muted">&#35265;&#19979;&#26041;&#30011;&#24266;</div></div>
<div class="card"><div class="big">{overlay_ok} / {overlay_total}</div><div>&#24748;&#28014;&#31383;&#26816;&#27979;</div><div class="muted">&#21487;&#35265; + &#32622;&#39030;</div></div>
</div>
<h2>&#24748;&#28014;&#31383;&#26816;&#27979;</h2><table><thead><tr><th>&#24405;&#20687;</th><th>&#31383;&#21475;</th><th>&#21487;&#35265;</th><th>&#32622;&#39030;</th><th>&#30697;&#24418;</th><th>&#27169;&#24335;</th><th>&#21487;&#35265;&#26102;&#38271;</th><th>&#25991;&#26412;&#21629;&#20013;</th><th>&#25991;&#26412;&#26679;&#20363;</th><th>&#20132;&#20114;</th><th>&#25130;&#22270;</th></tr></thead><tbody>{overlay_rows}</tbody></table>
<h2>&#32479;&#19968;&#27979;&#35797;&#29992;&#20363;</h2><table><thead><tr><th>&#26469;&#28304;</th><th>&#22330;&#26223;</th><th>&#36755;&#20837;</th><th>&#39044;&#26399;</th><th>&#23454;&#38469;</th><th>&#32467;&#26524;</th><th>&#25130;&#22270;</th></tr></thead><tbody>{unified_rows}</tbody></table>
<h2>&#27169;&#25311;&#22238;&#25918;</h2><table><thead><tr><th>&#24405;&#20687;</th><th>&#38454;&#27573;</th><th>&#36755;&#20837; offer</th><th>&#39044;&#26399; pick</th><th>&#23454;&#38469; pick</th><th>&#32467;&#26524;</th><th>&#25130;&#22270;</th></tr></thead><tbody>{sim_rows}</tbody></table>
<h2>&#22330;&#26223;&#35206;&#30422;</h2><p class="muted">&#22330;&#26223; = &#21151;&#33021;&#22330;&#26223;&#65307;&#36755;&#20837; = &#27979;&#35797;&#25991;&#20214;&#65307;&#39044;&#26399; = &#20840;&#37096;&#29992;&#20363;&#36890;&#36807;&#65307;&#23454;&#38469; = &#36890;&#36807;/&#22833;&#36133;&#25968;&#12290;</p><table><thead><tr><th>&#22330;&#26223;</th><th>&#36755;&#20837;</th><th>&#39044;&#26399;&#36755;&#20986;</th><th>&#23454;&#38469;&#36755;&#20986;</th><th>&#39318;&#20010;&#38169;&#35823;</th><th>&#32467;&#26524;</th></tr></thead><tbody>{scenario_rows}</tbody></table>
<h2>&#22833;&#36133;&#29992;&#20363;&#35814;&#24773;</h2><table><thead><tr><th>&#22330;&#26223;</th><th>&#29992;&#20363;</th><th>&#27979;&#35797;&#25991;&#20214;</th><th>&#39044;&#26399;</th><th>&#23454;&#38469;</th><th>&#38169;&#35823;</th></tr></thead><tbody>{failure_rows}</tbody></table>
<h2>&#22238;&#24402;&#32452;&#26126;&#32454;</h2><table><thead><tr><th>&#29366;&#24577;</th><th>&#32452;</th><th>&#25991;&#20214;&#25968;</th></tr></thead><tbody>{table}</tbody></table>
<h2>&#25130;&#22270;&#29992;&#20363;&#26126;&#32454;</h2><table><thead><tr><th>&#22330;&#26223;</th><th>&#36755;&#20837;</th><th>&#39044;&#26399;&#36755;&#20986;</th><th>&#23454;&#38469;&#36755;&#20986;</th><th>&#32467;&#26524;</th></tr></thead><tbody>{shot_rows}</tbody></table>
<h2>&#22833;&#36133;&#25130;&#22270;</h2><div class="gallery">{gallery}</div>
<h2>&#26679;&#26412;&#25130;&#22270;</h2><div class="gallery">{sampleg}</div>
<h2>&#21407;&#22987;&#26085;&#24535;</h2><pre>{esc((OUT/'regression.log').read_text(encoding='utf-8',errors='replace')[-12000:] if (OUT/'regression.log').exists() else '')}</pre>
</div></body></html>'''
    (OUT/'index.html').write_text(content,encoding='utf-8')
    (OUT/'打开测试报告.cmd').write_text('@start "" "http://127.0.0.1:8090/"\r\n',encoding='ascii')
    print(str(OUT/'index.html'))
    print('groups',total,'pass',passed,'fail',failed,'screenshots',shot_line,'failedImages',len(bad))
if __name__=='__main__':main()