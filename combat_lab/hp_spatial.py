"""Current HP spatial adapter: real geometry gates, shared budgets and paid movement."""
from copy import copy,deepcopy
from fractions import Fraction
from math import prod
from .engine import canonical
from .expressions import fail
from .engineering import named
from .spatial_schema import check
from .shared_burning_schema import EVENT
from .encounters import Session as BodySession,validate_scenario,encounter,UNSUPPORTED as OLD_GAPS
from .encounter_random import Rolls
from .research_jobs import patch
from .powered_jobs import digest,node_count
from .hp_geometry import Board,voxels
from .hp_spatial_schema import ENGINE,MILESTONE,LIMITS,SCENE,PLAN,QUERY,MOVE

F=lambda x:Fraction(str(x))
UNSUPPORTED=[x.replace('stationary blind location','qualified sight profiles').replace('medical/chronic Hex, spatial play and tactics','medical/chronic Hex and tactics')
    for x in OLD_GAPS if not x.startswith(('Stationary scripted','Stationary serial','Candidate cases'))]+[
    '4.2-M1 bounded direct-target maps only; no area shapes, terrain/barrier damage, interception damage, forced displacement, reach-control contests or tactical AI.',
    'Single active encounter only. Reinforcement placement, spatial waves/intermissions and mission travel/recovery are not silently inferred.',
    'Five-foot orthogonal voxels, flat supported footprints, one-cell steps, closed rays and retained corpse footprints are explicit test policies.',
    'Character speed/flight, footprints, direct delivery ranges and Smoke Sense qualification are sourced conditional inputs; no automatic racial/anatomical certification or trained-speed conversion.',
    'One controller movement commitment: free ordinary allowance, one-action double allowance or two-action quadruple allowance are explicit HP-prototype tests. No extra attack or split-movement engine is granted.',
    'Map knowledge and orders are scripted inputs, not an observer-limited decision policy. Transparent solids can be seen through but block delivery until a real barrier interaction is implemented.',
    'Airborne machines pay actual upkeep each body turn. Disabled/destroyed airborne hardware or failed airborne operation rejects as unsupported; falling/collision is not replaced with free hovering.',
    'Terrain partial-cover bonuses, anatomical aim points, interception and contact resolution are not certified; footprint-ray visibility is an explicit geometry test model.'
]


def bounded(value,shape):
    if len(canonical(value).encode())>LIMITS['payload_bytes']:fail('$','bounded HP spatial request')
    check(value,shape,'$')


