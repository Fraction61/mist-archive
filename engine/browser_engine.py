import argparse, copy, datetime as dt, hashlib, http.server, json, math, os, re, secrets, sqlite3, subprocess, sys, threading, time, uuid, webbrowser, zipfile
from pathlib import Path
from urllib.parse import urlparse
from curriculum import COURSES, LESSONS, INDEX, FORMULAS, CHARACTERS, SCHEMA
class NativeMySQL:
    ready=False
    def __init__(self,*a): pass
    def supports(self,*a): return False
from sp_engine import ensure_sp_unlock, sp_unlocked, sp_active, validate_sp_state, sp_talk, award_sp_lesson
from story_engine import migrate_state, validate_story_state, story_summaries, story_public, story_action

ROOT=Path(__file__).resolve().parent
DATA=Path(os.environ.get('MIST_ARCHIVE_DATA_DIR','/data')); DATA.mkdir(parents=True,exist_ok=True)
LOCAL_TZ=dt.timezone(dt.timedelta(hours=8))
LOCK=threading.RLock(); TOKEN=secrets.token_hex(24)
STATE_PATH=DATA/'progress.json'
def now(): return dt.datetime.now(LOCAL_TZ).isoformat(timespec='seconds')
def blank(): return dict(schema=3,hiddenStories={},studyBond={},spCharacters={},revision=0,created=now(),updated=now(),entries={},coins=0,purchases=[],equipped={},appearance={},affinity={},dialogues=[],sessions=[],preferences={'minutes':20,'name':'新来的档案员','difficulty':'auto'},visits=[])
def write_json(path,data):
    tmp=path.with_suffix('.tmp'); tmp.write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding='utf-8'); os.replace(tmp,path)
def checkpoint(label='自动存档'):
    folder=DATA/'history'; folder.mkdir(exist_ok=True)
    filename=dt.datetime.now().strftime('%Y%m%d-%H%M%S-%f')+'.json'
    write_json(folder/filename,{'label':label,'state':STATE})
    for old in sorted(folder.glob('*.json'))[:-60]: old.unlink()
def load_state():
    if STATE_PATH.exists():
        try: return migrate_state(json.loads(STATE_PATH.read_text(encoding='utf-8')))
        except (ValueError,OSError):
            damaged=DATA/('progress-damaged-'+str(int(time.time()))+'.json')
            damaged.write_bytes(STATE_PATH.read_bytes())
            for p in sorted((DATA/'history').glob('*.json'),reverse=True):
                try: return migrate_state(json.loads(p.read_text(encoding='utf-8'))['state'])
                except (ValueError,KeyError): pass
    return blank()
STATE=load_state()
NATIVE=NativeMySQL(DATA,SCHEMA)
def save():
    ensure_sp_unlock(STATE)
    STATE['revision']+=1; STATE['updated']=now(); write_json(STATE_PATH,STATE)
def entry(id): return STATE['entries'].setdefault(id,{'attempts':0,'hints':0,'best':0,'draft':INDEX[id]['starter'],'assisted':False,'reviewDue':None,'report':''})
def unlocked(l):
    if l.get('branch'):
        base=STATE['entries'].get(l['base'],{})
        count=sum(1 for x in LESSONS if not x.get('branch') and x['course']==l['course'] and STATE['entries'].get(x['id'],{}).get('best',0)>0)
        return base.get('best',0)>=2 and count>=l['need']
    main=[x for x in LESSONS if x['course']==l['course'] and not x.get('branch')]; i=main.index(l)
    return i==0 or STATE['entries'].get(main[i-1]['id'],{}).get('best',0)>0
def metadata(l):
    return {k:l[k] for k in ['id','course','module','title','concept','branch','base','need','character','mode'] if k in l}|{'unlocked':unlocked(l)}
def catalog():
    return {'courses':COURSES,'lessons':[metadata(l) for l in LESSONS],'state':STATE,'characters':CHARACTERS,'hiddenStories':story_summaries(STATE),'version':'1.3.0','engine':('真实 MySQL '+NATIVE.version+' + 新版语法兼容练习' if NATIVE.ready else 'SQLite 兼容练习引擎 · 非 MySQL 服务'),'native':NATIVE.ready}
