"""Optional full-affinity stories and explicit migration of version 1 saves."""
import copy
import datetime as dt
import json
from pathlib import Path
from sp_engine import ensure_sp_unlock, sp_unlocked

STORIES=json.loads(Path(__file__).with_name('hidden_stories.json').read_text(encoding='utf-8'))

def migrate_state(state):
    if not isinstance(state,dict): raise ValueError('这不是本程序的有效存档。')
    state=copy.deepcopy(state)
    if state.get('schema')==1:
        state['schema']=2
        state.setdefault('hiddenStories',{})
        state.setdefault('studyBond',{})
    if state.get('schema')==2:
        state['schema']=3
        state['spCharacters']={}
        appearance=state.get('appearance',{})
        if isinstance(appearance,dict) and appearance.get('lora')=='braids':
            appearance['lora']='sp' if sp_unlocked(state) else 'default'
    if state.get('schema')!=3: raise ValueError('这份存档的版本暂不支持。')
    state.setdefault('spCharacters',{})
    state.setdefault('hiddenStories',{})
    state.setdefault('studyBond',{})
    ensure_sp_unlock(state)
    return state

def new_record(mode='quiet'):
    return dict(position=0,choices={},mode=mode,completed=False,note='',letter=0)

def allowed_choices(page,mode):
    return [i for i,c in enumerate(page.get('choices',[])) if mode=='intimate' or not c['intimate']]

def validate_story_state(state):
    records=state.get('hiddenStories',{}); bonds=state.get('studyBond',{})
    if not isinstance(records,dict) or not isinstance(bonds,dict): raise ValueError('剧情存档格式不正确。')
    for cid,value in bonds.items():
        if cid not in STORIES or type(value) is not int or not 0<=value<=72: raise ValueError('陪伴记录不正确。')
    clean={}
    for cid,record in records.items():
        if cid not in STORIES or not isinstance(record,dict): raise ValueError('隐藏档案记录不正确。')
        r=new_record(); r.update({k:v for k,v in record.items() if k in r or k=='completedAt'})
        pages=STORIES[cid]['pages']; pos=r['position']
        if type(pos) is not int or not 0<=pos<=len(pages) or r['mode'] not in {'quiet','intimate'}: raise ValueError('阅读位置不正确。')
        if type(r['completed']) is not bool or (pos==len(pages) and not r['completed']): raise ValueError('完读记录不正确。')
        if not isinstance(r['note'],str) or len(r['note'])>2000 or type(r['letter']) is not int or not 0<=r['letter']<=2: raise ValueError('纪念手记格式不正确。')
        if not isinstance(r['choices'],dict): raise ValueError('剧情选项记录不正确。')
        for key,choice in r['choices'].items():
            if key not in {str(i) for i in range(pos)}: raise ValueError('剧情选项位置不正确。')
            if type(choice) is not int or choice not in allowed_choices(pages[int(key)],r['mode']): raise ValueError('剧情选项不正确。')
        for i in range(pos):
            if pages[i].get('choices') and str(i) not in r['choices']: raise ValueError('缺少已读剧情的选择。')
        if 'completedAt' in r and not isinstance(r['completedAt'],str): raise ValueError('完读时间格式不正确。')
        clean[cid]=r
    return clean,dict(bonds)

def story_summaries(state):
    return {cid:dict(title=s['title'],unlocked=state['affinity'].get(cid,0)>=100,
        started=cid in state.get('hiddenStories',{}),completed=state.get('hiddenStories',{}).get(cid,{}).get('completed',False))
        for cid,s in STORIES.items()}

def story_public(state,cid):
    if cid not in STORIES: raise ValueError('没有这份隐藏档案。')
    if state['affinity'].get(cid,0)<100: raise ValueError('相识程度达到 100 后，这份隐藏档案才会打开。')
    story=STORIES[cid]; r=state.get('hiddenStories',{}).get(cid,new_record()); pos=r['position']
    page=story['pages'][pos] if pos<len(story['pages']) else None
    response=''
    if pos and str(pos-1) in r['choices']:
        response=story['pages'][pos-1]['choices'][r['choices'][str(pos-1)]]['response']
    return dict(id=cid,name=story['name'],title=story['title'],position=pos,total=len(story['pages']),mode=r['mode'],
        started=cid in state.get('hiddenStories',{}),completed=r['completed'],response=response,
        paragraphs=page['paragraphs'] if page else [],choices=[dict(index=i,label=page['choices'][i]['label']) for i in allowed_choices(page,r['mode'])] if page else [],
        keepsake=story['keepsake'] if r['completed'] else None,note=r['note'],letter=r['letter'])

def story_action(state,payload):
    cid=payload.get('character'); story_public(state,cid)
    action=payload.get('action'); records=state.setdefault('hiddenStories',{})
    if action=='begin':
        mode=payload.get('mode')
        if mode not in {'quiet','intimate'}: raise ValueError('请选择阅读方式。')
        old=records.get(cid,{})
        records[cid]=new_record(mode)|{k:old[k] for k in ('completed','completedAt','note','letter') if k in old}
    else:
        if cid not in records: raise ValueError('请先选择阅读方式。')
        r=records[cid]; pages=STORIES[cid]['pages']; pos=r['position']
        if action in {'next','back'}:
            if type(payload.get('position')) is not int or payload['position']!=pos: raise ValueError('阅读位置已更新，请重新打开档案。')
            if action=='back':
                if pos<=0: raise ValueError('已经是第一页。')
                r['position']-=1
                r['choices']={k:v for k,v in r['choices'].items() if int(k)<r['position']}
            else:
                if pos>=len(pages): raise ValueError('已经读完，可以选择重看。')
                if pages[pos].get('choices'):
                    choice=payload.get('choice')
                    if type(choice) is not int or choice not in allowed_choices(pages[pos],r['mode']): raise ValueError('请先选择你想说的话。')
                    r['choices'][str(pos)]=choice
                r['position']+=1
                if r['position']==len(pages):
                    r['completed']=True
                    r.setdefault('completedAt',dt.datetime.now(dt.timezone(dt.timedelta(hours=8))).isoformat(timespec='seconds'))
        elif action=='note':
            if not r['completed']: raise ValueError('读完后即可写纪念手记。')
            note=payload.get('note')
            if not isinstance(note,str) or len(note)>2000: raise ValueError('手记请控制在 2000 字以内。')
            r['note']=note
        elif action=='letter':
            if not r['completed'] or cid!='eve': raise ValueError('请先读完伊芙的隐藏档案。')
            r['letter']=min(2,r['letter']+1)
        else: raise ValueError('没有这个阅读操作。')
    return story_public(state,cid)