class Session(BodySession):
    def __init__(self,data,budget=None):
        bounded(data,SCENE);base=validate_scenario(data['encounter'],budget);self.__dict__=base.__dict__
        self.spatial_scene=deepcopy(data);self.profiles={p['body']:deepcopy(p) for p in data['bodies']}
        if len(self.profiles)!=len(data['bodies']) or set(self.profiles)!=set(self.entities):fail('$.bodies','one spatial footprint per actual physical entity')
        if len(data['encounter']['phases'])!=1 or data['encounter']['intermission_rounds']:fail('$.phases','one active spatial encounter; reinforcement/intermission placement remains unsupported')
        self.positions={b:tuple(p['position']) for b,p in self.profiles.items()}
        self.board=Board(self.spatial_scene['world'],self.profiles);self.delivery_profiles={}
        for b,p in self.profiles.items():
            if p['width']*p['depth']*p['height']>LIMITS['body_voxels']:fail('$.bodies','at most sixteen actual occupied voxels per body')
            if b in self.machines:
                if p['character_speed_feet'] or p['flight_qualified']:fail('$.bodies','machines use actual propulsion, not character speed/flight overrides')
                if p['travel']=='flight' and not self.receipts[b]['movement']['flight']:fail('$.bodies','actual flight-capable propulsion')
            elif p['travel']=='flight' and not p['flight_qualified']:fail('$.bodies','explicit qualified biological flight profile')
        for mid,m in self.machines.items():
            occupant=self.machine_states[mid]['occupant']
            if occupant is not None and (self.positions[occupant]!=self.positions[mid] or not voxels(self.profiles[occupant],self.positions[occupant])<=voxels(self.profiles[mid],self.positions[mid])):
                fail('$.positions','actual occupied pilot contained at the shell anchor')
        for b,p in self.positions.items():
            if not self.board.legal(b,p,self.board.occupied(self.positions,self.group(b)),self.travel(b)):
                fail('$.positions','actual nonoverlapping supported footprint inside the map: '+b)
        for mid,state in self.machine_states.items():
            if state['mode']=='remote' and not self.remote_geometry(mid,self.positions)['allowed']:
                fail('$.remote_link','actual initial hardware range and clear spatial transmission path')
        for d in data['deliveries']:
            b=d['body'];kind=d['kind'];source=d['source'];key=(b,kind,source)
            if b not in self.entities or key in self.delivery_profiles:fail('$.deliveries','unique actual body/source profiles')
            if kind=='physical':
                valid=source in self.weapons and self.weapons[source]['owner']==b
            elif kind=='condition':
                s=self.condition_sources.get(source,self.spells.get(source))
                valid=s is not None and (s['body'] if s.get('kind')=='mounted' else s['actor'])==b
            elif kind=='counter':valid=source in self.counters and self.counters[source]['actor']==b
            elif kind=='wake':valid=b in self.characters and source=='wake'
            else:valid=source in self.machines and self.machines[source]['hardening'] is not None and self.machines[source]['hardening']['supporter']==b
            if not valid:fail('$.deliveries','actual owned bound effect, counter or allied support')
            if not d['requires_sight'] and (kind in ('physical','condition') or d['range_feet']>5):
                fail('$.deliveries','nonvisual profiles only for actual nearby/self utilities; blind ranged targeting remains unsupported')
            permission=d['smoke_sense_permission'];actor=self.control_actor(b)
            if d['smoke_sense']:
                choices=self.characters.get(actor,{}).get('configuration',{}).get('build',{}).get('permissions',[])
                if not any(p['id']==permission and p['kind']=='spell' and 'utility' in p['effects'] for p in choices):
                    fail('$.smoke_sense','actual qualified utility permission; no free Smoke Sense')
            elif permission is not None:fail('$.smoke_sense','no unused qualification alias')
            self.delivery_profiles[key]=deepcopy(d)
        for st in data['encounter']['strategies']:
            if st['kind']!='hold':self.profile(st['body'],st['kind'],st.get('weapon',st.get('source')))
        for u in data['encounter']['utilities']:
            if u['kind']=='condition_counter':self.profile(u['actor'],'counter',u['counter'])
            elif u['kind']=='wake':self.profile(u['actor'],'wake','wake')
            else:self.profile(u['actor'],'support',u['machine'])
        self.orders={};owners=set()
        for o in data['orders']:
            b=o['body']
            if b not in self.entities:fail('$.orders','actual physical body')
            actor=self.control_actor(b);key=(o['round'],actor)
            if key in owners:fail('$.orders','one movement commitment per actual controller/round')
            owners.add(key);self.orders[key]=deepcopy(o)
        self.moved=set();self.prepaid=set();self.attack_context=None;self.rolls=None
        for m in self.metrics.values():m.update(movement_attempts=0,moves=0,movement_feet=0,move_actions=0,geometry_blocks=0)
        self.initial['metrics']=deepcopy(self.metrics)

    def fresh(self):
        s=super().fresh();s.__class__=Session
        s.positions={b:tuple(p['position']) for b,p in self.profiles.items()}
        s.board=Board(s.spatial_scene['world'],s.profiles);s.moved=set();s.prepaid=set();s.attack_context=None
        return s

    def group(self,body):
        for mid,state in self.machine_states.items():
            if state['occupant']==body or mid==body:return {mid}|({state['occupant']} if state['occupant'] is not None else set())
        return {body}

    def travel(self,body):
        for mid,state in self.machine_states.items():
            if state['occupant']==body:return self.profiles[mid]['travel']
        return self.profiles[body]['travel']

    def profile(self,body,kind,source):
        p=self.delivery_profiles.get((body,kind,source))
        if p is None:fail('$.deliveries','explicit qualified range/visibility profile for every actual action')
        return p

    def remote_geometry(self,mid,positions):
        m=self.machines[mid];actor=m['operator'];q=self.components[m['remote_component']]['quality']
        profile=dict(range_feet=(0,30,45,60,80,100,0)[q],smoke_sense=False,ignore_smoke=True)
        return self.board.delivery(actor,mid,profile,positions,self.group(actor)|self.group(mid))

    def geometry(self,body,kind,source,target,sight_only=False):
        if body not in self.entities or target not in self.entities:fail('$.target','actual physical source and target')
        profile=deepcopy(self.profile(body,kind,source))
        if profile['requires_sight'] or sight_only:
            if any(self.effects(b)['binding_part']=='eyes' for b in {body,self.control_actor(body)}):
                return dict(allowed=False,visible=False,reason='actual body/controller cannot meet required visual access')
        else:profile['ignore_smoke']=True
        if sight_only:profile['range_feet']=1000000
        return self.board.delivery(body,target,profile,self.positions,self.group(body)|self.group(target),sight_only)

    def preview_move(self,body,destination,mode):
        if body not in self.entities:fail('$.body','actual physical body')
        actor=self.control_actor(body);cost=dict(walk=0,dash=1,double_dash=2)[mode]
        if any(self.machine_states[mid]['occupant']==body for mid in self.machines):
            return dict(allowed=False,reason='occupied pilot follows shell; no independent pilot move')
        if not self.alive(body) or not self.alive(actor):return dict(allowed=False,reason='actual body/controller defeated')
        for target in {body,actor}:
            e=self.effects(target)
            if e['stunned'] or e['incapacitated'] or self.sleep[target]['severity']==2:return dict(allowed=False,reason='body/controller stunned or incapacitated')
        if (self.round,actor) in self.moved:return dict(allowed=False,reason='controller movement already committed')
        if self.budget(actor)['actions_remaining']<cost:return dict(allowed=False,reason='actual shared action budget')
        if body in self.machines:
            if self.disabled(body):return dict(allowed=False,reason='actual Stability-disabled machine')
            speed=self.structural_receipt(body)['movement']['speed']
        else:speed=self.profiles[body]['character_speed_feet']
        half=any(self.effects(t)['half_movement'] for t in {actor,body})
        allowance=F(speed)*dict(walk=1,dash=2,double_dash=4)[mode]*(F('.5') if half else 1)
        result=self.board.path(body,self.positions[body],destination,self.positions,self.group(body),allowance,self.travel(body))
        result.update(allowance_feet=float(allowance),actions=cost,requires_actual_operation=body in self.machines)
        if result['allowed']:
            positions=dict(self.positions);positions.update({b:tuple(destination) for b in self.group(body)})
            for mid,state in self.machine_states.items():
                if state['mode']=='remote' and self.alive(mid) and body in (mid,self.machines[mid]['operator']):
                    link=self.remote_geometry(mid,positions)
                    if not link['allowed']:result.update(allowed=False,reason='movement endpoint would break actual remote link',remote_link=link);break
        if result['allowed'] and not result['distance_feet']:result.update(allowed=False,reason='no actual movement')
        return result

    def move(self,e,preview=None):
        body=e['body'];actor=e['actor']
        if actor not in self.open or self.control_actor(body)!=actor:fail('$.move','actual open controller turn')
        preview=preview or self.preview_move(body,e['destination'],e['mode'])
        if not preview['allowed']:return dict(committed=False,reason=preview['reason'],movement=preview)
        if body in self.machines:
            state=self.machine_states[body]
            if state['paid_round']!=self.round or not state['active'] or self.disabled(body) or not self.alive(body):
                return dict(committed=False,reason='real paid active propulsion required',movement=preview)
        state=deepcopy(self.budget(actor));state['actions_remaining']-=preview['actions'];self.budgets[(self.round,actor)]=state
        self.positions[body]=tuple(e['destination'])
        for other in self.group(body)-{body}:self.positions[other]=self.positions[body]
        self.moved.add((self.round,actor));m=self.metrics[body]
        m['moves']+=1;m['movement_feet']+=preview['distance_feet'];m['move_actions']+=preview['actions']
        return dict(committed=True,movement=preview,positions={b:list(self.positions[b]) for b in self.group(body)})

    def automatic_move(self,actor):
        o=self.orders.get((self.round,actor))
        if o is None:return None
        body=o['body'];self.metrics[body]['movement_attempts']+=1
        preview=self.preview_move(body,o['destination'],o['mode'])
        if not preview['allowed']:return dict(committed=False,reason=preview['reason'],movement=preview)
        operation=None
        if body in self.machines and self.machine_states[body]['paid_round']!=self.round:
            operation=self.pay_propulsion(body,actor)
            if not operation['committed'] or operation.get('allowed') is False:return dict(committed=False,reason='actual propulsion operation failed',operation=operation)
        result=self.move(dict(actor=actor,body=body,destination=o['destination'],mode=o['mode']),preview)
        if operation is not None:result['operation']=operation
        return result

    def pay_propulsion(self,body,actor):
        if self.rolls is None:fail('$.movement','actual seeded worker context before automatic propulsion')
        def roll(kind,detail=''):return self.rolls.d20(self.round,body,self.entities[body]['team'],kind,detail)
        operation=super()._resolve(dict(kind='operate',id='s_'+digest([self.round,body,'movement_operation']),actor=actor,machine=body,round=self.round,
            burst=False,override=False,sustained_roll=roll('sustained'),burst_roll=roll('burst'),
            stability_rolls=[roll('operation_stability','0'),roll('operation_stability','1')]))
        if operation['committed'] and operation.get('allowed') is not False:self.prepaid.add((self.round,body))
        return operation

    def airborne(self,body):
        if body not in self.machines or self.profiles[body]['travel']!='flight':return False
        p=self.positions[body]
        return any(p[2]>self.board.column(x,y)['floor'] for x,y,_ in voxels(self.profiles[body],p))

    def maintain_flight(self,actor):
        results=[]
        for mid in self.machines:
            if self.control_actor(mid)!=actor or not self.airborne(mid):continue
            if not self.alive(mid) or self.disabled(mid):fail('$.flight','airborne failure requires unsupported falling/collision resolution')
            if self.machine_states[mid]['paid_round']!=self.round:
                r=self.pay_propulsion(mid,actor);results.append(dict(body=mid,operation=r))
                if not r['committed'] or r.get('allowed') is False:fail('$.flight','failed airborne upkeep requires unsupported falling/collision resolution')
        return results

    def damage(self,target,amount,critical,rolls,structural=False,recheck=True):
        out=super().damage(target,amount,critical,rolls,structural=structural,recheck=recheck)
        if hasattr(self,'positions') and self.airborne(target) and (not self.alive(target) or self.disabled(target)):
            fail('$.flight','airborne defeat/disablement requires unsupported falling/collision resolution')
        return out

    def operate(self,e):
        key=(self.round,e['machine'])
        if self.machine_states[e['machine']]['mode']=='remote':
            link=self.remote_geometry(e['machine'],self.positions)
            if not link['allowed']:return dict(committed=False,allowed=False,reason='actual remote control path/range unavailable',remote_link=link)
        if e['kind']=='operate' and key in self.prepaid:
            self.prepaid.remove(key);return dict(committed=True,allowed=True,already_paid_for_movement=True)
        return super().operate(e)

    def interface(self,body,w=None):
        result=super().interface(body,w)
        if getattr(self,'attack_context',None) is not None and self.attack_context['body']==body:
            for k in ('physical_accuracy','magical_accuracy'):
                if k in result['stats']:result['stats'][k]+=self.attack_context['modifier']
        return result

    def resolve(self,e):
        check(e,MOVE if e.get('kind')=='move' else EVENT,'$.event')
        if e['kind'] in ('control','recharge'):fail('$.event','spatial control transitions/servicing placement are not supported in M1')
        if e['id'] in self.used or e['round']<self.round or e['actor'] not in self.entities:fail('$.event','unique IDs, monotonic clock and actual actor')
        if e['round']>self.round and self.open:fail('$.event','close actual turns before advancing')
        self.used.add(e['id']);self.round=e['round']
        if e['kind']=='move':
            if e['body'] not in self.entities:fail('$.body','actual physical body')
            self.metrics[e['body']]['movement_attempts']+=1
        stage=deepcopy(self);result=stage._resolve(deepcopy(e))
        self.board.steps=stage.board.steps
        if result['committed']:self.__dict__.update(stage.__dict__)
        elif result.get('geometry',{}).get('allowed') is False:self.metrics[result['spatial_body']]['geometry_blocks']+=1
        return dict(result,engine=ENGINE,body_resolver_engine='shared-burning-1')

    def _resolve(self,e):
        kind=e['kind']
        if kind=='move':return self.move(e)
        binding=None
        if kind=='attack':binding=(e['body'],'physical',e['weapon'],e['target'])
        elif kind in ('status_cast','condition_attack'):
            source=self.condition_sources.get(e['source'],self.spells.get(e['source']))
            if source is None:fail('$.source','actual condition source')
            binding=(source['body'] if source.get('kind')=='mounted' else source['actor'],'condition',e['source'],e['target'])
        elif kind=='condition_counter':binding=(e['actor'],'counter',e['counter'],e['target'])
        elif kind=='wake':binding=(e['actor'],'wake','wake',e['target'])
        elif kind=='support':binding=(e['actor'],'support',e['machine'],e['machine'])
        if binding is not None:
            body,_,_,_=binding;geometry=self.geometry(*binding)
            if not geometry['allowed']:return dict(committed=False,reason=geometry['reason'],geometry=geometry,spatial_body=body)
            self.attack_context=dict(body=body,modifier=geometry['accuracy_modifier'])
            try:result=super()._resolve(e)
            finally:self.attack_context=None
            result['geometry']=geometry;return result
        result=super()._resolve(e)
        if result['committed'] and kind=='turn_start':
            result['flight_upkeep']=self.maintain_flight(e['actor'])
            result['spatial_move']=self.automatic_move(e['actor'])
        return result

    def snapshot(self):
        out=super().snapshot()
        if hasattr(self,'positions'):out['spatial']=dict(positions={b:list(p) for b,p in sorted(self.positions.items())},
            movement_commits=[dict(round=r,actor=a) for r,a in sorted(self.moved)],world_sha256=digest(self.spatial_scene['world']),geometry_steps=self.board.steps)
        return out


