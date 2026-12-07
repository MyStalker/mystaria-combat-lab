"""Actual execution of observation-local movement/physical decisions on native combat."""
from copy import copy,deepcopy
from .engine import canonical
from .expressions import fail
from .spatial_schema import check
from .hp_defense import spatial
from .hp_scenario import Session as ScenarioSession,prepare as scenario_prepare,trial as scenario_trial
from .hp_tactics_policy import decide
from .hp_tactics_schema import ENGINE,MILESTONE,LIMITS,SCENE,PLAN
from .encounters import team_outcome,capable
from .encounter_random import Rolls
from .powered_jobs import digest
from .research_jobs import patch

UNSUPPORTED=[
    'Observer-local qualified biological normal vision and reactive ground movement/zero-MP physical attacks only; no machine sensors, remote sensor feeds, team communication, stealth, illusions, hearing or universal vision-range canon.',
    'The authored static map and visible faction/targetable state are known test inputs. Hidden body positions, sheets/resources, scripted intentions and future RNG are never selector inputs.',
    'Policies govern declared actors movement and physical offense. Other participants and existing native equipment/self-clearing preparation remain explicit scenario scripts.',
    'No reactive powered/Hardlight weapons, spell/status sources, aerial movement, speculative target outcomes, lookahead or racial/Prismind intelligence equivalence.',
    'Perceived movement may be stopped or altered by actual unseen obstacles; native legality rechecks occur after selection and grant no hidden-data retry or extra action.',
    'Earlier scenario/environment/defense and missing area/structural limitations remain. No live deployment, resource policy, saved-record migration or canon change.'
]

def bounded(value,shape):
    if len(canonical(value).encode())>LIMITS['payload_bytes']:fail('$','bounded reactive tactics request')
    check(value,shape,'$')

class Session(ScenarioSession):
    def __init__(self,data,budget=None):
        bounded(data,SCENE);super().__init__(data['scenario'],budget)
        self.tactics_scene=deepcopy({k:data[k] for k in ('actors','policy')});self.reactive={p['actor']:deepcopy(p) for p in data['actors']}
        if len(self.reactive)!=len(data['actors']):fail('$.actors','unique actual observers/controllers')
        native=spatial(data['scenario']['environment']['defense'])['encounter']
        for actor,p in self.reactive.items():
            if actor not in self.characters or self.group(actor)!={actor} or self.profiles[actor]['travel']!='ground' or not p['vision_qualified']:fail('$.actors','qualified independent biological ground observer')
            if p['movement']=='waypoints' and not p['waypoints'] or p['movement']!='waypoints' and p['waypoints']:fail('$.waypoints','actual waypoints only for waypoint policy')
            if any(not self.board.inside(tuple(c)) for c in p['waypoints']):fail('$.waypoints','authored destinations inside actual map')
            if any(u['actor']==actor for u in native['utilities']):fail('$.actors','targeted native utility knowledge is outside this reactive layer')
            if any(st['actor']==actor and st['body']!=actor and st['kind']!='hold' for st in native['strategies']):fail('$.actors','no concurrent scripted offense on another controlled body')
            if p['weapon'] is not None:
                w=self.weapons.get(p['weapon'])
                if w is None or w['owner']!=actor or w['mp'] or w['damage_type']!='physical' or self.components[w['component']]['classification']!='weapon_body' or actor in {r['body'] for r in self.rigs.values()}:fail('$.weapon','owned conventional zero-MP physical source; reactive Hardlight/powered weapons remain unsupported')
                if ('weapon',w['id']) not in self.requirements or next(pr for pr in self.characters[actor]['profiles'] if pr['id']==w['profile'])['kind']!='physical':fail('$.weapon','actual qualified native physical profile/capability')
                self.profile(actor,'physical',w['id'])
        self.reset_tactics()
        for m in self.metrics.values():m.update(tactic_decisions=0,tactic_moves_selected=0,tactic_attacks_selected=0,tactic_moves_blocked=0)
        self.initial['metrics']=deepcopy(self.metrics)

    def reset_tactics(self):
        self.waypoint_indices={a:0 for a in self.reactive};self.decision_log=[];self.decisions_truncated=False

    def fresh(self):
        s=super().fresh();s.__class__=Session;s.reset_tactics();return s

    def shape_view(self,body):
        p=self.profiles[body];return {k:p[k] for k in ('width','depth','height','travel')}

    def observe(self,actor):
        if actor not in self.reactive:fail('$.actor','actual declared observer')
        p=self.reactive[actor];weapon=p['weapon'];w=self.weapons.get(weapon);available=False;delivery=None
        if w is not None:
            attrs=self.characters[actor]['attributes']['qualification']
            available=attrs['str']>=w['required_str'] and attrs['dex']>=w['required_dex'] and self.requirement_block(('weapon',weapon),actor,actor) is None
            profile=self.profile(actor,'physical',weapon);delivery=dict(range_feet=profile['range_feet'],smoke_sense=profile['smoke_sense'])
        own=dict(team=self.entities[actor]['team'],position=list(self.positions[actor]),profile=self.shape_view(actor),can_act=self.ready(actor),
            speed_feet=self.profiles[actor]['character_speed_feet'],half_movement=self.effects(actor)['half_movement'],
            actions_remaining=self.budget(actor)['actions_remaining'],offensive_used=self.budget(actor)['offensive_used'],
            weapon_available=available,weapon_delivery=delivery)
        visible=[]
        if self.conscious(actor) and self.effects(actor)['binding_part']!='eyes':
            profile=dict(range_feet=p['vision_range_feet'],smoke_sense=False)
            for b in sorted(self.entities):
                if b==actor:continue
                if any(st['occupant']==b and self.machines[mid]['closed_cockpit'] and self.vitals[mid]['hp']>self.vitals[mid]['maximum']/2 for mid,st in self.machine_states.items()):continue
                geometry=self.board.delivery(actor,b,profile,self.positions,self.group(actor)|self.group(b),True)
                if geometry['allowed']:visible.append(dict(id=b,team=self.entities[b]['team'],position=list(self.positions[b]),profile=self.shape_view(b),targetable=self.alive(b)))
        return dict(actor=actor,round=self.round,own=own,visible=visible,world=deepcopy(self.spatial_scene['world']),waypoint_index=self.waypoint_indices[actor])

    def decision(self,actor,phase,record=False):
        observation=self.observe(actor);result=decide(observation,self.reactive[actor],phase)
        if record:
            m=self.metrics[actor];m['tactic_decisions']+=1
            if result['kind']=='move':m['tactic_moves_selected']+=1
            if result['kind']=='attack':m['tactic_attacks_selected']+=1
            if len(self.decision_log)<LIMITS['decision_records']:self.decision_log.append(dict(round=self.round,**deepcopy(result)))
            else:self.decisions_truncated=True
        return result

    def automatic_move(self,actor):
        if actor not in self.reactive:return super().automatic_move(actor)
        result=self.decision(actor,'movement',True)
        if result['kind']!='move':return dict(committed=False,reason=result['reason'],tactical_decision=result)
        old=self.orders.get((self.round,actor));self.orders[(self.round,actor)]=dict(body=actor,round=self.round,destination=result['destination'],mode=result['mode'])
        try:out=super().automatic_move(actor)
        finally:
            if old is None:self.orders.pop((self.round,actor),None)
            else:self.orders[(self.round,actor)]=old
        if out['committed'] and self.reactive[actor]['movement']=='waypoints':self.waypoint_indices[actor]=result['waypoint_index']+1
        if not out['committed']:self.metrics[actor]['tactic_moves_blocked']+=1
        return dict(out,tactical_decision=result)

    def reactive_strategy(self,actor):
        decision=self.decision(actor,'offense',True)
        if decision['kind']!='attack':return None
        return dict(kind='physical',actor=actor,body=actor,weapon=decision['weapon'],targets=[decision['target']],
            actions=decision['actions'],allow_friendly=False,target_state='living',access_confirmed=True)

    def snapshot(self):
        out=super().snapshot()
        if hasattr(self,'reactive'):out['tactics']=dict(policy=deepcopy(self.tactics_scene['policy']),waypoint_indices=dict(self.waypoint_indices),
            decisions=deepcopy(self.decision_log),decisions_truncated=self.decisions_truncated)
        return out

