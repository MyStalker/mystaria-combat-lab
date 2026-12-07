"""Objective predicates over actual native bodies, geometry and action/resource state."""
from copy import copy,deepcopy
from .engine import canonical
from .expressions import fail
from .spatial_schema import check
from .hp_geometry import voxels
from .hp_spatial import F
from .hp_defense import spatial
from .hp_environment import Session as EnvironmentSession,prepare as environment_prepare
from .encounters import encounter as native_encounter,team_outcome,capable
from .encounter_random import Rolls
from .powered_jobs import digest
from .research_jobs import patch
from .hp_scenario_schema import ENGINE,MILESTONE,LIMITS,SCENE,PLAN

UNSUPPORTED=[
    'Objectives, zones, simultaneous terminal precedence and round-boundary timing are explicit authored research policies, not approved universal victory/capture rules.',
    'Scripted orders and permitted native attacks only; no observation-limited tactical AI, adaptive path planning, new sensors or free actions/equipment.',
    'One active spatial encounter; no reinforcements/waves, objective-driven body removal, off-map extraction, carrying, forced motion, recovery or mission travel.',
    'Presets are conditional reusable correctness fixtures, not canon encounters or certified complete character/equipment construction.',
    'All inherited environmental/combined-defense qualification and unsupported-family restrictions remain. No new spell areas, structural support solver, machine impact routing or conventional shield ordering.',
    'No deployment, live queue, resource-limit, saved-record migration or canon change.'
]

def bounded(value,shape):
    if len(canonical(value).encode())>LIMITS['payload_bytes']:fail('$','bounded scenario request')
    check(value,shape,'$')

class Session(EnvironmentSession):
    def __init__(self,data,budget=None):
        bounded(data,SCENE);super().__init__(data['environment'],budget)
        self.scenario_scene={k:deepcopy(data[k]) for k in ('id','layout','zones','objectives','policy','provenance')}
        self.teams=list(spatial(data['environment']['defense'])['encounter']['teams'])
        self.zones={z['id']:{tuple(c) for c in z['cells']} for z in data['zones']}
        if len(self.zones)!=len(data['zones']):fail('$.zones','unique zone identities')
        for z in data['zones']:
            if len(self.zones[z['id']])!=len(z['cells']) or any(not self.board.inside(c) or self.board.solid(c) for c in self.zones[z['id']]):fail('$.zones','unique actual non-solid map voxels')
        goals=data['objectives']
        if len({g['id'] for g in goals})!=len(goals):fail('$.objectives','unique objective identities')
        for g in goals:
            if g['team'] not in self.teams:fail('$.objectives.team','actual team identity')
            if g['kind']!='protect' and g['zone'] not in self.zones:fail('$.objectives.zone','actual declared zone')
            for key in ('subjects','escorts'):
                ids=g.get(key,[])
                if len(set(ids))!=len(ids) or any(b not in self.entities or self.entities[b]['team']!=g['team'] for b in ids):fail('$.objectives','unique actual same-team subjects/escorts')
            if g['kind']=='escort' and set(g['subjects'])&set(g['escorts']):fail('$.objectives.escorts','distinct physical escorts; no self-escort alias')
            if g['kind']=='hold' and g['minimum']>len({self.control_actor(b) for b in g['subjects']}):fail('$.objectives.minimum','possible distinct actual controller count')
        self.reset_objectives()

    def reset_objectives(self):
        self.hold_progress={g['id']:0 for g in self.scenario_scene['objectives'] if g['kind']=='hold'}
        self.objective_round=0;self.objective_report=[];self.objective_roster=None

    def fresh(self):
        s=super().fresh();s.__class__=Session;s.reset_objectives();return s

    def ready(self,body):
        actor=self.control_actor(body)
        for b in {body,actor}:
            if not self.conscious(b) or self.temporary_disable(b) or self.effects(b)['incapacitated']:return False
        if body in self.machines:
            state=self.machine_states[body]
            if not state['active'] or state['paid_round']!=self.round:return False
        return True

    def inside_zone(self,body,zone):
        return voxels(self.profiles[body],self.positions[body])<=self.zones[zone]

    def zone_preview(self,zone):
        if zone not in self.zones:fail('$.zone','actual declared zone')
        cells=self.zones[zone]
        return dict(zone=zone,cells=[list(c) for c in sorted(cells)],
            contained=sorted(b for b in self.entities if self.inside_zone(b,zone)),
            intersecting=sorted(b for b in self.entities if voxels(self.profiles[b],self.positions[b])&cells),
            operable=sorted(b for b in self.entities if self.ready(b) and voxels(self.profiles[b],self.positions[b])&cells))

    def near(self,a,b,distance):
        av=voxels(self.profiles[a],self.positions[a]);bv=voxels(self.profiles[b],self.positions[b])
        return min(sum((x[i]-y[i])**2 for i in range(3)) for x in av for y in bv)*25<=F(distance)**2

    def evaluate_objectives(self,advance=False):
        if advance:
            if self.objective_roster is None or self.open or self.tick_owners or self.round!=self.objective_round+1 or any(self.alive(a) and (self.round,a) not in self.started for a in self.objective_roster):fail('$.objectives','one complete next round after all scheduled actors and owed body end phases')
        rows=[]
        for g in self.scenario_scene['objectives']:
            kind=g['kind'];subjects=g['subjects'];alive=all(self.alive(b) and self.alive(self.control_actor(b)) for b in subjects)
            row=dict(id=g['id'],team=g['team'],kind=kind,satisfied=False,failed=False)
            if kind=='protect':
                protected=all(self.alive(b) for b in subjects)
                row.update(satisfied=protected and self.round>=g['rounds'],failed=not protected)
            elif kind in ('reach','escort'):
                eligible=all(self.ready(b) and self.inside_zone(b,g['zone']) for b in subjects)
                if kind=='escort':eligible=eligible and all(any(self.ready(e) and self.near(b,e,g['proximity_feet']) for e in g['escorts']) for b in subjects)
                row.update(satisfied=eligible,failed=not alive)
            else:
                holders=sorted({self.control_actor(b) for b in subjects if self.ready(b) and self.inside_zone(b,g['zone'])})
                contested=any(self.entities[b]['team']!=g['team'] and self.ready(b) and voxels(self.profiles[b],self.positions[b])&self.zones[g['zone']] for b in self.entities)
                eligible=len(holders)>=g['minimum'] and not contested
                count=self.hold_progress[g['id']]
                if advance:count=count+1 if eligible else 0;self.hold_progress[g['id']]=count
                possible=len({self.control_actor(b) for b in subjects if self.alive(b) and self.alive(self.control_actor(b))})>=g['minimum']
                row.update(satisfied=eligible and count>=g['rounds'],failed=not possible,consecutive_rounds=count,holders=holders,contested=contested)
            rows.append(row)
        if advance:self.objective_round=self.round;self.objective_report=deepcopy(rows)
        return rows

    def objective_outcome(self,roster):
        rows=self.evaluate_objectives(True)
        failed=[not any(capable(self,b) for b in roster if self.entities[b]['team']==t) or any(r['failed'] for r in rows if r['team']==t) for t in self.teams]
        successful=[bool(own:=[r for r in rows if r['team']==t]) and all(r['satisfied'] for r in own) for t in self.teams]
        if all(failed):return None,'mutual_failure'
        if any(failed):return 1-failed.index(True),'objective_failure'
        if all(successful):return None,'simultaneous_objectives'
        if any(successful):return successful.index(True),'objective_complete'
        return None,None

    def snapshot(self):
        out=super().snapshot()
        if hasattr(self,'scenario_scene'):out['scenario']=dict(id=self.scenario_scene['id'],layout=self.scenario_scene['layout'],
            definition_sha256=digest(self.scenario_scene),hold_progress=dict(self.hold_progress),objective_round=self.objective_round,objectives=deepcopy(self.objective_report))
        return out