def trial(template,data,seed,index,max_rounds,trace,pulse):
    bound=copy(template);bound.rolls=Rolls(seed,index,data['encounter']['teams'])
    return encounter(bound,data['encounter'],seed,index,max_rounds,trace,pulse)


def prepare(plan):
    bounded(plan,PLAN)
    if plan['trials']%2 or len({c['label'] for c in plan['cases']})!=len(plan['cases']):fail('$.plan','even paired trials and unique cases')
    construction=[LIMITS['construction_steps']];rows=[];work=0;size=len(canonical(plan).encode())+65536
    for case in plan['cases']:
        data=patch(plan['base'],case['changes']);s=Session(data,construction);world=data['world'];volumes=[p['width']*p['depth']*p['height'] for p in data['bodies']]
        rays=max(volumes)**2;ray_steps=8*(world['width']+world['height']+world['levels'])
        path_work=world['width']*world['height']*world['levels']*8*max(volumes)
        query_work=rays*(ray_steps+1)+sum(volumes)
        queries=16*len(s.entities)+len(data['encounter']['utilities'])+2*len(s.machines)+len(s.entities)*len(s.machines)
        geometry=plan['max_rounds']*(queries*query_work+len(s.entities)*path_work)+2*sum(volumes)*len(s.entities)+len(s.machines)*query_work
        if geometry>LIMITS['geometry_steps']:fail('$.plan','per-sequence worst-case geometry budget; reduce map/footprints/rounds')
        case_work=plan['trials']*(geometry+plan['max_rounds']*(2+len(s.entities)+len(data['encounter']['utilities'])+2*len(s.machines))*(512+8*node_count(data['encounter']['scene'])))
        work+=case_work;receipts=s.receipts_report();receipts.update(spatial_policy=deepcopy(data['policy']),world_sha256=digest(world),
            footprints=deepcopy(data['bodies']),deliveries=deepcopy(data['deliveries']),unsupported=list(UNSUPPORTED))
        snapshot=len(canonical(s.snapshot()).encode())+plan['max_rounds']*len(s.entities)*512+32768
        size+=len(canonical(receipts).encode())+65536+plan['trials']*128+plan['trace_trials']*(LIMITS['trace_bytes']+snapshot)
        rows.append(dict(label=case['label'],data=data,template=s,receipts=receipts))
    if plan['trials']*len(rows)>LIMITS['encounters'] or work>plan['max_work']:fail('$.plan','all trials, paths and sightlines within declared encounter/work bounds')
    if size>LIMITS['result_bytes']:fail('$.plan','bounded spatial result, traces and final snapshots')
    return rows,work
