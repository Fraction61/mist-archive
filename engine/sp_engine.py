"""Lora's approved SP form has its own earned relationship history."""
import datetime as dt
from curriculum import INDEX

SP_DIALOGUES=[
 '洛拉把侧编后的碎发收向耳后，给你让出夜航桌旁的位置。“今天想一起做哪一关？”她没有追问你从哪里来，只将纸笔推近了一点。',
 '她在航线卡上留了一小块空白。“这里写你的办法。”看见你抬头，她补了一句：“我想听，不是检查。”',
 '你到夜航室时，洛拉还在等一盏迟迟未亮的信号灯。她没有把焦虑藏成命令。“我有点担心。”她说，“可以陪我把这段时间慢慢过完吗？”',
 '洛拉将两张写着不同路线的卡并排放好。“我们不必每次都走同一条路。”她用指尖轻轻碰了碰你的那张，“回来以后，讲给我听就好。”',
]

def sp_unlocked(state):
    affinity=state.get('affinity',{})
    return isinstance(affinity,dict) and isinstance(affinity.get('lora',0),(int,float)) and affinity.get('lora',0)>=100

def ensure_sp_unlock(state):
    records=state.setdefault('spCharacters',{})
    if sp_unlocked(state) and isinstance(records,dict) and 'lora' not in records:
        records['lora']=dict(affinity=0,lessons=[],dialogues=[],unlockedAt=dt.datetime.now(dt.timezone(dt.timedelta(hours=8))).isoformat(timespec='seconds'))

def sp_active(state):
    return sp_unlocked(state) and state.get('appearance',{}).get('lora')=='sp'

def sp_stage(state):
    return min(3,state.get('spCharacters',{}).get('lora',{}).get('affinity',0)//25)

def validate_sp_state(state):
    records=state.get('spCharacters',{})
    if not isinstance(records,dict) or any(cid!='lora' for cid in records): raise ValueError('SP 形态存档格式不正确。')
    clean={}
    if 'lora' in records:
        record=records['lora']
        if not sp_unlocked(state) or not isinstance(record,dict): raise ValueError('普通洛拉好感达到 100 后才能解锁 SP。')
        affinity=record.get('affinity',0); lessons=record.get('lessons',[]); dialogues=record.get('dialogues',[])
        if type(affinity) is not int or not 0<=affinity<=100: raise ValueError('SP 好感度应在 0 到 100 之间。')
        if not isinstance(lessons,list) or any(not isinstance(x,str) or x not in INDEX or (INDEX[x].get('branch') and INDEX[x].get('character')!='lora') for x in lessons): raise ValueError('SP 共同学习记录不正确。')
        if not isinstance(dialogues,list) or any(type(x) is not int or not 0<=x<=3 for x in dialogues): raise ValueError('SP 对话记录不正确。')
        unlocked_at=record.get('unlockedAt','')
        if not isinstance(unlocked_at,str) or len(unlocked_at)>60: raise ValueError('SP 解锁时间不正确。')
        clean['lora']=dict(affinity=affinity,lessons=list(dict.fromkeys(lessons)),dialogues=list(dict.fromkeys(dialogues)),unlockedAt=unlocked_at)
    return clean

def sp_talk(state):
    if not sp_active(state): raise ValueError('请先切换到已解锁的洛拉 SP。')
    ensure_sp_unlock(state); record=state['spCharacters']['lora']; stage=sp_stage(state)
    if stage not in record['dialogues']:
        record['dialogues'].append(stage); record['affinity']=min(100,record['affinity']+3)
    return SP_DIALOGUES[stage]

def award_sp_lesson(state,lesson):
    if not sp_active(state) or (lesson.get('branch') and lesson.get('character')!='lora'): return 0
    ensure_sp_unlock(state); record=state['spCharacters']['lora']
    if lesson['id'] in record['lessons']: return 0
    record['lessons'].append(lesson['id']); previous=record['affinity']
    record['affinity']=min(100,previous+(10 if lesson.get('branch') else 2))
    return record['affinity']-previous