def lesson_public(l):
    out={k:v for k,v in l.items() if k not in {'answer','hints','cases','correct','requires','forbids','maxlines','remedialQuestion'}}
    out['sample']=l.get('cases',[{}])[0].get('env',{})
    out['formulaDetail']=FORMULAS.get(l.get('formula'))
    out['entry']=entry(l['id']); out['schema']=SCHEMA if l['kind']=='sql' else None
    if l.get('mode')=='database':
        from database_practice import lesson_schema
        out['schema']=lesson_schema(l)
    out['engine']='真实 MySQL '+NATIVE.version if l['kind']=='sql' and NATIVE.supports(l) else 'SQLite 兼容练习 · MySQL 新版查询语法' if l['kind']=='sql' and NATIVE.ready else 'SQLite 兼容练习 · 非 MySQL 服务'
    return out
def snapshot():
    folder=ROOT/'versions'; folder.mkdir(exist_ok=True)
    path=folder/('雾钟档案馆-v1-'+dt.datetime.now().strftime('%Y%m%d-%H%M%S-%f')+'.zip')
    with zipfile.ZipFile(path,'w',zipfile.ZIP_DEFLATED) as z:
        for p in ROOT.rglob('*'):
            if p.is_file() and not any(x in {'data','versions','__pycache__','.git'} for x in p.relative_to(ROOT).parts): z.write(p,p.relative_to(ROOT))
    return str(path)
def db_fixture(variant=False):
    db=sqlite3.connect(':memory:'); db.executescript('CREATE TABLE letters(id INTEGER PRIMARY KEY,sender TEXT,city TEXT,priority INTEGER,agent_id INTEGER); CREATE TABLE agents(id INTEGER PRIMARY KEY,name TEXT); CREATE TABLE quotes(id INTEGER PRIMARY KEY,trade_date TEXT,price REAL,volume INTEGER);')
    for table,s in SCHEMA.items():
        rows=copy.deepcopy(s['rows'])
        if variant and table=='letters':
            rows[0][2]='Berlin'; rows[1][3]=5; rows[2][1]='Changed'; rows.append([7,'Test','London',2,None])
        if variant and table=='quotes':
            for row in rows: row[2]=row[2]*1.13+2; row[3]+=73
        db.executemany(f'INSERT INTO {table} VALUES ({",".join("?" for _ in s["columns"])})',rows)
    ticks=0
    def timeout():
        nonlocal ticks
        ticks+=1; return 1 if ticks>1500 else 0
    db.set_progress_handler(timeout,1000)
    return db
def same(a,b):
    if a is None or b is None: return a is b
    if isinstance(a,(int,float)) and isinstance(b,(int,float)): return math.isclose(a,b,rel_tol=1e-7,abs_tol=1e-8)
    if isinstance(a,(list,tuple)) and isinstance(b,(list,tuple)): return len(a)==len(b) and all(same(x,y) for x,y in zip(a,b))
    return a==b
def _grade_sql(l,code):
    if l.get("mode")=="database":
        from database_practice import evaluate
        return evaluate(l,code)
    if NATIVE.supports(l): return NATIVE.evaluate(l,code,same)
    clean=re.sub(r'--[^\n]*','',code).strip()
    if len(clean)>12000 or not re.match(r'^(SELECT|WITH)\b',clean,re.I): return {'ok':False,'message':'本关只需要一条 SELECT 或 WITH 查询。'}
    tests=[]; preview=None; columns=[]
    for variant in [False,True]:
        db=db_fixture(variant)
        try:
            def readonly(action,*args):
                return sqlite3.SQLITE_OK if action in {sqlite3.SQLITE_SELECT,sqlite3.SQLITE_READ,sqlite3.SQLITE_FUNCTION,sqlite3.SQLITE_RECURSIVE} else sqlite3.SQLITE_DENY
            db.set_authorizer(readonly)
            cur=db.execute(clean); actual=cur.fetchmany(201); cols=[d[0] for d in cur.description]
            expected=db.execute(l['answer']).fetchall()
            ordered=bool(re.search(r'ORDER\s+BY',l['answer'],re.I))
            if not ordered: actual=sorted(actual,key=repr); expected=sorted(expected,key=repr)
            passed=same(actual,expected)
            if l['id']=='s03': passed=passed and cols==['author']
            tests.append(passed)
            if not variant: preview=actual[:20]; columns=cols
        except sqlite3.Error as e: return {'ok':False,'message':'SQL 提示：'+str(e),'tests':tests}
        finally: db.close()
    return {'ok':all(tests),'tests':tests,'rows':preview,'columns':columns,'message':'两组数据检查通过。' if all(tests) else '结果与要求还有差别。检查列的顺序、筛选边界、排序，以及是否写死了示例值。'}