def trial(template,data,seed,index,max_rounds,trace,pulse):
    s=copy(template);scenario=spatial(data['environment']['defense'])['encounter'];s.rolls=Rolls(seed,index,scenario['teams'])
    if not data['objectives']:
        result=native_encounter(s,scenario,seed,index,max_rounds,trace,pulse)
        if result is not None:result['objectives']=[]
        return result
    return objective_encounter(s,scenario,seed,index,max_rounds,trace,pulse)

def prepare(plan):
    bounded(plan,PLAN);rows=[];work=0;size=len(canonical(plan).encode());budget=[LIMITS['construction_steps']]
    if plan['trials']%2:fail('$.trials','even paired scenario trials')
    for case in plan['cases']:
        data=patch(plan['base'],case['changes']);s=Session(data,budget)
        old,bw=environment_prepare(dict(plan,base=data['environment'],cases=[dict(label=case['label'],changes=[])]))
        work+=bw+plan['trials']*plan['max_rounds']*max(1,len(data['objectives']))*len(s.entities)*LIMITS['body_voxels']**2*32
        receipts=dict(old[0]['receipts'],scenario=deepcopy(s.scenario_scene),unsupported=list(UNSUPPORTED))
        size+=len(canonical(receipts).encode())+131072+plan['trials']*len(data['objectives'])*256+plan['trace_trials']*(LIMITS['trace_bytes']+len(canonical(s.snapshot()).encode())+plan['max_rounds']*len(data['objectives'])*1024)
        rows.append(dict(label=case['label'],data=data,template=s,receipts=receipts))
    if len({c['label'] for c in plan['cases']})!=len(rows) or plan['trials']*len(rows)>LIMITS['encounters'] or work>plan['max_work'] or size>LIMITS['result_bytes']:fail('$.plan','bounded unique scenario cases, work, trials and results')
    return rows,work


def objective_encounter(template,data,seed,trial,max_rounds,trace,pulse):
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
        s.objective_roster=set(actors)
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
            phase_winner,phase_reason=s.objective_outcome(roster)
            if phase_reason:break
        phase_record=dict(label=phase['label'],rounds=clock-start_round,winner=phase_winner,reason=phase_reason or 'round_limit')
        if trace:phase_record.update(start_state_sha256=start_state,end_state_sha256=digest(s.snapshot()))
        visited.append(phase_record)
        if phase_reason is not None or phase_winner!=0:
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
    return dict(winner=winner,reason=reason,rounds=clock,phases=visited,actual_encounters=len(visited),blocked_actions=blocked,objectives=deepcopy(s.objective_report),
        metrics=deepcopy(s.metrics),state=s.snapshot() if trace else None,trace=events,trace_truncated=truncated)
