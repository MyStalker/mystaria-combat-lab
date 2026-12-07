"""Environmental incidents over the unchanged combined-defense resolver."""
from copy import copy,deepcopy
from math import ceil,floor
from .engine import canonical
from .expressions import fail
from .hp_geometry import voxels
from .hp_spatial import F
from .hp_defense import Session as DefenseSession,prepare as defense_prepare,spatial
from .hp_environment_schema import ENGINE,MILESTONE,LIMITS,SCENE,PLAN
from .spatial_schema import check
from .encounters import encounter
from .encounter_random import Rolls
from .research_jobs import patch

DEBRIS=dict(none=0,minor=100,substantial=300,room=750,building=1500,monumental=3000)
DENSITY=dict(thin=F('.5'),medium=F(1),dense=F(2))
UNSUPPORTED=[
    'Scheduled source-qualified environmental incidents only; no inferred support failure, aimed falling-object attacks, mutual collision, forced displacement or automatic airborne-failure landing.',
    'Fall distance/water eligibility and natural impact/DC/cover are caller-qualified inputs, not a construction or prepared-defense certificate. Scheduled falls represent already-qualified impact incidents, not extra movement.',
    'Independent biological bodies only for incident exposure/clearing. Occupied shells, linked machines, inert object HP, full anatomy and debris attack/tractor clearance are unsupported.',
    'Impact-before-new-Burial thresholds, round-start incident timing, sorted response routes and native pressure cap are named research policies, not newly approved canon.',
    'Rubble incident geometry persists independently of restraint. Its new terrain solidity, partial structural sections, suffocation, ongoing crushing and generic magical dispel are not inferred.',
    'HP-related knockout counts are retained for incident-caused knockouts; no hourly waking/healing/rest engine or general historical knockout migration is supplied.',
    'Earlier combined-defense restrictions remain: no general spell areas, hostile/Collimated combination, conventional shield order, tactics or installation/resource-policy change.'
]

def bounded(value,shape):
    if len(canonical(value).encode())>LIMITS['payload_bytes']:fail('$','bounded environmental request')
    check(value,shape,'$')

def fall_damage(distance,water=False):
    return max(F(0),min(F(1500),3*max(F(0),F(distance)-10))-(100 if water else 0))

def collision(surface_ar,height):
    """Approved diagnostic only; execution of aimed drops is not enabled."""
    h=F(height)
    factor,penalty=(4,-4) if h>=510 else (2,-2) if h>=250 else (1,0)
    return dict(raw=float(max(F(20),2*F(surface_ar))*factor) if h>=10 else 0,attack_penalty=penalty)

