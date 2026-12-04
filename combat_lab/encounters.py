"""Stationary team scheduling and carryover using the unchanged body resolver."""
from copy import deepcopy
from .engine import canonical
from .expressions import fail
from .engineering import named
from .shared_burning import Session as BodySession,bounded,UNSUPPORTED as BODY_GAPS
from .encounter_schema import ENGINE,MILESTONE,LIMITS,SCENARIO,PLAN
from .encounter_random import Rolls,SAMPLER
from .research_jobs import patch
from .powered_jobs import digest,node_count

UNSUPPORTED=[x.replace('sources, groups and tactical','sources and tactical').replace('; full groups, medical','; medical') for x in BODY_GAPS]+[
    'Stationary scripted two-team rosters and waves only; no range/visibility, area delivery, collision, observer-limited AI or tactical search.',
    'One controller turn and shared offensive/action/channel budgets; controller initiative, ordered legal targets and round-end roster defeat are explicit tests.',
    'Persistent waves retain the same actual Session; no automatic HP/MP refill, repair, rest, resurrection, resupply or price conversion.',
    'Party rosters stay active throughout; later enemy rosters are disjoint and all real operators/helpers are declared physical participants.',
    'Existing one linked body per Hero remains; unsupported multiple Hero-linked machines reject before queueing.',
    'Autonomous activation is paid by its real operator and becomes schedulable next round; utility-only intermissions advance real conditions and can cause defeat.',
    'Candidate cases are explicit qualified inputs, not a complete component optimizer or a new Craft/medical/recipe certificate.'
]


class Session(BodySession):
    def resolve(self,e):
        r=super().resolve(e);r.update(body_resolver_engine=r['engine'],engine=ENGINE);return r

    def fresh(self):
        s=super().fresh();s.__class__=Session;return s

    def _resolve(self,e):
        result=super()._resolve(e)
        if result['committed'] and e['kind']=='turn_start' and e['actor'] in self.characters:
            for mid,m in self.machines.items():
                state=self.machine_states[mid]
                if m['operator']==e['actor'] and state['mode']=='autonomous' and not state['activated'] and state['turn_round']!=self.round:
                    # Physical time still passes before a computer starts. This
                    # grants no autonomous action/activation or operating mana.
                    self.turns[mid]+=1;state['turn_round']=self.round;self.conditions[mid].start(self.round)
                    if mid in self.tick_owners:fail('$.turn','finish the previous inactive body clock')
                    self.tick_owners[mid]=(self.round,e['actor'])
        return result


def capable(s,body):
    return s.alive(body) and s.alive(s.control_actor(body)) and not s.persistent_incapacitation(body)


def team_outcome(s,roster,teams):
    alive=[any(capable(s,b) for b in roster if s.entities[b]['team']==team) for team in teams]
    if all(alive):return None,None
    return (alive.index(True) if any(alive) else None),('roster_defeat' if any(alive) else 'mutual_disable')


