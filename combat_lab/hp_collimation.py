"""Fixed permeable one-way faces over the unchanged typed packet resolver."""
from copy import copy,deepcopy
from fractions import Fraction
from itertools import combinations,product
from math import ceil,floor,prod,sqrt
from .engine import canonical
from .expressions import fail
from .spatial_schema import check
from .hp_geometry import voxels
from .hp_spatial import F
from .hp_interception import Session as InterceptionSession,prepare as old_prepare,UNSUPPORTED as OLD_GAPS
from .hp_barrier import Session as BarrierSession
from .encounters import encounter
from .encounter_random import Rolls
from .powered_jobs import digest
from .research_jobs import patch
from .hp_collimation_schema import ENGINE,MILESTONE,LIMITS,SCENE,PLAN,EVENTS

UNSUPPORTED=[x for x in OLD_GAPS if not x.startswith(('Qualified direct','One-voxel','Status BR'))]+[
    'One actual handheld Collimated wall only, owned by an independent one-voxel character. No simultaneous creature-anchored field, multiple walls, other projector sizes, hostile anchors, Hardlight or physical-shield ordering.',
    'Qualified direct ordinary/mounted weapon HP and Freeze/pure Binding/Sonic/ordinary Burning only. Area/grenade/launcher packets, structural attacks and internal/status_cast effects reject; no silent area protection.',
    'Wall dimensions, closed edges, every-face-tile link and endpoint-body exclusion are explicit voxel tests, not final dimensions or anatomical coverage. Activation selects a declared placement; active relocation/reorientation requires deactivation and a new activation.',
    'One fixed full upkeep per wall, one fixed full cost per eligible direct attack, independent matching hybrid components. No shield HP, terrain collision, personal shield, grapple, blanket status removal or extra action.'
]


def bounded(value,shape):
    if len(canonical(value).encode())>LIMITS['payload_bytes']:fail('$','bounded Collimated wall request')
    check(value,shape,'$')


def segment_cells(start,end):
    """Closed voxel supercover for rational endpoints, including half-cell faces."""
    start=tuple(map(F,start));end=tuple(map(F,end));current=[floor(x+Fraction(1,2)) for x in start]
    delta=[end[i]-start[i] for i in range(3)];step=[1 if d>0 else -1 if d<0 else 0 for d in delta]
    seen=set();out=[]
    def add(p):
        choices=[(c-1,c) if not delta[i] and start[i]==c-Fraction(1,2) else (c,) for i,c in enumerate(p)]
        for point in product(*choices):
            if point not in seen:seen.add(point);out.append(point)
    initial=[(c-1,c) if s==c-Fraction(1,2) else (c,) for s,c in zip(start,current)]
    for p in product(*initial):add(p)
    times=[(F(current[i])+F('.5')*step[i]-start[i])/delta[i] if delta[i] else None for i in range(3)]
    advance=[1/abs(d) if d else None for d in delta]
    while any(t is not None and t<=1 for t in times):
        value=min(t for t in times if t is not None);axes=[i for i,t in enumerate(times) if t==value]
        for count in range(1,len(axes)+1):
            for changed in combinations(axes,count):
                p=list(current)
                for i in changed:p[i]+=step[i]
                add(p)
        for i in axes:current[i]+=step[i];times[i]+=advance[i]
    return out


def contact(placement,start,end):
    axis=placement['axis'];plane=F(placement['boundary'])-F('.5');a=F(start[axis]);b=F(end[axis])
    if (b-a)*placement['protected_sign']<=0 or not min(a,b)<plane<max(a,b):return dict(crossing=False,reason='same side, coplanar or outward delivery')
    t=(plane-a)/(b-a);axes=[i for i in range(3) if i!=axis]
    point=[F(start[i])+t*(F(end[i])-F(start[i])) for i in range(3)]
    inside=all(F(low)-F('.5')<=point[i]<=F(low+span)-F('.5') for i,low,span in zip(axes,placement['low'],placement['span']))
    return dict(crossing=inside,reason='incoming protected face' if inside else 'outside declared face',point=[float(x) for x in point],fraction=float(t))