def _grade_python(l,code):
    try:
        p=subprocess.run([sys.executable,'-X','utf8','-I',str(ROOT/'runner.py')],input=json.dumps({'code':code,'cases':l['cases']}),encoding='utf-8',capture_output=True,timeout=8,cwd=ROOT)
    except subprocess.TimeoutExpired: return {'ok':False,'message':'运行超过 8 秒。检查循环是否能结束，或减少不必要的计算。'}
    try: result=json.loads(p.stdout)
    except ValueError: return {'ok':False,'message':'运行未能完成。请检查是否创建了过大的数据，或尝试分步计算。'}
    if result.get('error'): return {'ok':False,'message':friendly(result['error'])}
    tests=result['tests']; error=next((x.get('error') for x in tests if x.get('error')),None)
    return {'ok':all(t['ok'] for t in tests),'tests':[t['ok'] for t in tests],'actual':tests[0].get('actual'),'output':tests[0].get('output'),'message':friendly(error) if error else ('所有数据检查通过。' if all(t['ok'] for t in tests) else 'result 与任务要求还不一致。检查数据类型、边界和给定变量，别只针对示例作答。')}
def grade_sql(l,code):
    from error_feedback import preflight, annotate
    return preflight(code,'sql') or annotate(_grade_sql(l,code),code,'sql')

def grade_python(l,code):
    from error_feedback import preflight, annotate
    return preflight(code,'python') or annotate(_grade_python(l,code),code,'python')

def friendly(message):
    translations={'SyntaxError':'语法还差一点：检查括号、引号和冒号。','IndentationError':'缩进需要对齐，同一代码块用四个空格。','NameError':'使用了还没有定义的名字，检查拼写和执行顺序。','TypeError':'数据类型不匹配，例如把文字当数字相加。','KeyError':'字典中找不到这个键，检查键名。','IndexError':'列表下标超出范围，下标从 0 开始。','ZeroDivisionError':'分母不能为零，先判断边界。','ModuleNotFoundError':'当前运行环境暂时没有这个库。'}
    return next((v+'\n'+message for k,v in translations.items() if message.startswith(k)),message or '')
def remedial(l):
    if l.get("remedialQuestion"):
        q=l["remedialQuestion"]; return {"question":q[0],"choices":q[1],"correct":q[2]}
    choices_by={
      's01':('SELECT * 中的 * 表示什么？',['所有列','乘法计算','删除记录'],0),
      's08':('找缺失 sender 应用哪个条件？',['sender = 0','sender IS NULL',"sender = 'NULL'"],1),
      's12':('筛选分组后的 COUNT 应用什么？',['WHERE COUNT(*)','HAVING COUNT(*)','LIMIT COUNT(*)'],1),
      's13':('连接关系写在哪里？',['ON 后','LIMIT 后','AS 后'],0),
      's14':('哪种连接保留左表全部行？',['INNER JOIN','LEFT JOIN','只用 WHERE'],1),
      'p01':('result = 3 的意思是？',['判断是否相等','把 3 赋给 result','显示文字 result'],1),
      'p04':('第二项的下标是？',['0','1','2'],1),
      'p06':('score=60 应进入哪个分支？',['通过','复习','报错'],0),
      'p09':('循环求和前，result 应初始化为？',['0','第一个值再全部相加','None'],0),
      'p13':('函数把值交回调用者的关键字？',['print','return','import'],1),
      'p20':('收盘产生的信号何时才能用于本关收益？',['同一日开盘前','下一期','上一期'],1),
      'p21':('从 100 涨到 105 的简单收益是？',['5','0.05','1.05'],1),
      'p22':('先涨 10% 再跌 10% 的累计收益是？',['0%','−1%','1%'],1),
      'p23':('样本标准差的方差分母通常为？',['n','n−1','n+1'],1),
      'p24':('净值 1.2 跌到 0.9 的回撤（本关负值约定）？',['−25%','−30%','25%'],0),
      'p26':('仓位没有变化时，本关换仓成本是？',['0','固定 1%','全部收益'],0),
      'p28':('无风险收益用日收益时，应与哪一种均值比较？',['日收益均值','直接与年收益均值比较','无须统一'],0),
      'p32':('第 i 期本关采用哪个信号？',['signals[i]','signals[i−1]，第一期空仓','signals[i+1]'],1)
    }
    key=l.get('base',l['id'])
    q=choices_by.get(key)
    if not q:
        q=('这一步应采用哪种思路？',[l['hints'][0],'只把示例最终数字写死','忽略本关任务，直接沿用上一关代码'],0)
    return {'question':q[0],'choices':q[1],'correct':q[2]}