def validate_scenario(data,budget=None):
    bounded(data,SCENARIO);s=Session(data['scene'],budget);teams=data['teams']
    if len(set(teams))!=2 or set(e['team'] for e in s.entities.values())!=set(teams):fail('$.teams','two distinct actual teams covering every real entity')
    if len({p['label'] for p in data['phases']})!=len(data['phases']):fail('$.phases','unique phase labels')
    all_bodies=set();seen_enemies=set();party=None
    for phase in data['phases']:
        roster=phase['combatants'];ids=set(roster)
        if len(ids)!=len(roster) or ids-set(s.entities):fail('$.phases','unique actual physical roster members')
        if {s.entities[e]['team'] for e in roster}!=set(teams):fail('$.phases','both real teams in every phase')
        friends={e for e in ids if s.entities[e]['team']==teams[0]};enemies=ids-friends
        if party is None:party=friends
        if friends!=party or enemies&seen_enemies:fail('$.phases','constant party; disjoint enemy waves; no parked party or reset opponent identity')
        seen_enemies|=enemies;all_bodies|=ids
        for body in roster:
            required={s.control_actor(body)}|({s.machines[body]['operator']} if body in s.machines else set())
            if required-ids:fail('$.phases','actual operators/controllers belong in the physical roster')
        for u in data['utilities']:
            if u.get('target',u.get('machine')) in ids and u['actor'] not in ids:fail('$.utilities','real helper belongs in every applicable physical roster')
    if all_bodies!=set(s.entities):fail('$.phases','every actual body appears; no hidden actors or reservoirs')
    strategies=named([dict(st,id=st['body']) for st in data['strategies']],'$.strategies')
    if set(strategies)!=all_bodies:fail('$.strategies','one actual strategy per physical body, including explicit holds')
    for st in data['strategies']:
        body=st['body'];actor=st['actor']
        if actor!=s.control_actor(body):fail('$.strategies','actual allocated controller, never a second actor alias')
        if st['kind']=='hold':continue
        if len(set(st['targets']))!=len(st['targets']) or set(st['targets'])-all_bodies or body in st['targets']:fail('$.targets','unique distinct real targets')
        if not st['allow_friendly'] and any(s.entities[t]['team']==s.entities[body]['team'] for t in st['targets']):fail('$.targets','same-team offensive targets require explicit friendly effects')
        if st['kind']=='physical':
            if st['weapon'] not in s.weapons or s.weapons[st['weapon']]['owner']!=body:fail('$.strategy.weapon','actual owned weapon')
        else:
            src=s.condition_sources.get(st['source'],s.spells.get(st['source']))
            if src is None or (src['body'] if src.get('kind')=='mounted' else src['actor'])!=body:fail('$.strategy.source','actual owned condition source')
            if (src['status']=='binding')!=(st['binding_part'] is not None):fail('$.binding_part','one actual Binding part only for Binding')
            for target in st['targets']:
                members=s.paired_bodies(target) if target in s.machines else [target]
                if src['status'] in ('sleep','sonic') and target in s.machines and s.machine_states[target]['occupant'] is None:fail('$.targets','unoccupied mechanical Sleep/Sonic susceptibility remains unresolved')
                if src['status']=='sonic' and set(members)-set(s.shared_scene['sonic_qualified']):fail('$.targets','actual qualified Sonic receivers')
                if src['status']=='burning' and set(members)-set(s.burning_scene['burning_qualified']):fail('$.targets','actual qualified Burning receivers')
    for u in data['utilities']:
        actor=u['actor'];target=u.get('target',u.get('machine'))
        if actor not in all_bodies or target not in all_bodies:fail('$.utilities','actual roster actor and target')
        if u['kind']=='condition_counter':
            c=s.counters.get(u['counter'])
            if c is None or c['actor']!=actor:fail('$.utilities','actual owned counter')
            if c['effect']=='reduce' and (actor==target or s.entities[actor]['team']!=s.entities[target]['team']):fail('$.utilities','ordinary reduction is an actual allied intervention')
        elif u['kind']=='wake':
            if actor not in s.characters or target not in s.characters or actor==target or s.entities[actor]['team']!=s.entities[target]['team']:fail('$.utilities','actual allied wake action')
        else:
            h=s.machines.get(target,{}).get('hardening')
            if h is None or h['supporter']!=actor:fail('$.utilities','actual bound Hardening supporter')
    for owner in s.guards:
        if sum(m['operator']==owner and s.machine_states[mid]['mode']!='autonomous' for mid,m in s.machines.items())>1:fail('$.machines','one potentially linked machine per Hero in the existing body kernel')
    return s


def prepare(plan):
    bounded(plan,PLAN)
    if plan['trials']%2 or len({c['label'] for c in plan['cases']})!=len(plan['cases']):fail('$.plan','even paired sequence trials and unique cases')
    rows=[];work=0;size=len(canonical(plan).encode());encounters=0;budget=[LIMITS['construction_steps']]
    for case in plan['cases']:
        data=patch(plan['base'],case['changes']);s=validate_scenario(data,budget);phases=len(data['phases']);encounters+=plan['trials']*phases
        work+=plan['trials']*plan['max_rounds']*(2+len(s.entities)+len(data['utilities'])+2*len(s.machines))*(512+8*node_count(data['scene']))
        receipts=s.receipts_report();receipts.update(encounter_policy=deepcopy(data['policy']),physical_rosters=deepcopy(data['phases']),actual_controllers={e:s.control_actor(e) for e in s.entities},unsupported=list(UNSUPPORTED))
        state_bound=len(canonical(s.snapshot()).encode())+plan['max_rounds']*len(s.entities)*256+32768
        size+=len(canonical(receipts).encode())+plan['trace_trials']*(LIMITS['trace_bytes']+state_bound)+plan['trials']*128+65536
        rows.append(dict(label=case['label'],data=data,template=s,receipts=receipts))
    if encounters>LIMITS['encounters']:fail('$.plan','<=4000 worst-case actual encounters across waves/cases')
    if work>plan['max_work'] or work>LIMITS['work']:fail('$.plan.max_work',f'worst-case work {work} within declared/global bounds')
    if size>LIMITS['result_bytes']:fail('$.plan','bounded stored result, traces and final state')
    return rows,work,encounters