class Session(InterceptionSession):
    def __init__(self,data,budget=None):
        bounded(data,SCENE);inner=data['interception'];p=inner['projection'];l=p['barrier']['launcher'];a=l['area']
        if p['orders'] or p['barrier']['orders'] or a['orders'] or l['orders']:fail('$.scope','wall controls only; personal fields and scripted area/launcher packets unsupported')
        super().__init__(inner,budget)
        self.collimation_scene=deepcopy(data);self.wall_bindings={w['barrier']:deepcopy(w) for w in data['walls']}
        if len(self.barriers)!=1 or set(self.wall_bindings)!=set(self.barriers):fail('$.walls','one actual projector converted exclusively to one Collimated wall')
        for bid,w in self.wall_bindings.items():
            b=self.barrier(bid);c=self.components.get(w['collimator']);rig=self.assemblies.get(w['assembly'])
            if c is None or c['classification']!='collimator' or c['size']!='handheld' or c['finished_weight']<=0 or c['quality']!=self.components[b['component']]['quality'] or self.ratings(c['id'])!={'range_multiplier':1.5}:
                fail('$.walls','actual positive-Weight same-size/Quality Collimator with sourced range multiplier')
            if rig is None or rig['owner']!=b['body'] or rig['component_ids']!=[c['id']] or w['assembly']==b['assembly']:
                fail('$.walls','actual separately accounted passive Collimator attachment assembly')
            if not any(x['actor']==b['body'] and x['equipment']==b['equipment'] and {b['assembly'],w['assembly']}<=set(x['assemblies']) for x in self.scene['loadouts']):
                fail('$.walls','same actually equipped item pays complete projector and Collimator burden')
            if any(c['id'] in other['component_ids'] for aid,other in self.assemblies.items() if aid!=w['assembly']):fail('$.walls','distinct Collimator hardware, not a reused functional part')
        self.placements={v['id']:deepcopy(v) for v in data['placements']}
        if len(self.placements)!=len(data['placements']):fail('$.placements','unique bounded world placement IDs')
        self.face_points={};self.face_cells={}
        for v in self.placements.values():self.validate_placement(v)
        self.wall_orders={}
        for o in data['orders']:
            key=(o['round'],o['body'])
            if key in self.wall_orders:fail('$.orders','one wall script per actual owner turn')
            for action in o['actions']:
                self.barrier(action['barrier'],o['body'])
                if action['kind']=='activate':self.placement(action['placement'])
            self.wall_orders[key]=deepcopy(o)
        for st in self.barrier_states.values():st.update(placement=None,target=None)
        self.wall_startup_receipts=[]
        for m in self.metrics.values():m.update(collimated_contacts=0)
        self.initial['metrics']=deepcopy(self.metrics)

    def placement(self,pid):
        if pid not in self.placements:fail('$.placement','declared bounded world placement')
        return self.placements[pid]

    def validate_placement(self,v):
        dimensions=[self.board.world[k] for k in ('width','height','levels')];axis=v['axis'];axes=[i for i in range(3) if i!=axis]
        if not 0<v['boundary']<dimensions[axis] or prod(v['span'])>LIMITS['wall_tiles'] or any(low+span>dimensions[i] for i,low,span in zip(axes,v['low'],v['span'])):
            fail('$.placements','bounded face inside actual map with at most 16 declared tiles')
        points=[];cells=set()
        for u,z in product(*(range(low,low+span) for low,span in zip(v['low'],v['span']))):
            point=[None]*3;point[axis]=F(v['boundary'])-F('.5');point[axes[0]]=u;point[axes[1]]=z;points.append(tuple(point))
            for side in (v['boundary']-1,v['boundary']):
                c=list(point);c[axis]=side;cells.add(tuple(c))
        if any(self.board.solid(c) for c in cells):fail('$.placements','open physical face tiles, without solid-terrain intrusion')
        self.face_points[v['id']]=points;self.face_cells[v['id']]=cells

    def fresh(self):
        s=super().fresh();s.__class__=Session;s.wall_startup_receipts=[]
        for st in s.barrier_states.values():st.update(placement=None,target=None)
        return s

    def wall_projection(self,b,pid,positions=None):
        self.placement(pid);positions=positions or self.positions
        if not self.alive(b['body']):return dict(allowed=False,reason='projector owner defeated',range_feet=45)
        source=positions[b['body']];owner=voxels(self.profiles[b['body']],source);face=self.face_cells[pid]
        obstacles=self.board.occupied(positions,self.group(b['body']))-face
        samples=[]
        for point in self.face_points[pid]:
            squared=sum((F(source[i])-point[i])**2 for i in range(3));self.board.tick()
            if squared*25>45**2:return dict(allowed=False,reason='wall face exceeds actual 45-ft Collimated range',range_feet=45)
            cells=segment_cells(source,point);self.board.tick(len(cells))
            if any(self.board.solid(c,sight=True) or c in obstacles for c in cells if c not in owner):return dict(allowed=False,reason='wall face Line of Light interrupted',range_feet=45)
            smoke=sum(self.board.column(c[0],c[1])['smoke'] for c in cells)
            if smoke>=5:return dict(allowed=False,reason='wall face light link fails declared smoke rule',range_feet=45)
            samples.append(dict(point=[float(x) for x in point],distance_feet=sqrt(squared)*5,smoke_tiles=smoke))
        return dict(allowed=True,range_feet=45,placement=pid,face_samples=samples)

    def projection(self,b,target,positions=None):
        pid=self.barrier_states[b['id']]['placement']
        if pid is None:return dict(allowed=False,reason='actual active world placement required')
        return self.wall_projection(b,pid,positions)

    def end_field(self,b,reason):
        result=super().end_field(b,reason);result.pop('target',None);result['placement']=self.barrier_states[b['id']]['placement'];return result

    def preview_wall(self,bid):
        b=self.barrier(bid);out=self.preview_barrier(bid);st=self.barrier_states[bid]
        out.update(scope='qualified direct packets through one fixed one-way world face',collimator=self.wall_bindings[bid]['collimator'],
            placement=deepcopy(self.placements[st['placement']]) if st['placement'] else None,link=self.projection(b,None) if st['active'] else None,solid=False)
        return out

    def crossing(self,body,kind,source,target,pid):
        v=self.placement(pid)
        if kind=='condition' and self.packet(source)['body']!=body:fail('$.body','actual owner/body of the qualified condition source')
        g=self.geometry(body,kind,source,target)
        self.board.tick()
        c=contact(v,g['source_cell'],g['target_cell']) if g['allowed'] else dict(crossing=False,reason='actual delivery unavailable')
        return dict(c,geometry=g,placement=pid)

    def control_wall(self,e):
        b=self.barrier(e['barrier'],e['actor']);st=self.barrier_states[b['id']]
        if e['kind']=='wall_activate':
            pid=e['placement'];self.placement(pid)
            if st['active']:return dict(committed=False,reason='deactivate the existing wall before changing placement')
            link=self.wall_projection(b,pid)
            if not link['allowed']:return dict(committed=False,reason='actual fixed-wall projection unavailable',projection=link)
        inner={k:v for k,v in e.items() if k!='placement'};inner['kind']=e['kind'].replace('wall_','barrier_')
        result=BarrierSession.control_barrier(self,inner)
        if result['committed']:
            st['target']=None
            if e['kind']=='wall_activate':st.update(placement=e['placement'],end_reason=None)
            elif e['kind']=='wall_deactivate':st['end_reason']='voluntary deactivation'
            result['state']=deepcopy(st)
        return result

    def direct_wall(self,body,kind,source,target,operation):
        self.refresh_links();b=next(iter(self.barriers.values()));st=self.barrier_states[b['id']];candidate=None
        if st['active']:
            candidate=self.crossing(body,kind,source,target,st['placement'])
            if candidate['crossing']:st['target']=target
        try:result=operation()
        finally:self.barrier_states[b['id']]['target']=None
        receipt=result.get('barrier_interception')
        if receipt and receipt.get('paid'):self.metrics[b['body']]['collimated_contacts']+=1
        result['collimated_wall']=candidate;return result

    def attack(self,e):
        return self.direct_wall(e['body'],'physical',e['weapon'],e['target'],lambda:super(Session,self).attack(e))

    def condition_attack(self,e):
        return self.direct_wall(self.packet(e['source'])['body'],'condition',e['source'],e['target'],lambda:super(Session,self).condition_attack(e))

    def ordnance(self,actor):
        o=self.wall_orders.get((self.round,actor));rows=[]
        if o is not None:
            for i,a in enumerate(o['actions']):
                e=dict(a,kind='wall_'+a['kind'],id='wc_'+digest([o,i]),actor=actor,round=self.round)
                rows.append(dict(event=e,result=self.resolve(e)))
        self.wall_startup_receipts=rows
        return super().ordnance(actor)

    def resolve(self,e):
        kind=e.get('kind','')
        if kind.startswith('projection_') or kind in ('grenade_throw','grenade_draw','launcher_fire','launcher_reload'):
            fail('$.scope','Collimator replaces creature-anchored fields; direct packets only, area/launcher handling remains open')
        if kind not in EVENTS:
            result=super().resolve(e);result['engine']=ENGINE;return result
        check(e,EVENTS[kind],'$.event')
        if e['id'] in self.used or e['round']<self.round or e['actor'] not in self.entities:fail('$.event','unique IDs, monotonic clock and actual actor')
        if e['round']>self.round and self.open:fail('$.event','close actual turns before advancing')
        self.used.add(e['id']);self.round=e['round'];stage=deepcopy(self);result=stage.control_wall(e)
        if result['committed']:self.__dict__.update(stage.__dict__);self.bind_receivers()
        return dict(result,engine=ENGINE)

    def _resolve(self,e):
        result=super()._resolve(e)
        if result['committed'] and e['kind']=='turn_start':result['wall_controls']=deepcopy(self.wall_startup_receipts)
        return result

    def snapshot(self):
        out=super().snapshot()
        if hasattr(self,'collimation_scene'):out['collimation']=dict(placements_sha256=digest(self.collimation_scene['placements']),policy=deepcopy(self.collimation_scene['policy']))
        return out


