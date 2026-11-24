"""Deterministic stationary research combat with bounded declarative event hooks."""
from copy import deepcopy
from math import floor,ceil
from .duel_random import EventRolls
from .expressions import Evaluator,finite,fail
from .research_rules import STATS,STATE,apply_mode


def initial(f):
    return dict(f['stats'],hp=f['stats']['max_hp'],reserve=f['stats']['max_reserve'],medium=f['resources']['medium_units'],guard_broken=False,
        defeated=False,status={},uses={},temporary=[],guard='dormant' if f['hero'] else 'absent')


def encounter(fighters,r,seed,trial,max_rounds=100,trace=False,pulse=lambda:True):
    states=[initial(f) for f in fighters];events=[];metrics=[dict(damage=0,attempts=0,hits=0,breaks=0,mp_spent=0) for _ in fighters]
    seats=[0,1] if trial%2==0 else [1,0]
    rolls=EventRolls(seed,trial//2)
    # Both trial seats use the same event-addressed rolls. Clusters are pairs.
    scores=[rolls.d20(0,i,5)+states[actor]['reflex'] for i,actor in enumerate(seats)]
    order=seats if scores[0]>=scores[1] else seats[::-1]
    hook_count=0;round_number=0

    def normalize(i):
        s=states[i]
        for k,v in s.items():
            if type(v) in (int,float):finite(v,'$.combat.state.'+k)
        if not 0<=s['resistance']<=1 or s['max_hp']<1 or s['max_reserve']<0:fail('$.triggers','valid HP/resistance domains')
        s['actions']=min(8,s['actions'])
        for k in ('hp','mp','reserve','movement','actions'):s[k]=max(0,s[k])
        s['hp']=min(s['hp'],s['max_hp']);s['reserve']=min(s['reserve'],s['max_reserve'])
        if s['guard_broken']:s['guard']='broken';s['reserve']=0
        s['defeated']=bool(s['defeated'] or s['hp']<=0 and (s['guard']!='active' or s['reserve']<=0))

    def hooks(event,actor,data):
        nonlocal hook_count
        target=1-actor;s,t=states[actor],states[target]
        for index,trigger in enumerate(r['triggers']):
            if trigger['event']!=event or s['uses'].get(index,0)>=trigger['max_per_combat']:continue
            c=dict(fighters[actor]['context']);c.update({'rank.'+k:v for k,v in fighters[actor]['receipt']['purchased_ranks'].items()})
            c.update({'self.'+k:s.get(k,0) for k in STATE});c.update({'target.'+k:t.get(k,0) for k in STATE})
            for side,state in (('self',s),('target',t)):
                c.update({side+'.status.'+n:state['status'].get(n,0) for n in r['status_names']})
            c.update({'event.'+k:data.get(k,0) for k in ('roll','confirmation','hit','critical','damage','attack','defense','mp_cost','medium_cost')});c['event.round']=round_number
            ev=Evaluator(c,seed=[seed,trial//2,round_number,seats.index(actor),event,index,s['uses'].get(index,0)])
            if not ev.evaluate(trigger['when']):continue
            s['uses'][index]=s['uses'].get(index,0)+1;hook_count+=1
            if hook_count>32768:fail('$.triggers','<=32768 firings per encounter')
            for effect in trigger['effects']:
                value=ev.evaluate(effect['value']);dest=states[actor if effect['target']=='self' else target];field=effect['field']
                if field.startswith('event.'):
                    k=field[6:];data[k]=finite(apply_mode(data.get(k,0),value,effect['mode']));continue
                obj=dest['status'] if field.startswith('status.') else dest
                k=field[7:] if field.startswith('status.') else field
                before=obj.get(k,0);obj[k]=finite(apply_mode(before,value,effect['mode']))
                if effect['duration']:
                    # Temporary stat effects are additive deltas at application; expiry subtracts
                    # that delta so unrelated later changes survive. Never run recursive hooks.
                    dest['temporary'].append(dict(field=k,delta=obj[k]-before,expires=round_number+effect['duration']))
            normalize(actor);normalize(target)
            if trace and len(events)<128:events.append(dict(round=round_number,event=event,actor=actor,trigger=trigger['name'],data=dict(data)))

    for actor in (0,1):hooks('combat_init',actor,{})
    c=r['combat']
    for round_number in range(1,max_rounds+1):
        if not pulse():return None
        for actor in order:
            target=1-actor;s,t=states[actor],states[target]
            for temp in list(s['temporary']):
                if temp['expires']<=round_number:s[temp['field']]-=temp['delta'];s['temporary'].remove(temp)
            s['actions']=fighters[actor]['stats']['actions'];s['movement']=fighters[actor]['stats']['movement']
            hooks('turn_start',actor,{})
            if s['defeated'] or t['defeated']:break
            # Snapshot an action ceiling, never allow event effects to create an unbounded loop.
            for strike in range(min(8,int(s['actions']))):
                if s['actions']<1 or s['defeated'] or t['defeated']:break
                attack=fighters[actor]['attack'];spell=attack['kind']!='physical';mp_cost=attack.get('mp_cost',0) if spell else 0
                medium_cost=attack.get('medium_cost',0) if spell and fighters[actor]['resources']['medium_required'] else 0
                if s['mp']<mp_cost or s['medium']<medium_cost or s['actions']<attack['actions']:break
                s['mp']-=mp_cost;s['medium']-=medium_cost;s['actions']-=attack['actions'];metrics[actor]['mp_spent']+=mp_cost
                data=dict(mp_cost=mp_cost,medium_cost=medium_cost,damage=0,hit=False,critical=False,roll=0,confirmation=0,
                    attack=s['magical_accuracy' if spell else 'physical_accuracy'],defense=c['defense_base']+t['evasion'])
                before_attack=data['attack'];before_evasion=t['evasion']
                hooks('resource_spent',actor,data);hooks('attack_declared',actor,data)
                data['attack']+=s['magical_accuracy' if spell else 'physical_accuracy']-before_attack
                data['defense']+=t['evasion']-before_evasion
                roll=rolls.d20(round_number,seats.index(actor),1,strike);confirmation=rolls.d20(round_number,seats.index(actor),2,strike)
                hit=roll==c['natural_hit'] and c['natural_hit']!=0 or roll!=c['natural_miss'] and roll+data['attack']>=data['defense']
                threat=hit and roll>=c['critical_threat'] if c['critical_threat'] else False
                confirm=confirmation==c['natural_hit'] and c['natural_hit']!=0 or confirmation!=c['natural_miss'] and confirmation+data['attack']>=data['defense']
                crit=threat and (not c['confirm'] or confirm)
                data.update(roll=roll,confirmation=confirmation,hit=bool(hit),critical=bool(crit))
                metrics[actor]['attempts']+=1
                hooks('hit' if hit else 'miss',actor,data)
                if crit:hooks('critical',actor,data)
                if hit:
                    metrics[actor]['hits']+=1
                    raw=s['magical_raw' if spell else 'physical_raw'];armor=t['magic_resistance' if spell else 'armor'];ap=0 if spell else s['fixed_ap']
                    data['damage']=max(c['damage_floor'],min(c['damage_ceiling'],floor(max(0,raw-max(0,armor-ap))*(1-t['resistance']))*(c['critical_multiplier'] if crit else 1)))
                    hooks('damage_calculation',actor,data)
                    amount=max(0,min(c['damage_ceiling'],data['damage']));oldhp=t['hp'];oldreserve=t['reserve']
                    if t['guard']=='dormant' and amount>=ceil(c['break_ratio']*t['max_hp']):
                        t.update(guard='broken',guard_broken=True,reserve=0);metrics[target]['breaks']+=1;hooks('shimmer_break',target,data)
                    else:
                        used=min(t['hp'],amount);t['hp']-=used;amount-=used
                        if t['hp']==0 and t['guard']=='dormant':t['guard']='active'
                        if t['guard']=='active':t['reserve']=max(0,t['reserve']-amount)
                    metrics[actor]['damage']+=max(0,oldhp-t['hp'])+max(0,oldreserve-t['reserve']) if not t['guard_broken'] else max(0,oldhp-t['hp'])
                    # Receiver sees self as receiver, target as attacker.
                    hooks('damage_received',target,data);hooks('hp_threshold',target,data)
                    normalize(actor);normalize(target)
                if trace and len(events)<128:events.append(dict(round=round_number,actor=actor,event='attack',**data,target_hp=t['hp'],target_reserve=t['reserve']))
                if s['defeated'] or t['defeated']:break
            hooks('turn_end',actor,{})
            normalize(actor);normalize(target)
            if s['defeated'] or t['defeated']:break
        if any(s['defeated'] for s in states):
            for i,s in enumerate(states):
                if s['defeated']:hooks('defeat',i,{})
            if not any(s['defeated'] for s in states):continue
            winner=None if all(s['defeated'] for s in states) else 1-next(i for i,s in enumerate(states) if s['defeated'])
            return dict(winner=winner,rounds=round_number,reason='draw' if winner is None else 'defeat',metrics=metrics,trace=events)
    return dict(winner=None,rounds=max_rounds,reason='timeout',metrics=metrics,trace=events)
