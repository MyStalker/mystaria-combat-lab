"""Linked same-team target coordination over actual Cipherlight modules."""
from copy import deepcopy
from .engine import canonical
from .expressions import fail
from .spatial_schema import check
from .hp_links import Session as LinkSession,prepare as links_prepare,trial as links_trial
from .hp_team_policy import decide,target_position
from .hp_team_schema import ENGINE,MILESTONE,LIMITS,SCENE,PLAN
from .research_jobs import patch

UNSUPPORTED=[
    'A coordinator compares its frozen default geometric plan with one plan restricted to marked (focus) or unmarked (spread) visible hostiles and keeps the higher score after the authored focus/spread adjustment; the default wins ties. Weights are research preferences, not tactics canon.',
    'Marks are current target positions from an ally\'s recorded attack or planned attack, sent over actual Cipherlight modules within the approved sender Range and Line of Light, usable only in the same round and never stored or forwarded.',
    'Marks carry no identity, HP, defenses, damage, hit chance or future roll; attack permission still needs the coordinator\'s own current sight and delivery.',
    'Signalling costs zero actions and zero in-encounter MP; operating rates and any deliberate-communication action cost are open.',
    'No lookahead, enemy-response forecast, role assignment, formation, shared planner, voice or gesture channel. Previous link, sensor, planning and spatial limits remain. No installation, PC resource, saved-record or canon changes.'
]

def bounded(value,shape):
    if len(canonical(value).encode())>LIMITS['payload_bytes']:fail('$','bounded team coordination request')
    check(value,shape,'$')

class Session(LinkSession):
    def __init__(self,data,budget=None):
        bounded(data,SCENE);super().__init__(data['links'],budget)
        self.team_policy=deepcopy(data['policy']);self.coordinators={}
        sensing={d['actor'] for d in self.sensor_devices.values()};listening={r for rs in self.shares.values() for r in rs}
        for c in data['coordinators']:
            a=c['actor']
            if a in self.coordinators or a not in self.planners or a in sensing or a in listening:fail('$.coordinators','one entry per declared geometric planner without its own sensor or contact link')
            if 2*self.geometry_ceiling(a)>LIMITS['policy_geometry_steps']:fail('$.coordinators','default and restricted plans within the existing geometry ceiling')
            self.coordinators[a]=deepcopy(c)
        self.signals={}
        for s in data['signals']:
            sender=s['sender'];recipients=s['recipients']
            if sender in self.signals or sender not in self.send_range or sender not in self.reactive:fail('$.signals.sender','one signal per reactive sender carrying a sending module')
            if len(set(recipients))!=len(recipients) or sender in recipients or any(r not in self.receivers or r not in self.coordinators or self.entities[r]['team']!=self.entities[sender]['team'] for r in recipients):
                fail('$.signals.recipients','unique distinct same-team coordinators carrying receiving modules')
            self.signals[sender]=sorted(recipients)
        self.team_active=bool(self.coordinators)
        self.reset_team()
        if self.team_active:
            for m in self.metrics.values():m.update(team_signals=0,team_deliveries=0,team_marks_received=0,team_coordinated=0,team_marked_attacks=0)
        self.initial['metrics']=deepcopy(self.metrics)

    def reset_team(self):
        self.marks={};self.signal_log=[];self.signals_truncated=False

    def fresh(self):
        s=super().fresh();s.__class__=Session;s.reset_team();return s

    def signal(self,sender,result):
        a=result.get('planned_attack') if result['kind']!='attack' else dict(target=result['target'])
        if not a or a['target'] not in self.positions or not self.conscious(sender):return
        position=list(self.positions[a['target']]);delivered=[]
        profile=dict(range_feet=self.send_range[sender],smoke_sense=True,ignore_smoke=True)
        for r in self.signals[sender]:
            if r not in self.positions or not self.conscious(r):continue
            if not self.board.delivery(sender,r,profile,self.positions,self.group(sender)|self.group(r))['allowed']:continue
            self.marks.setdefault(r,{})[sender]=dict(position=position,observed_round=self.round)
            self.metrics[r]['team_marks_received']+=1;delivered.append(r)
        m=self.metrics[sender];m['team_signals']+=1;m['team_deliveries']+=len(delivered)
        if len(self.signal_log)<LIMITS['signal_records']:self.signal_log.append(dict(round=self.round,sender=sender,phase=result['phase'],delivered=delivered))
        else:self.signals_truncated=True

    def team_observe(self,actor):
        if actor not in self.coordinators:fail('$.actor','actual declared coordinator')
        intents=[dict(m) for _,m in sorted(self.marks.get(actor,{}).items()) if m['observed_round']==self.round]
        return dict(planning=self.planning_observe(actor),intents=intents[:LIMITS['intents_per_observation']])

    def decision(self,actor,phase,record=False):
        if not getattr(self,'team_active',False):return super().decision(actor,phase,record)
        if actor not in self.coordinators:
            result=super().decision(actor,phase,record)
        else:
            observation=self.team_observe(actor)
            if record and self.awareness_active:self.sample(actor,observation['planning']['awareness']['local'])
            result=decide(observation,self.reactive[actor],self.planners[actor],self.awareness_policy,phase,self.coordinators[actor])
            if record:
                m=self.metrics[actor];m['tactic_decisions']+=1;m['planning_decisions']+=1;m['planning_candidates']+=result['candidates']
                if result['kind']=='move':
                    m['tactic_moves_selected']+=1;m['planning_moves']+=1
                    if result.get('memory_target') is not None:m['awareness_memory_moves']+=1
                if result.get('planned_attack'):m['planning_attack_opportunities']+=1
                if result['kind']=='attack':
                    m['tactic_attacks_selected']+=1
                    if result['actions']==2:m['planning_full_attacks']+=1
                    if result['team']['bonus']!=0 or target_position(result,observation['planning']['awareness']['local']) in {tuple(i['position']) for i in observation['intents']}:m['team_marked_attacks']+=1
                if result['team']['chosen']=='coordinated':m['team_coordinated']+=1
                if len(self.decision_log)<LIMITS['decision_records']:self.decision_log.append(dict(round=self.round,**deepcopy(result)))
                else:self.decisions_truncated=True
        if record and actor in self.signals:self.signal(actor,result)
        return result

    def snapshot(self):
        out=super().snapshot()
        if getattr(self,'team_active',False):out['team']=dict(policy=deepcopy(self.team_policy),coordinators=[deepcopy(c) for _,c in sorted(self.coordinators.items())],
            signals=[dict(sender=s,recipients=list(r)) for s,r in sorted(self.signals.items())],signal_log=deepcopy(self.signal_log),signals_truncated=self.signals_truncated)
        return out