def trial(template,data,seed,index,max_rounds,trace,pulse):
    bound=copy(template);scenario=data['interception']['projection']['barrier']['launcher']['area']['spatial']['encounter'];bound.rolls=Rolls(seed,index,scenario['teams'])
    return encounter(bound,scenario,seed,index,max_rounds,trace,pulse)


def prepare(plan):
    bounded(plan,PLAN);rows=[];work=0;size=len(canonical(plan).encode())+65536;budget=[LIMITS['construction_steps']]
    for case in plan['cases']:
        data=patch(plan['base'],case['changes']);s=Session(data,budget);spatial=data['interception']['projection']['barrier']['launcher']['area']['spatial'];world=spatial['world']
        if any(o['round']>plan['max_rounds'] for o in data['orders']):fail('$.orders','wall controls within declared study')
        baseline,bw=old_prepare(dict(plan,base=data['interception'],cases=[dict(label=case['label'],changes=[])]))
        volumes=[prod(p[k] for k in ('width','depth','height')) for p in spatial['bodies']];ray=8*(world['width']+world['height']+world['levels']);query=ray+1+sum(volumes)
        paths=sum(min(world['width']*world['height']*world['levels'],ceil(4*(s.receipts[b]['movement']['speed'] if b in s.machines else s.profiles[b]['character_speed_feet'])/5))+1 for b in s.entities)
        base_queries=16*len(s.entities)+len(spatial['encounter']['utilities'])+2*len(s.machines)+len(s.entities)*len(s.machines)
        base_geometry=plan['max_rounds']*(base_queries*(max(volumes)**2*(ray+1)+sum(volumes))+len(s.entities)*world['width']*world['height']*world['levels']*8*max(volumes))+2*sum(volumes)*len(s.entities)+len(s.machines)*(max(volumes)**2*(ray+1)+sum(volumes))
        tiles=max(len(p) for p in s.face_points.values());checks=paths+40*len(s.entities)+4*len(s.machines)+2*len(spatial['encounter']['utilities'])+4
        extra_geometry=plan['max_rounds']*(tiles*checks*query+len(s.cover_features)*(ray+1)*len(s.entities))
        if base_geometry+extra_geometry>LIMITS['geometry_steps']:fail('$.plan','combined combat, continuous full-face wall and cover geometry budget')
        work+=bw+plan['trials']*(extra_geometry+plan['max_rounds']*len(s.entities)*1024)
        receipts=dict(baseline[0]['receipts'],collimated_walls=deepcopy(data['walls']),wall_placements=deepcopy(data['placements']),wall_orders=deepcopy(data['orders']),wall_policy=deepcopy(data['policy']),unsupported=list(UNSUPPORTED))
        size+=len(canonical(receipts).encode())+131072+plan['trials']*128+plan['trace_trials']*(LIMITS['trace_bytes']+len(canonical(s.snapshot()).encode())+plan['max_rounds']*len(s.entities)*2048)
        rows.append(dict(label=case['label'],data=data,template=s,receipts=receipts))
    if len({c['label'] for c in plan['cases']})!=len(plan['cases']) or plan['trials']*len(rows)>LIMITS['encounters']:fail('$.plan','unique cases and bounded encounters')
    if work>plan['max_work'] or size>LIMITS['result_bytes']:fail('$.plan','bounded total wall work and stored results')
    return rows,work