def validate_import(s):
    s=migrate_state(s)
    if not isinstance(s.get('entries'),dict): raise ValueError('这不是本程序的有效存档。')
    if len(json.dumps(s))>1800000: raise ValueError('存档过大。')
    new=blank()
    for id,e in s['entries'].items():
        if id not in INDEX or not isinstance(e,dict): continue
        for k in ['best','attempts','hints']:
            if not isinstance(e.get(k,0),int) or e.get(k,0)<0: raise ValueError('存档中的进度数据格式错误。')
        if e.get('best',0)>3 or e.get('hints',0)>3: raise ValueError('存档中的星级或提示数量不合法。')
        e={k:v for k,v in e.items() if k in {'attempts','hints','best','draft','choice','assisted','reviewDue','report','independentAttempts','lastResult','completedAt','lastSeen','remedialDone'}}
        if len(str(e.get('draft','')))>12000: raise ValueError('存档中的代码太长。')
        new['entries'][id]={'attempts':0,'hints':0,'best':0,'draft':INDEX[id]['starter'],'assisted':False,'report':'',**e}
    for k in ['purchases','equipped','appearance','affinity','dialogues','preferences','visits','created']:
        if k in s: new[k]=s[k]
    valid_gifts={c['id']+':'+g['id']:g['cost'] for c in CHARACTERS for g in c['gifts']}
    if not isinstance(new['purchases'],list) or any(x not in valid_gifts for x in new['purchases']): raise ValueError('存档的礼物记录无效。')
    new['purchases']=list(dict.fromkeys(new['purchases']))
    earned=sum((20 if INDEX[k].get('branch') else 12)+5*(e['best']-1) for k,e in new['entries'].items() if e.get('best',0))
    new['coins']=max(0,earned-sum(valid_gifts[x] for x in new['purchases']))
    if not isinstance(new['preferences'],dict) or not isinstance(new['affinity'],dict) or not isinstance(new['equipped'],dict) or not isinstance(new['dialogues'],list) or not isinstance(new['visits'],list): raise ValueError('存档中的角色或设置格式不正确。')
    pref=new['preferences']; difficulty=pref.get('difficulty','auto')
    new['preferences']={'minutes':min(90,max(5,int(pref.get('minutes',20)))),'name':str(pref.get('name','档案员'))[:30],'difficulty':difficulty if difficulty in {'auto','coach','challenge'} else 'auto'}
    new['affinity']={c['id']:min(100,max(0,int(new['affinity'].get(c['id'],0)))) for c in CHARACTERS}
    appearance=new.get('appearance',{})
    if not isinstance(appearance,dict): raise ValueError('存档中的发型设置格式不正确。')
    new['appearance']={c['id']:appearance[c['id']] for c in CHARACTERS if c['id'] in appearance and appearance[c['id']] in {v['id'] for v in c.get('appearances',[])}}
    new['hiddenStories'],new['studyBond']=validate_story_state(s)
    new['spCharacters']=validate_sp_state(s)
    ensure_sp_unlock(new)
    if new['appearance'].get('lora')=='sp' and not sp_unlocked(new): raise ValueError('普通洛拉好感达到 100 后才能解锁 SP。')
    new['revision']=STATE['revision']; return new