def trial(template,data,seed,index,max_rounds,trace,pulse):return links_trial(template,data['links'],seed,index,max_rounds,trace,pulse)

def prepare(plan):
    bounded(plan,PLAN);rows=[];work=0;size=len(canonical(plan).encode());budget=[LIMITS['construction_steps']]
    if plan['trials']%2:fail('$.trials','even paired team trials')
    for case in plan['cases']:
        data=patch(plan['base'],case['changes']);s=Session(data,budget)
        old,bw=links_prepare(dict(plan,base=data['links'],cases=[dict(label=case['label'],changes=[])]))
        world=s.spatial_scene['world'];volumes=[v['width']*v['depth']*v['height'] for v in s.profiles.values()]
        signal=max(volumes)**2*(8*(world['width']+world['height']+world['levels'])+1)+sum(volumes)
        work+=bw+plan['trials']*plan['max_rounds']*(sum(2*s.geometry_ceiling(a) for a in s.coordinators)+sum(2*len(r)*signal for r in s.signals.values()))
        receipts=dict(old[0]['receipts'],team=dict(policy=deepcopy(data['policy']),coordinators=deepcopy(data['coordinators']),signals=deepcopy(data['signals']),
            geometry_ceiling={a:2*s.geometry_ceiling(a) for a in sorted(s.coordinators)}),unsupported=list(UNSUPPORTED))
        size+=len(canonical(receipts).encode())+131072+plan['trials']*256+plan['trace_trials']*(LIMITS['trace_bytes']+len(canonical(s.snapshot()).encode())+LIMITS['signal_records']*1024+LIMITS['decision_records']*4096)
        rows.append(dict(label=case['label'],data=data,template=s,receipts=receipts))
    if len({c['label'] for c in plan['cases']})!=len(rows) or plan['trials']*len(rows)>LIMITS['encounters'] or work>plan['max_work'] or size>LIMITS['result_bytes']:fail('$.plan','bounded unique team cases, work, trials and results')
    return rows,work