class Session(DefenseSession):
    def __init__(self,data,budget=None):
        bounded(data,SCENE);super().__init__(data['defense'],budget)
        self.environment_scene=deepcopy({k:data[k] for k in ('hazards','clearing','policy')})
        self.hazards={h['id']:deepcopy(h) for h in data['hazards']}
        if len(self.hazards)!=len(data['hazards']):fail('$.hazards','unique incident IDs')
        for h in self.hazards.values():
            if h['kind']=='fall':self.biological(h['body'])
            else:
                cells=[tuple(c) for c in h['cells']];cover=[tuple(c) for c in h['cover_cells']]
                if len(set(cells))!=len(cells) or len(set(cover))!=len(cover) or any(not self.board.inside(c) for c in cells+cover):fail('$.hazards.cells','unique real map voxels')
                if not set(cover)<=set(cells):fail('$.cover_cells','actual protective cover inside the incident footprint')
                names=[r['body'] for r in h['responses']]
                if len(set(names))!=len(names):fail('$.responses','one response per actual body')
                for body in names:self.biological(body)
        for o in data['clearing']:
            self.biological(o['actor']);self.biological(o['target'])
            if (o['kind']=='struggle')!=(o['actor']==o['target']):fail('$.clearing','self struggle or other allied rescue')
            if self.entities[o['actor']]['team']!=self.entities[o['target']]['team']:fail('$.clearing','actual allied rescue')
        self.reset_environment()
        for m in self.metrics.values():m.update(environment_exposures=0,environment_damage=0,burial_added=0,burial_removed=0,clearing_actions=0,fall_breaks=0,hp_knockouts=0)
        self.initial['metrics']=deepcopy(self.metrics)

    def biological(self,body):
        if body not in self.characters or self.group(body)!={body}:fail('$.environment','independent biological participant required')

    def reset_environment(self):
        self.burial={b:dict(buildup=F(0),severity=0) for b in self.entities}
        self.rubble={};self.incidents_done=set();self.environment_reports=[]
        self.knockouts={b:0 for b in self.entities};self.knocked_out=set()

    def fresh(self):
        s=super().fresh();s.__class__=Session;s.reset_environment();return s

    def conscious(self,body):
        return self.alive(body) and body not in self.knocked_out and self.sleep[body]['severity']<2

    def effects(self,body):
        out=super().effects(body)
        if hasattr(self,'burial'):
            severity=self.burial[body]['severity'];pressure=min(3,out['pressure']+2*bool(severity))
            out.update(pressure=pressure,agility_penalty=-2*pressure,trapped=pressure==3,
                half_movement=out['half_movement'] or bool(severity),incapacitated=out['incapacitated'] or severity==2 or body in self.knocked_out)
        return out

    def preview_move(self,body,destination,mode):
        if body in getattr(self,'knocked_out',set()) or self.burial.get(body,{}).get('severity')==2:return dict(allowed=False,reason='Buried II or HP knockout prevents movement')
        return super().preview_move(body,destination,mode)

    def burial_receipt(self,body):
        if body not in self.entities:fail('$.body','actual body')
        r=self.burial[body]
        return dict(buildup=float(r['buildup']),severity=r['severity'],status_hp=float(self.basis(body)),
            persists=True,rubble_remains=any(body in row['bodies'] for row in self.rubble.values()))

    def threshold_burial(self,body,new=False):
        r=self.burial[body];h=self.basis(body);severity=2 if r['buildup']>=2*h else 1 if r['buildup']>=h else 0
        r['severity']=severity if new else min(r['severity'],severity)
        if new and severity==2 and self.environment_scene['policy']['break_choice']=='use_dormant_status_break' and self.conscious(body):
            guard=self.guards.get(self.guard_owner(body))
            if guard and guard['state']=='dormant':
                guard.update(state='broken',remaining=0);r.update(buildup=h,severity=1)

    def impact(self,body,amount,fall=False):
        self.biological(body);v=self.vitals[body];g=self.guards.get(self.guard_owner(body));before=F(v['hp']);reserve=F(g['remaining']) if g else F(0)
        alive=self.alive(body);broke=False
        if fall and amount>0 and g and g['state']=='dormant' and (amount>=v['maximum'] or amount>=ceil(F('.51')*(F(v['maximum'])+F(g['maximum'])))):
            v['hp']=0;g.update(state='broken',remaining=0);self.knocked_out.add(body);broke=True;self.metrics[body]['fall_breaks']+=1
        else:
            # Environmental impact is not a crossing weapon packet. Armor is
            # already applied by collapse; falling bypasses armor/ER entirely.
            self.damage(body,floor(amount),False,[20,20])
        if broke or alive and not self.alive(body):
            self.knockouts[body]+=1;self.knocked_out.add(body);self.metrics[body]['hp_knockouts']+=1
        applied=float(before-F(v['hp'])+max(F(0),reserve-F(g['remaining']) if g and not (g['state']=='broken') else F(0)))
        self.metrics[body]['environment_exposures']+=1;self.metrics[body]['environment_damage']+=applied
        return dict(damage=floor(amount),hp_lost=float(before-F(v['hp'])),fall_break=broke,knockout=body in self.knocked_out,
            knockout_count=self.knockouts[body],hp=float(v['hp']),guard={k:float(v) if isinstance(v,F(0).__class__) else v for k,v in g.items()} if g else None)

    def hazard_preview(self,identifier):
        if identifier not in self.hazards:fail('$.hazard','actual incident ID')
        h=self.hazards[identifier]
        if h['kind']=='fall':return dict(kind='fall',body=h['body'],damage=float(fall_damage(h['distance_feet'],h['deep_water'])),avoidance_roll=False)
        cells={tuple(c) for c in h['cells']}
        bodies=sorted(b for b in self.entities if voxels(self.profiles[b],self.positions[b])&cells)
        for b in bodies:self.biological(b)
        return dict(kind='collapse',bodies=bodies,raw_impact=h['raw_impact'],hazard_dc=h['hazard_dc'],buildup=float(DEBRIS[h['debris']]*DENSITY[h['density']]))

    def response(self,h,body,roll):
        effects=self.effects(body);capable=self.conscious(body) and not effects['incapacitated'] and not effects['stunned']
        success=capable and roll+self.interface(body)['stats']['reflex']>=h['hazard_dc']
        r=next((r for r in h['responses'] if r['body']==body),None)
        out=dict(body=body,roll=roll,success=success,escaped=False,cover=False,route=None)
        if not success or r is None:return out
        dest=tuple(r['destination']);speed=F(self.profiles[body]['character_speed_feet'])*(F('.5') if effects['half_movement'] else 1)
        route=self.board.path(body,self.positions[body],dest,self.positions,self.group(body),speed,'ground');out['route']=route
        if not route['allowed']:return out
        footprint=voxels(self.profiles[body],dest);cells={tuple(c) for c in h['cells']}
        escaped=not bool(footprint&cells);cover=footprint<={tuple(c) for c in h['cover_cells']}
        if not escaped and not cover:return out
        self.positions[body]=dest;out.update(escaped=escaped,cover=cover)
        return out

    def apply_hazard(self,identifier,rolls):
        h=self.hazards[identifier];preview=self.hazard_preview(identifier)
        if h['kind']=='fall':return dict(id=identifier,kind='fall',body=h['body'],impact=self.impact(h['body'],fall_damage(h['distance_feet'],h['deep_water']),True))
        if set(rolls)!=set(preview['bodies']) or any(type(r) is not int or not 1<=r<=20 for r in rolls.values()):fail('$.hazard_rolls','one actual d20 Reflex roll per exposed body')
        # Every recipient is fixed before displacement or injury. Never apply
        # multiple copies to a multi-voxel body or evade by overlapping allies.
        recipients=[];self.rubble[identifier]=dict(cells=deepcopy(h['cells']),bodies=list(preview['bodies']))
        for body in preview['bodies']:
            response=self.response(h,body,rolls[body]);factor=F(0) if response['escaped'] else F('.5') if response['cover'] else F(1)
            amount=max(F(0),F(h['raw_impact'])-F(self.interface(body)['stats']['armor']))*factor
            impact=self.impact(body,amount);buildup=F(preview['buildup'])*factor
            if buildup:
                self.burial[body]['buildup']+=buildup;self.metrics[body]['burial_added']+=float(buildup);self.threshold_burial(body,True)
            recipients.append(dict(response,impact=impact,burial_added=float(buildup),burial=self.burial_receipt(body)))
        self.refresh_links()
        return dict(id=identifier,kind='collapse',recipients=recipients)

    def maintain_flight(self,actor):
        reports=[]
        for h in self.hazards.values():
            if h['round']!=self.round or h['id'] in self.incidents_done:continue
            if self.rolls is None:fail('$.hazard','seeded worker context required')
            preview=self.hazard_preview(h['id'])
            rolls={b:self.rolls.d20(self.round,b,self.entities[b]['team'],'environment_reflex',h['id']) for b in preview.get('bodies',[])}
            reports.append(self.apply_hazard(h['id'],rolls));self.incidents_done.add(h['id'])
        self.environment_reports=reports
        return super().maintain_flight(actor)

    def clear_material(self,o):
        actor=o['actor'];target=o['target'];remaining=self.budget(actor)['actions_remaining'];effects=self.effects(actor)
        self.biological(actor);self.biological(target)
        if (o['kind']=='struggle')!=(actor==target) or self.entities[actor]['team']!=self.entities[target]['team']:fail('$.clearing','self struggle or other allied rescue')
        if actor not in self.open or not self.conscious(actor) or effects['stunned'] or self.conditions[actor].effects(self.basis(actor))['incapacitated']:
            return dict(committed=False,reason='conscious lawful actor on actual open turn required')
        if not o['material_access_confirmed'] or remaining<o['actions'] or not self.burial[target]['buildup']:return dict(committed=False,reason='actual accessible debris, buildup and shared actions required')
        if o['kind']=='rescue':
            if self.burial[actor]['severity']==2:return dict(committed=False,reason='Buried II only permits self struggle')
            profile=dict(range_feet=5,smoke_sense=False,ignore_smoke=True)
            if not self.board.delivery(actor,target,profile,self.positions,self.group(actor)|self.group(target))['allowed']:return dict(committed=False,reason='actual nearby unobstructed material access required')
        removed=F(0)
        for _ in range(o['actions']):
            r=self.burial[target]
            amount=max(F(1),2*F(self.characters[actor]['attributes']['effective']['str'])) if o['kind']=='struggle' else self.basis(target)*(F('.25') if r['severity']==2 else F('.5'))
            take=min(r['buildup'],amount);r['buildup']-=take;removed+=take;self.threshold_burial(target)
        budget=deepcopy(self.budget(actor));budget['actions_remaining']-=o['actions'];self.budgets[(self.round,actor)]=budget
        self.metrics[actor]['clearing_actions']+=o['actions'];self.metrics[target]['burial_removed']+=float(removed)
        return dict(committed=True,removed=float(removed),burial=self.burial_receipt(target),budget_after=budget)

    def _resolve(self,e):
        out=super()._resolve(e)
        if out['committed'] and e['kind']=='turn_start':
            out['environment_incidents']=deepcopy(self.environment_reports);out['environment_clearing']=[]
            for o in self.environment_scene['clearing']:
                if o['round']==self.round and o['actor']==e['actor']:out['environment_clearing'].append(self.clear_material(o))
        return out

    def resolve(self,e):
        out=super().resolve(e);out['engine']=ENGINE;return out

    def snapshot(self):
        out=super().snapshot()
        if hasattr(self,'burial'):out['environment']=dict(burial={b:self.burial_receipt(b) for b in sorted(self.entities)},
            rubble=deepcopy(self.rubble),incidents_done=sorted(self.incidents_done),knockouts=dict(self.knockouts),knocked_out=sorted(self.knocked_out),policy=deepcopy(self.environment_scene['policy']))
        return out

