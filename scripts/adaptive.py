"""Rebuild topic evidence from versioned attempts, without storing a second profile."""
from datetime import date, timedelta
from records import effective_payload

INTERVALS=(1,3,7,14,30)

def outcome(p):
    if p['result']=='review':return '待复核'
    if p['result']=='wrong':return '答错'
    if p['assisted']:return '提示后答对'
    if p['confidence']!='sure':return '答对但没把握'
    return '独立答对'


def profiles(bank,history):
    groups={}
    for row in history:
        key=row['question'];p=effective_payload(row)
        if key not in bank or 'parent' in p:continue
        latest = groups.setdefault(bank[key][0]['id'], {})
        latest.pop(key, None)
        latest[key] = outcome(p)
    result={}
    for topic,latest in groups.items():
        recent=list(latest.values())[-8:]
        solid=sum(v=='独立答对' for v in recent)
        gaps=sum(v not in ('独立答对','待复核') for v in recent)
        strategy='巩固' if gaps else '迁移' if solid>=2 else '探索'
        result[topic]=dict(strategy=strategy,distinct=len(recent),independent=solid,gaps=gaps,recent=recent)
    return result


def schedule(bank,history):
    """Replay chronological attempts. Early successes never postpone a review."""
    plan={}
    for row in history:
        key=row['question'];p=effective_payload(row)
        if key not in bank or 'parent' in p or p['result']=='review' or 'created' not in row:continue
        day=date.fromtimestamp(row['created'])
        if outcome(p)!='独立答对':
            plan.pop(key,None)
            continue
        stage=-1
        if key in plan:
            due,stage=plan[key]
            if day<due:continue
        stage=min(stage+1,len(INTERVALS)-1)
        plan[key]=(day+timedelta(days=INTERVALS[stage]),stage)
    return plan


def recommend(bank,history,order,current=None,*,today=None,plan=None,include_pending=False,focus=None):
    today=today or date.today()
    if plan is None:plan=schedule(bank,history)
    states=profiles(bank,history)
    attempts=[r for r in history if r['question'] in bank and 'parent' not in r['payload']]
    seen={r['question']:(i,outcome(effective_payload(r))) for i,r in enumerate(attempts)}
    def eligible(k):
        if k==current:return False
        if k not in seen:return True
        last=seen[k][1]
        if last=='待复核':return include_pending
        if last=='独立答对':return k in plan and plan[k][0]<=today
        return True
    def rank(k):
        topic,q=bank[k];mode=states.get(topic['id'],{}).get('strategy')
        if k in seen:
            i,last=seen[k]
            if last=='待复核':return (7,i)
            if last=='独立答对':return (1,plan[k][0].toordinal())
            return (0 if len(attempts)-i>2 else 6,i)
        if focus and topic['id'] in focus:
            signal=focus[topic['id']]
            return (1.5,0 if q.get('verification_event')==signal['event']+'@'+signal['revision'] else 1)
        if mode=='巩固':return (2 if not q.get('parent') else 3,0)
        if mode=='迁移':return (3 if q.get('parent') else 5,0)
        return (4,0)
    return sorted(filter(eligible,order),key=rank)
