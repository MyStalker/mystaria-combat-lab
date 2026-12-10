"""Native execution of bounded observation-only geometric action plans."""
from copy import deepcopy
from .engine import canonical
from .expressions import fail
from .spatial_schema import check
from .hp_geometry import voxels
from .hp_awareness import Session as AwarenessSession,prepare as awareness_prepare,trial as awareness_trial
from .hp_planning_policy import decide
from .hp_planning_schema import ENGINE,MILESTONE,LIMITS,SCENE,PLAN
from .research_jobs import patch

UNSUPPORTED=[
    'Utility weights, candidate offsets, public-zone distance, stable tie breaks and static observed-body horizon are explicit research preferences, not canonical intelligence or damage values.',
    'Only own movement and one conventional zero-MP physical opportunity are compared; no enemy HP/armor/resources, projected damage, future RNG or opponent replies enter scoring.',
    'Movement is chosen before native equipment preparation; offense re-observes after actual movement/report/control costs. Planned attacks are opportunities, not promised actions or free retries.',
    'No new scheduler, machine sensors, powered/Hardlight/spell/area policies, tactical cover/field forecasting, enemy-response simulation, adversarial/team search or racial/Prismind INT equivalence.',
    'Previous memory/report and spatial/defense limits remain. No installation, PC resource, saved-record or canon changes.'
]

def bounded(value,shape):
    if len(canonical(value).encode())>LIMITS['payload_bytes']:fail('$','bounded geometric planning request')
    check(value,shape,'$')

class Session(AwarenessSession):
    def __init__(self,data,budget=None):
        bounded(data,SCENE);super().__init__(data['awareness'],budget)
        self.planning_policy=deepcopy(data['policy']);self.planners={p['actor']:deepcopy(p) for p in data['planners']};self.goal_anchors={}
        if len(self.planners)!=len(data['planners']):fail('$.planners','one explicit planner per declared actor')
        zones={z['id']:z for z in data['awareness']['tactics']['scenario']['zones']}
        for actor,p in self.planners.items():
            offsets=[tuple(o) for o in p['offsets']]
            if actor not in self.reactive or self.reactive[actor]['movement']!='approach_visible' or len(set(offsets))!=len(offsets) or (0,0) in offsets or len(set(p['modes']))!=len(p['modes']):fail('$.planners','declared approach actor and unique nonzero offsets/modes')
            zone=p['goal_zone'];anchors=[]
            if zone is not None:
                if zone not in zones:fail('$.goal_zone','actual authored public zone')
                cells={tuple(c) for c in zones[zone]['cells']};anchors=[list(c) for c in sorted(cells) if voxels(self.profiles[actor],c)<=cells]
                if not anchors or len(anchors)>LIMITS['goal_anchors']:fail('$.goal_zone','bounded public anchors containing the whole actual footprint')
            self.goal_anchors[actor]=anchors
            if self.geometry_ceiling(actor)>LIMITS['policy_geometry_steps']:fail('$.planners','worst-case candidate/path/ray work within existing geometry ceiling; reduce offsets, modes, map or footprints')
        if self.planners:
            for m in self.metrics.values():m.update(planning_decisions=0,planning_candidates=0,planning_moves=0,planning_attack_opportunities=0,planning_full_attacks=0)
        self.initial['metrics']=deepcopy(self.metrics)

    def geometry_ceiling(self,actor):
        world=self.spatial_scene['world'];p=self.planners[actor];volumes=[v['width']*v['depth']*v['height'] for v in self.profiles.values()]
        own=self.profiles[actor];volume=own['width']*own['depth']*own['height']
        candidates=1+len(p['offsets'])*len(p['modes'])
        path=world['width']*world['height']*world['levels']*8*volume+sum(volumes)+volume
        ray=volume*max(volumes)*(8*(world['width']+world['height']+world['levels'])+1)+sum(volumes)
        return candidates*(path+2*(len(self.entities)-1)*ray)

    def fresh(self):
        s=super().fresh();s.__class__=Session;return s

    def planning_observe(self,actor):
        if actor not in self.planners:fail('$.actor','actual declared geometric planner')
        return dict(awareness=super().awareness_observe(actor),goal_anchors=deepcopy(self.goal_anchors[actor]))

    def decision(self,actor,phase,record=False):
        if actor not in self.planners:return super().decision(actor,phase,record)
        observation=self.planning_observe(actor)
        if record and self.awareness_active:self.sample(actor,observation['awareness']['local'])
        result=decide(observation,self.reactive[actor],self.planners[actor],self.awareness_policy,phase)
        if record:
            m=self.metrics[actor];m['tactic_decisions']+=1;m['planning_decisions']+=1;m['planning_candidates']+=result['candidates']
            if result['kind']=='move':
                m['tactic_moves_selected']+=1;m['planning_moves']+=1
                if result.get('memory_target') is not None:m['awareness_memory_moves']+=1
            if result.get('planned_attack'):m['planning_attack_opportunities']+=1
            if result['kind']=='attack':
                m['tactic_attacks_selected']+=1
                if result['actions']==2:m['planning_full_attacks']+=1
            if len(self.decision_log)<LIMITS['decision_records']:self.decision_log.append(dict(round=self.round,**deepcopy(result)))
            else:self.decisions_truncated=True
        return result

    def snapshot(self):
        out=super().snapshot()
        if getattr(self,'planners',None):out['planning']=dict(policy=deepcopy(self.planning_policy),planners=[deepcopy(p) for _,p in sorted(self.planners.items())])
        return out

def trial(template,data,seed,index,max_rounds,trace,pulse):return awareness_trial(template,data['awareness'],seed,index,max_rounds,trace,pulse)

def prepare(plan):
    bounded(plan,PLAN);rows=[];work=0;size=len(canonical(plan).encode());budget=[LIMITS['construction_steps']]
    if plan['trials']%2:fail('$.trials','even paired planning trials')
    for case in plan['cases']:
        data=patch(plan['base'],case['changes']);s=Session(data,budget)
        old,bw=awareness_prepare(dict(plan,base=data['awareness'],cases=[dict(label=case['label'],changes=[])]))
        work+=bw+plan['trials']*plan['max_rounds']*len(s.planners)*2*LIMITS['policy_geometry_steps']
        receipts=dict(old[0]['receipts'],planning=dict(policy=deepcopy(data['policy']),planners=deepcopy(data['planners']),geometry_ceiling={a:s.geometry_ceiling(a) for a in s.planners}),unsupported=list(UNSUPPORTED))
        size+=len(canonical(receipts).encode())+131072+plan['trials']*256+plan['trace_trials']*(LIMITS['trace_bytes']+len(canonical(s.snapshot()).encode())+(LIMITS['decision_records']*4096 if s.planners else 0))
        rows.append(dict(label=case['label'],data=data,template=s,receipts=receipts))
    if len({c['label'] for c in plan['cases']})!=len(rows) or plan['trials']*len(rows)>LIMITS['encounters'] or work>plan['max_work'] or size>LIMITS['result_bytes']:fail('$.plan','bounded unique geometric cases, work, trials and results')
    return rows,work