def trial(template,data,seed,index,max_rounds,trace,pulse):
    s=copy(template);scenario=spatial(data['defense'])['encounter'];s.rolls=Rolls(seed,index,scenario['teams'])
    return encounter(s,scenario,seed,index,max_rounds,trace,pulse)

def prepare(plan):
    bounded(plan,PLAN);rows=[];work=0;size=len(canonical(plan).encode());budget=[LIMITS['construction_steps']]
    for case in plan['cases']:
        data=patch(plan['base'],case['changes']);s=Session(data,budget)
        old,bw=defense_prepare(dict(plan,base=data['defense'],cases=[dict(label=case['label'],changes=[])]))
        work+=bw+plan['trials']*(len(data['hazards'])*LIMITS['geometry_steps']+plan['max_rounds']*len(data['clearing'])*8192)
        receipts=dict(old[0]['receipts'],environment=deepcopy(s.environment_scene),unsupported=list(UNSUPPORTED))
        size+=len(canonical(receipts).encode())+131072+plan['trials']*128+plan['trace_trials']*(LIMITS['trace_bytes']+len(canonical(s.snapshot()).encode()))
        rows.append(dict(label=case['label'],data=data,template=s,receipts=receipts))
    if len({c['label'] for c in plan['cases']})!=len(rows) or plan['trials']*len(rows)>LIMITS['encounters'] or work>plan['max_work'] or size>LIMITS['result_bytes']:fail('$.plan','bounded environment cases, work, trials and results')
    return rows,work
