"""Rebuild topic evidence from versioned attempts, without storing a second profile."""
from datetime import date, timedelta
from records import effective_payload

INTERVALS=(1,3,7,14,30)

def outcome(p):
    if p['result']=='review':return '待讲评'
    if p['result']=='wrong':return '答错'
    if p['assisted']:return '提示后答对'
    if p['confidence']!='sure':return '答对但没把握'
    return '独立答对'


def review_groups(latest,history):
    # Callers supply effective verdicts for the current question versions.
    past_wrong={r['question']:r for r in history if r['payload']['result']=='wrong'}
    groups={name:[] for name in ('retry','wrong','pending','fixed','independent')}
    for key,row in latest.items():
        state=outcome(row['payload'])
        if state=='待讲评':
            groups['pending'].append(key)
        elif state=='独立答对':
            groups['independent'].append(key)
            if key in past_wrong:groups['fixed'].append(key)
        else:
            groups['retry'].append(key)
            if state=='答错':groups['wrong'].append(key)
    return groups,past_wrong


def profiles(bank,history,*,sources=None):
    """Latest attempt per question, graded only; pending work is a separate signal."""
    if sources is not None:sources.clear()
    groups={}
    pending={}
    wrong=set()
    independent_at={}
    for row in history:
        key=row['question']
        if key not in bank or 'parent' in row['payload']:continue
        p=effective_payload(row)
        topic=bank[key][0]['id']
        latest=groups.setdefault(topic,{})
        waiting=pending.setdefault(topic,set())
        if p['result']=='review':
            latest.pop(key,None)
            waiting.add(key)
            continue
        waiting.discard(key)
        state=outcome(p)
        if state=='答错':wrong.add(key)
        retest=False
        if state=='独立答对':
            stamp=row.get('created')
            if isinstance(stamp,(int,float)) and 0<=stamp<253402300800:
                first=independent_at.setdefault(key,stamp)
                # Calendar scheduling may suggest an earlier practice; evidence needs a full day.
                retest=stamp-first>=86400
        else:
            independent_at.pop(key,None)
        latest.pop(key,None)
        latest[key]=(state,p.get('confidence')=='sure' and not p.get('assisted'),
                     bool(p.get('assisted')),key in wrong,retest,row)
    result={}
    for topic,latest in groups.items():
        evaluated=list(latest.values())[-8:]
        if sources is not None:sources[topic]=[v[5] for v in evaluated]
        recent=[v[0] for v in evaluated]
        confident_errors=sum(state=='答错' and sure for state,sure,*_ in evaluated)
        recovered=sum(state=='独立答对' and was_wrong for state,_,_,was_wrong,_,_ in evaluated)
        solid=recent.count('独立答对')
        delayed=sum(v[4] for v in evaluated)
        evidence=dict(pending=len(pending[topic]),assisted=sum(v[2] for v in evaluated),
                      unsure_correct=recent.count('答对但没把握'),delayed_independent=delayed)
        gaps=len(recent)-solid
        strategy='未评估' if not recent else '巩固' if gaps else '迁移' if solid>=2 else '探索'
        if confident_errors:
            steps=['概念辨析','条件反例','情境迁移']
        elif '答错' in recent:
            steps=['定位错步','分步练习','独立变式']
        elif gaps:
            steps=['撤去提示独立作答','相近概念区分','变式验证']
        elif strategy=='迁移':
            steps=['延迟复测' if recovered else '条件变化','逆向推理','综合应用']
        else:
            steps=['基础诊断','条件辨析','简单应用']
        # A recommendation to try transfer is not proof of successful transfer.
        if not recent:level='待评估'
        elif not gaps and solid>=2 and delayed and not pending[topic]:level='独立掌握'
        elif gaps or solid>=2:level='正在巩固'
        else:level='初步理解'
        result[topic]=dict(level=level,evidence=evidence,confident_errors=confident_errors,recovered=recovered,next_steps=steps,strategy=strategy,distinct=len(recent),independent=solid,gaps=gaps,recent=recent)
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
    if plan is None:plan={}  # Only an explicitly supplied plan enables due reviews.
    states=profiles(bank,history)
    attempts=[r for r in history if r['question'] in bank and 'parent' not in r['payload']]
    seen={r['question']:(i,outcome(effective_payload(r))) for i,r in enumerate(attempts)}
    def eligible(k):
        if k==current:return False
        if k not in seen:return True
        last=seen[k][1]
        if last=='待讲评':return include_pending
        if last=='独立答对':return k in plan and plan[k][0]<=today
        return True
    def rank(k):
        topic,q=bank[k];mode=states.get(topic['id'],{}).get('strategy')
        if k in seen:
            i,last=seen[k]
            if last=='待讲评':return (7,i)
            if last=='独立答对':return (1,plan[k][0].toordinal())
            return (0 if len(attempts)-i>2 else 6,i)
        if focus and topic['id'] in focus:
            signal=focus[topic['id']]
            return (1.5,0 if q.get('verification_event')==signal['event']+'@'+signal['revision'] else 1)
        if mode=='巩固':return (2 if not q.get('parent') else 3,0)
        if mode=='迁移':return (3 if q.get('parent') else 5,0)
        return (4,0)
    return sorted(filter(eligible,order),key=rank)