def encounter(template,data,seed,trial,max_rounds,trace,pulse):
    s=template.fresh();teams=data['teams'];rolls=Rolls(seed,trial,teams);events=[];trace_bytes=2;truncated=False;clock=0;visited=[];blocked=0
    def record(event,result):
        nonlocal trace_bytes,truncated,blocked
        if not result['committed']:blocked+=1
        if not trace:return
        item=dict(event=deepcopy(event),result=result);n=len(canonical(item).encode())+1
        if len(events)<LIMITS['trace_events'] and trace_bytes+n<=LIMITS['trace_bytes']:events.append(item);trace_bytes+=n
        else:truncated=True
    def resolve(e):
        r=s.resolve(e);record(e,r);return r
    def roll(actor,kind,detail=''):return rolls.d20(clock,actor,s.entities[actor]['team'],kind,detail)
    def eid(kind,*values):return 'e_'+digest([kind,clock,*values])
    def end(actor):
        rows=[dict(body=b,rolls=[roll(b,'tick_stability','0'),roll(b,'tick_stability','1')]) for b in s.tick_roll_bodies(actor)]
        resolve(dict(kind='turn_end',id=eid('end',actor),actor=actor,round=clock,tick_stability=rows))
    def run_round(roster,intermission=False):
        nonlocal clock
        if clock>=max_rounds:return False
        clock+=1
        if not pulse():return None
        active=set(roster)
        actors=[e for e in roster if s.alive(e) and (e in s.characters or s.control_actor(e)==e and s.machine_states[e]['activated'])]
        order=sorted(actors,key=lambda e:(-(roll(e,'initiative')+s.interface(e)['stats']['initiative']),teams.index(s.entities[e]['team'])^(trial%2),e))
        for actor in order:
            if not pulse():return None
            if not s.alive(actor):continue
            r=resolve(dict(kind='turn_start',id=eid('start',actor),actor=actor,round=clock))
            if not r['committed']:continue
            operated=set()
            if not intermission:
                for mid,m in sorted(s.machines.items()):
                    state=s.machine_states[mid]
                    if mid in active and m['operator']==actor and state['mode']=='autonomous' and not state['activated'] and s.alive(mid):
                        resolve(dict(kind='activate',id=eid('activate',mid),actor=actor,machine=mid,round=clock,burst=False,override=False,sustained_roll=roll(mid,'sustained'),burst_roll=roll(mid,'burst'),stability_rolls=[roll(mid,'operation_stability','0'),roll(mid,'operation_stability','1')]))
            for i,u in enumerate(data['utilities']):
                if u['actor']==actor and u.get('target',u.get('machine')) in active:resolve(dict(u,id=eid('utility',actor,i),round=clock))
            for i,st in enumerate(data['strategies']):
                body=st['body']
                if st['actor']!=actor or body not in active or not s.alive(body):continue
                autonomous=body in s.machines and s.machine_states[body]['mode']=='autonomous'
                if body in s.machines and body not in operated and (autonomous or not intermission and st['kind']!='hold' and not s.budget(actor)['offensive_used']):
                    resolve(dict(kind='operate',id=eid('operate',body),actor=actor,machine=body,round=clock,burst=False,override=False,sustained_roll=roll(body,'sustained'),burst_roll=roll(body,'burst'),stability_rolls=[roll(body,'operation_stability','0'),roll(body,'operation_stability','1')]))
                    operated.add(body)
                if intermission or st['kind']=='hold' or s.budget(actor)['offensive_used']:continue
                for j,target in enumerate(st['targets']):
                    if target not in active or not s.alive(target) or st['target_state']=='capable' and not capable(s,target):continue
                    e=dict(id=eid('offense',actor,i,j),round=clock,actor=actor,target=target,actions=st['actions'],access_confirmed=st['access_confirmed'],roll=roll(actor,'offense'),confirmation=roll(actor,'confirmation'),stability_rolls=[roll(target,'impact_stability','0'),roll(target,'impact_stability','1')])
                    if st['kind']=='physical':e.update(kind='attack',body=body,weapon=st['weapon'],anchor=None)
                    elif st['source'] in s.spells:e.update(kind='status_cast',source=st['source'])
                    else:e.update(kind='condition_attack',source=st['source'],binding_part=st['binding_part'])
                    if resolve(e)['committed']:break
            end(actor)
        if s.open:fail('$.round','all actual controller/body turns close before outcome')
        return True
    winner=None;reason='round_limit';complete=True
    for index,phase in enumerate(data['phases']):
        roster=phase['combatants'];start_round=clock;phase_winner=None;phase_reason=None
        start_state=digest(s.snapshot()) if trace else None
        while clock<max_rounds:
            ok=run_round(roster)
            if ok is None:return None
            phase_winner,phase_reason=team_outcome(s,roster,teams)
            if phase_reason:break
        phase_record=dict(label=phase['label'],rounds=clock-start_round,winner=phase_winner,reason=phase_reason or 'round_limit')
        if trace:phase_record.update(start_state_sha256=start_state,end_state_sha256=digest(s.snapshot()))
        visited.append(phase_record)
        if phase_winner!=0:
            winner=phase_winner;reason=phase_reason or 'round_limit';complete=False;break
        if index+1<len(data['phases']):
            party=[e for e in roster if s.entities[e]['team']==teams[0]]
            for _ in range(data['intermission_rounds']):
                ok=run_round(party,True)
                if ok is None:return None
                if not ok:winner=None;reason='round_limit';complete=False;break
                if not any(capable(s,e) for e in party):winner=1;reason='intermission_defeat';complete=False;break
            if not complete:break
            if clock>=max_rounds:winner=None;reason='round_limit';complete=False;break
    if complete:winner=0;reason='all_waves_cleared'
    return dict(winner=winner,reason=reason,rounds=clock,phases=visited,actual_encounters=len(visited),blocked_actions=blocked,
        metrics=deepcopy(s.metrics),state=s.snapshot() if trace else None,trace=events,trace_truncated=truncated)