def trial(template,data,seed,index,max_rounds,trace,pulse):
    if not data['actors']:return scenario_trial(template,data['scenario'],seed,index,max_rounds,trace,pulse)
    s=copy(template);scenario=spatial(data['scenario']['environment']['defense'])['encounter'];s.rolls=Rolls(seed,index,scenario['teams'])
    return reactive_encounter(s,scenario,seed,index,max_rounds,trace,pulse)

def prepare(plan):
    bounded(plan,PLAN);rows=[];work=0;size=len(canonical(plan).encode());budget=[LIMITS['construction_steps']]
    if plan['trials']%2:fail('$.trials','even paired reactive trials')
    for case in plan['cases']:
        data=patch(plan['base'],case['changes']);s=Session(data,budget)
        old,bw=scenario_prepare(dict(plan,base=data['scenario'],cases=[dict(label=case['label'],changes=[])]))
        work+=bw+plan['trials']*plan['max_rounds']*len(data['actors'])*2*LIMITS['policy_geometry_steps']
        receipts=dict(old[0]['receipts'],tactics=deepcopy(s.tactics_scene),unsupported=list(UNSUPPORTED))
        size+=len(canonical(receipts).encode())+131072+plan['trials']*256+plan['trace_trials']*(LIMITS['trace_bytes']+len(canonical(s.snapshot()).encode())+LIMITS['decision_records']*1024)
        rows.append(dict(label=case['label'],data=data,template=s,receipts=receipts))
    if len({c['label'] for c in plan['cases']})!=len(rows) or plan['trials']*len(rows)>LIMITS['encounters'] or work>plan['max_work'] or size>LIMITS['result_bytes']:fail('$.plan','bounded unique reactive cases, work, trials and results')
    return rows,work


def reactive_encounter(template,data,seed,trial,max_rounds,trace,pulse):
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
            strategies=[s.reactive_strategy(actor)] if actor in s.reactive else data['strategies']
            for i,st in enumerate(strategies):
                if st is None:continue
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
            phase_winner,phase_reason=s.objective_outcome(roster) if s.scenario_scene['objectives'] else team_outcome(s,roster,teams)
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