def handle_action(self,path,p):
        global STATE
        if path=='/api/shutdown':
            checkpoint('主动关闭前'); save(); threading.Timer(.4,self.server.shutdown).start(); return {'saved':True}
        if path=='/api/draft':
            for id,d in p.get('drafts',{}).items():
                if id in INDEX and unlocked(INDEX[id]):
                    e=entry(id); e['draft']=str(d.get('code',''))[:12000]; e['report']=str(d.get('report',''))[:4000]; e['choice']=d.get('choice')
            save(); return {'saved':STATE['updated'],'revision':STATE['revision']}
        if path=='/api/settings':
            difficulty=p.get('difficulty','auto')
            if difficulty not in {'auto','coach','challenge'}: raise ValueError('请选择可用的学习模式。')
            STATE['preferences']={'minutes':min(90,max(5,int(p.get('minutes',20)))),'name':str(p.get('name','档案员'))[:30],'difficulty':difficulty}; save(); return {'state':STATE}
        if path=='/api/appearance':
            character=next((c for c in CHARACTERS if c['id']==p.get('character')),None)
            if not character or p.get('appearance') not in {v['id'] for v in character.get('appearances',[])}: raise ValueError('请选择已有的发型形态。')
            if character['id']=='lora' and p['appearance']=='sp' and not sp_unlocked(STATE): raise ValueError('普通洛拉好感达到 100 后才能解锁 SP。')
            STATE.setdefault('appearance',{})[character['id']]=p['appearance']; save(); return {'state':STATE}
        if path=='/api/snapshot':
            source=snapshot(); checkpoint('手动备份'); save(); return {'file':source,'state':STATE}
        if path=='/api/restore':
            id=str(p['id'])
            if not re.fullmatch(r'\d{8}-\d{6}-\d{6}\.json',id): raise ValueError('无效的历史记录。')
            target=json.loads((DATA/'history'/id).read_text(encoding='utf-8'))['state']; validated=validate_import(target); checkpoint('恢复前自动备份'); STATE=validated; save(); return {'state':STATE}
        if path=='/api/import':
            validated=validate_import(p['state']); checkpoint('导入前自动备份'); STATE=validated; save(); return {'state':STATE}
        if path=='/api/story':
            story=story_action(STATE,p); save(); return {'story':story,'state':STATE,'hiddenStories':story_summaries(STATE)}
        if path=='/api/unequip':
            c=next((c for c in CHARACTERS if c['id']==p.get('character')),None)
            if c is None: raise ValueError('请选择已有的角色。')
            if c['id'] in STATE['equipped']:
                del STATE['equipped'][c['id']]; save()
            return {'state':STATE,'message':c['name']+'已取消佩戴，礼物仍保留在衣橱。'}
        if path=='/api/purchase':
            if p.get('character')=='lora' and sp_active(STATE): raise ValueError('现有礼物属于普通洛拉，请切回普通形态赠送；SP 好感通过共同学习和对话增加。')
            c=next(c for c in CHARACTERS if c['id']==p['character']); g=next(g for g in c['gifts'] if g['id']==p['gift']); key=c['id']+':'+g['id']
            if key not in STATE['purchases']:
                if STATE['coins']<g['cost']: raise ValueError('雾币还不够，完成主线或提升星级都能获得。')
                checkpoint('购买前'); STATE['coins']-=g['cost']; STATE['purchases'].append(key); STATE['affinity'][c['id']]=min(100,STATE['affinity'].get(c['id'],0)+5)
            STATE['equipped'][c['id']]=g['id']; save(); return {'state':STATE,'message':c['name']+'收下了'+g['name']+'。立绘已更新。'}
        if path=='/api/dialogue':
            cid=p['character']; c=next(c for c in CHARACTERS if c['id']==cid)
            if cid=='lora' and sp_active(STATE):
                message=sp_talk(STATE); save(); return {'state':STATE,'message':message}
            completed=sum(1 for k,e in STATE['entries'].items() if e.get('best',0) and not INDEX[k].get('branch')); stage=min(3,completed//5); key=cid+':'+str(stage)
            bonus=0
            if key not in STATE['dialogues']:
                STATE['dialogues'].append(key); bonus+=3
            claimed=STATE.setdefault('studyBond',{}).get(cid,0)
            bonus+=2*max(0,completed-claimed)
            STATE['studyBond'][cid]=max(claimed,completed)
            if bonus:
                STATE['affinity'][cid]=min(100,STATE['affinity'].get(cid,0)+bonus); save()
            return {'state':STATE,'message':{'shane':'“随你。”她笑得漫不经心，却没有再把椅子往门口挪。过了很久，才低声补上一句：“……你真不用对我这么好。”','lora':'她松开捏皱的袖口：“下次别让我猜。”声音依旧冷，手却把旁边的位置清了出来。“我会试着先问，而不是替你决定。”','selene':'她在纸上补了一个注释：“你可以随时再问。清楚比快更重要。”','eve':'“愿意说明自己不确定的地方，是很好的开始。”她轻轻合上牌盒。'}[cid]}
        id=p.get('id'); l=INDEX[id]
        if not unlocked(l): raise ValueError('这关尚未解锁。')
        e=entry(id)
        if path=='/api/hint':
            if e['hints']>=3: return {'exhausted':True,'message':'本关的三层提示已经看完。可以先补课，再继续原稿或用骨架重做。','state':STATE}
            hint=l['hints'][e['hints']]; e['hints']+=1; e['assisted']=True; save(); return {'hint':hint,'level':e['hints'],'state':STATE}
        if path=='/api/remedial':
            mini=remedial(l); return {'explain':l['explain'],'focus':l['concept'],'steps':l['hints'][:2],'question':mini['question'],'choices':mini['choices']}
        if path=='/api/remedial-check':
            correct=p.get('choice')==remedial(l)['correct']
            if correct:
                e['remedialDone']=True; e['assisted']=True; save()
            return {'ok':correct,'scaffold':l['hints'][-1] if correct else None,'message':'理解检查通过，可以回到原稿，或用代码骨架重做。' if correct else '再读一遍上面的解释：注意本关的概念与边界。','state':STATE}
        if path=='/api/retry':
            checkpoint('独立重做前 · '+l['title'])
            e['assisted']=False; e['independentAttempts']=0; e['draft']=l['starter']; e['choice']=None; e['report']=''
            e.pop('lastResult',None); e.pop('remedialDone',None)
            save(); return {'state':STATE,'starter':l['starter']}
        if path=='/api/grade':
            code=str(p.get('code',''))[:12000]; e['draft']=code; e['report']=str(p.get('report',''))[:4000]; e['attempts']+=1; e['independentAttempts']=e.get('independentAttempts',0)+1
            if l['kind']=='choice': result={'ok':p.get('choice')==l['correct'],'message':'理解正确。' if p.get('choice')==l['correct'] else '再看看条件和概念的区别。'}
            else:
                result=grade_python(l,code) if l['kind']=='python' else grade_sql(l,code)
                if result['ok'] and l.get('requires') and not re.search(l['requires'],code,re.I): result.update(ok=False,message='结果正确，但还没满足本变式指定的方法，请重新读任务。')
                if result['ok'] and l.get('forbids') and re.search(l['forbids'],code,re.I): result.update(ok=False,message='本变式需要换一种方法，当前仍用了受限制的写法。')
                if result['ok'] and l.get('maxlines') and len([line for line in code.splitlines() if line.strip() and not line.strip().startswith('#')])>l['maxlines']: result.update(ok=False,message='本关要求单行实现，请去掉多余执行语句。')
                if l['id']=='p09' and result['ok'] and not re.search(r'\bfor\b',code): result.update(ok=False,message='计算对了！本关请先用 for 循环，内置 sum 会在变式关练习。')
                if l.get('mode')=='report' and result['ok'] and (len(e['report'].strip())<40 or not all(any(w in e['report'] for w in group) for group in [['信号','时点','昨日','延迟'],['成本','费用','换仓'],['限制','假设','滑点','成交']])): result.update(ok=False,message='代码已通过。反思需至少 40 字，包含信号时点、交易成本和模型限制。')
            if result['ok']:
                stars=1 if e.get('assisted') else (3 if e['independentAttempts']<=2 else 2); previous=e['best']; e['best']=max(previous,stars); reward=0
                if previous==0: reward=(20 if l.get('branch') else 12)+5*(stars-1)
                elif stars>previous: reward=5*(stars-previous)
                STATE['coins']+=reward; e['completedAt']=now(); days=1 if stars<3 else 3; e['reviewDue']=(dt.datetime.now(LOCAL_TZ).date()+dt.timedelta(days=days)).isoformat()
                sp_reward=award_sp_lesson(STATE,l)
                if previous==0 and l.get('character') and not (l['character']=='lora' and sp_active(STATE)): STATE['affinity'][l['character']]=min(100,STATE['affinity'].get(l['character'],0)+10)
                if sp_reward: result['spAffinityReward']=sp_reward
                result.update(stars=stars,reward=reward); checkpoint('完成 '+l['title'])
            e['lastResult']={'ok':result['ok'],'time':now()}; save(); result['state']=STATE; result['lessons']=[metadata(x) for x in LESSONS]; return result
        raise ValueError('没有这个操作。')
