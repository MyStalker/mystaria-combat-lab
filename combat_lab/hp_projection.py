"""Actual projected links and packet-local cover over frozen self-barrier combat."""
from copy import copy,deepcopy
from math import ceil,prod
from .engine import canonical
from .expressions import fail,validate,Evaluator
from .spatial_schema import check
from .hp_barrier import Session as BarrierSession,prepare as old_prepare,BR,UNSUPPORTED as OLD_GAPS
from .hp_launcher import Session as LauncherSession
from .hp_spatial import F
from .hp_geometry import voxels
from .character_rules import commit_action
from .encounters import encounter
from .encounter_random import Rolls
from .powered_jobs import digest
from .research_jobs import patch
from .hp_projection_schema import ENGINE,MILESTONE,LIMITS,SCENE,PLAN,EVENTS

REFS={'distance_feet','smoke_tiles','target.agility','round'}
UNSUPPORTED=[x.replace('ranged/collimated barriers','hostile/collimated barriers')
    .replace('Geometry, shields, counter-pressure sources and tactical selection remain unsupported',
        'Status-area geometry, conventional shields, counter-pressure sources and tactical selection remain unsupported')
    .replace('No tactical AI, partial-cover geometry or spatial wave placement is inferred.',
        'No tactical AI, anatomical aperture geometry or spatial wave placement is inferred.')
    for x in OLD_GAPS if not x.startswith(('Self-anchored handheld','Direct ordinary/mounted','Start-turn mode'))]+[
    'Handheld projector owners remain independent one-voxel characters; anchors are self, willing same-team characters or allied unoccupied one-voxel machines. Hostile anchoring, other sizes, inert terrain objects and collocated occupied shells reject.',
    'Direct weapon HP only; no status/hybrid/area/grenade/launcher interception, Collimated walls, Hardlight, or conventional-shield interception order.',
    'Cover is an explicitly qualified partial-obstacle overlay on an actual exposed direct ranged ray. Expressions and directional geometry are research policies, not a canonical d20 bonus table or inferred anatomy.',
    'Partial cover overlays retain existing movement. Full solid obstruction still rejects delivery. No pressure, armor, general Agility/initiative, melee or area benefit is inferred.',
    'Closed center Line of Light, transparent-solid transmission, smoke rules, source/target defeat and start-turn timing are explicit test policies. Movement checks every route cell; no implicit reattachment.'
]


def bounded(value,shape):
    if len(canonical(value).encode())>LIMITS['payload_bytes']:fail('$','bounded projection request')
    check(value,shape,'$')


class Session(BarrierSession):
    def __init__(self,data,budget=None):
        bounded(data,SCENE);super().__init__(data['barrier'],budget)
        if data['barrier']['orders']:fail('$.barrier.orders','controls belong in the projection layer only')
        self.projection_scene=deepcopy(data);self.projection_context=None
        self.projection_orders={};self.cover_tiers={t['id']:deepcopy(t) for t in data['cover']['tiers']}
        self.cover_features={f['id']:deepcopy(f) for f in data['cover']['features']}
        if len(self.cover_tiers)!=len(data['cover']['tiers']) or len(self.cover_features)!=len(data['cover']['features']):fail('$.cover','unique tier and feature IDs')
        for t in self.cover_tiers.values():
            validate(t['bonus'],REFS,'$.cover.tiers.bonus')
            if type(t['bonus']) in (int,float,bool):self.cover_value(t,dict(distance_feet=0,smoke_tiles=0,round=0,**{'target.agility':0}),[LIMITS['cover_expression_steps']])
        self.cover_cells={};total=0
        for f in self.cover_features.values():
            cells={tuple(c) for c in f['cells']};total+=len(cells)
            if len(cells)!=len(f['cells']) or f['tier'] not in self.cover_tiers:fail('$.cover.features','distinct actual cells and defined tier')
            if any(not self.board.inside(c) or self.board.solid(c) for c in cells):fail('$.cover.features','partial overlays in open map cells, not full solid obstructions')
            self.cover_cells[f['id']]=cells
        if total>LIMITS['cover_cells']:fail('$.cover.features','bounded total partial-cover cells')
        self.cover_ranged=set()
        for r in data['cover']['ranged']:
            key=(r['body'],r['weapon']);w=self.weapons.get(r['weapon'])
            if key in self.cover_ranged or w is None or w['owner']!=r['body']:fail('$.cover.ranged','unique actual owned qualified ranged weapon')
            self.profile(r['body'],'physical',r['weapon']);self.cover_ranged.add(key)
        for state in self.barrier_states.values():state.update(target=None,end_reason=None)
        for o in data['orders']:
            key=(o['round'],o['body'])
            if key in self.projection_orders:fail('$.orders','one projection script per actual owner turn')
            for a in o['actions']:
                b=self.barrier(a['barrier'],o['body'])
                if a['kind']=='activate':self.anchor(b,a['target'])
            self.projection_orders[key]=deepcopy(o)
        for m in self.metrics.values():m.update(cover_attacks=0,cover_bonus_total=0,projection_link_ends=0)
        self.initial['metrics']=deepcopy(self.metrics)

    def fresh(self):
        s=super().fresh();s.__class__=Session;s.projection_context=None
        for state in s.barrier_states.values():state.update(target=None,end_reason=None)
        return s

    def anchor(self,b,target):
        if target not in self.entities or self.entities[target]['team']!=self.entities[b['body']]['team']:
            fail('$.target','actual self, willing ally or allied object; hostile anchoring is unsupported')
        if any(state['occupant']==target or mid==target and state['occupant'] is not None for mid,state in self.machine_states.items()):
            fail('$.target','independent target; occupied shell/pilot interfaces remain separate')
        p=self.profiles[target]
        if prod(p[k] for k in ('width','depth','height'))!=1:fail('$.target','qualified handheld one-voxel anchor')
        return target

    def projection(self,b,target,positions=None):
        self.anchor(b,target)
        if not self.alive(b['body']) or not self.alive(target):return dict(allowed=False,reason='projector owner or target defeated')
        if b['body']==target:return dict(allowed=True,distance_feet=0,range_feet=30,self_anchor=True)
        p=dict(range_feet=30,smoke_sense=False,ignore_smoke=False)
        result=self.board.delivery(b['body'],target,p,positions or self.positions,self.group(b['body'])|self.group(target),sight_only=True)
        return dict(result,range_feet=30)

    def end_field(self,b,reason):
        state=self.barrier_states[b['id']];state.update(active=False,end_reason=reason)
        self.metrics[b['body']]['projection_link_ends']+=1
        return dict(barrier=b['id'],target=state['target'],reason=reason)

    def refresh_links(self,positions=None):
        ended=[]
        for b in self.barriers.values():
            st=self.barrier_states[b['id']]
            if st['active']:
                link=self.projection(b,st['target'],positions)
                if not link['allowed']:ended.append(self.end_field(b,link['reason']))
        return ended

    def upkeep_barriers(self,actor):
        self.refresh_links();out=super().upkeep_barriers(actor)
        for row in out:
            if not row['transaction']['committed']:self.barrier_states[row['barrier']]['end_reason']='full upkeep unavailable'
        return out

    def control_projection(self,e):
        b=self.barrier(e['barrier'],e['actor']);st=self.barrier_states[b['id']]
        if e['kind']=='projection_activate':
            self.anchor(b,e['target']);link=self.projection(b,e['target'])
            if not link['allowed']:return dict(committed=False,reason='actual projection link unavailable',projection=link)
            if any(s['active'] and s['target']==e['target'] for s in self.barrier_states.values()):
                return dict(committed=False,reason='one technological barrier per actual target')
        inner={k:v for k,v in e.items() if k not in ('target','willing_confirmed')};inner['kind']=e['kind'].replace('projection_','barrier_')
        result=self.control_barrier(inner)
        if result['committed']:
            if e['kind']=='projection_activate':st.update(target=e['target'],end_reason=None)
            elif e['kind']=='projection_deactivate':st['end_reason']='voluntary deactivation'
            result['state']=deepcopy(st)
        return result

    def cover_value(self,tier,context,budget):
        value=Evaluator(context,budget=budget).evaluate(tier['bonus'])
        if type(value) is bool or not 0<=value<=LIMITS['cover_bonus'] or value!=int(value):fail('$.cover.bonus','integer direct-defense modifier from 0 through 20')
        return int(value)

    def cover(self,body,weapon,target,geometry=None):
        w=self.weapons.get(weapon)
        if w is None or w['owner']!=body or target not in self.entities or body==target:fail('$.cover','actual distinct target and owned attack weapon')
        g=geometry or super().geometry(body,'physical',weapon,target)
        out=dict(allowed=g['allowed'],bonus=0,feature=None,tier=None,geometry=deepcopy(g),candidates=[])
        if not g['allowed'] or (body,weapon) not in self.cover_ranged:return out
        a=g['source_cell'];z=g['target_cell'];ray={tuple(c) for c in g['ray']}-voxels(self.profiles[body],self.positions[body])-voxels(self.profiles[target],self.positions[target])
        context=dict(distance_feet=g['distance_feet'],smoke_tiles=g['smoke_tiles'],round=self.round,**{'target.agility':super().interface(target)['stats']['evasive_defense']})
        budget=[LIMITS['cover_expression_steps']]
        for f in sorted(self.cover_features.values(),key=lambda f:f['id']):
            self.board.tick(1+len(ray))
            if f['incoming_sign'] and (z[f['axis']]-a[f['axis']])*f['incoming_sign']<=0:continue
            if not ray&self.cover_cells[f['id']]:continue
            bonus=self.cover_value(self.cover_tiers[f['tier']],context,budget)
            out['candidates'].append(dict(feature=f['id'],tier=f['tier'],bonus=bonus))
            if bonus>out['bonus']:out.update(bonus=bonus,feature=f['id'],tier=f['tier'])
        return out

    def interface(self,body,w=None):
        out=super().interface(body,w);ctx=getattr(self,'projection_context',None)
        if ctx is not None and body==ctx['target']:out['stats']['evasive_defense']+=ctx['cover']['bonus']
        return out

    def geometry(self,body,kind,source,target,sight_only=False):
        ctx=getattr(self,'projection_context',None)
        if ctx is not None and (body,kind,source,target,sight_only)==(ctx['body'],'physical',ctx['weapon'],ctx['target'],False):return deepcopy(ctx['cover']['geometry'])
        return super().geometry(body,kind,source,target,sight_only)

    def move(self,e,preview=None):
        before=dict(self.positions);result=super().move(e,preview)
        if result['committed']:
            ended=[];group=self.group(e['body'])
            for point in result['movement']['path'][1:]:
                positions=dict(before);positions.update({b:tuple(point) for b in group});ended+=self.refresh_links(positions)
            result['projection_ends']=ended
        return result

    def attack(self,e):
        if e['anchor'] is not None:fail('$.scope','structural Anchor/barrier interaction is unsupported')
        self.refresh_links();b=next((b for b in self.barriers.values() if self.barrier_states[b['id']]['active'] and self.barrier_states[b['id']]['target']==e['target']),None)
        w=self.weapons.get(e['weapon']);receipt=None;context=None
        if b is not None and w is not None and w['owner']==e['body'] and e['body']!=e['target'] and self.alive(e['body']) and self.alive(e['target']):
            mode=self.barrier_states[b['id']]['mode']
            if w['damage_type']==('physical' if mode=='kinetic' else 'energy'):
                source=self.interface(e['body'],w);receiver=self.interface(e['target']);pid=w['profile'] if e['body'] in self.characters else w['id']
                p=next(p for p in source['profiles'] if p['id']==pid)
                action=dict(id=e['id'],turn=self.round,actor=e['body'],target=e['target'],profile=pid,permission=p['permission_ids'][0],effect='damage',actions=e['actions'],
                    geometry_confirmed=e['access_confirmed'],mana_source='external' if w['mp'] else 'none',mana_investment=w['mp'],full_channel_limit=0,minimum_one_mp_eligible=False,
                    roll=e['roll'],confirmation=e['confirmation'])
                check_result,_=commit_action(action,source,receiver,self.budget(e['actor']))
                if check_result['commitment_legal'] and check_result['hit']:
                    tx=self.pay_barrier(b,e['id']+'_intercept');raw=F(check_result['raw_damage']);rating=F(BR[self.components[b['component']]['quality']])
                    receipt=dict(barrier=b['id'],target=e['target'],eligible=True,paid=tx['committed'],transaction=tx,raw_before=float(raw),raw_after=float(max(F(0),raw-rating)) if tx['committed'] else float(raw))
                    if tx['committed']:
                        context=dict(body=e['body'],weapon=w['id'],raw_after=receipt['raw_after'])
                        self.metrics[b['body']]['barrier_intercepts']+=1;self.metrics[b['body']]['barrier_raw_prevented']+=float(min(raw,rating))
        self.barrier_raw_context=context
        try:result=LauncherSession.attack(self,e)
        finally:self.barrier_raw_context=None
        if not result['committed'] and receipt is not None:receipt=dict(eligible=False,paid=False,reason='attack did not commit; candidate interception rolled back')
        result['barrier_interception']=receipt
        return result

    def resolve(self,e):
        if e.get('kind','').startswith('barrier_'):fail('$.event','explicit projection controls and target required')
        if e.get('kind') not in EVENTS:
            result=super().resolve(e);result['engine']=ENGINE;return result
        check(e,EVENTS[e['kind']],'$.event')
        if e['id'] in self.used or e['round']<self.round or e['actor'] not in self.entities:fail('$.event','unique IDs, monotonic clock and actual actor')
        if e['round']>self.round and self.open:fail('$.event','close real turns before advancing')
        self.used.add(e['id']);self.round=e['round'];stage=deepcopy(self);result=stage.control_projection(e)
        if result['committed']:self.__dict__.update(stage.__dict__)
        return dict(result,engine=ENGINE)

    def _resolve(self,e):
        self.refresh_links();cover=None
        if e['kind']=='attack':
            cover=self.cover(e['body'],e['weapon'],e['target']);self.projection_context=dict(body=e['body'],weapon=e['weapon'],target=e['target'],cover=cover)
        try:result=super()._resolve(e)
        finally:self.projection_context=None
        if result['committed']:
            if cover is not None:
                result['cover']=cover
                if cover['bonus']:self.metrics[e['target']]['cover_attacks']+=1;self.metrics[e['target']]['cover_bonus_total']+=cover['bonus']
            result['projection_ends']=result.get('projection_ends',[])+self.refresh_links()
            if e['kind']=='turn_start':
                o=self.projection_orders.get((self.round,e['actor']))
                if o is not None:result['projection_controls']=[dict(event=a,result=self.resolve(dict(a,kind='projection_'+a['kind'],id='pc_'+digest([o,i]),actor=e['actor'],round=self.round))) for i,a in enumerate(o['actions'])]
        return result

    def snapshot(self):
        out=super().snapshot()
        if hasattr(self,'projection_scene'):out['projection']=dict(cover_sha256=digest(self.projection_scene['cover']),policy=deepcopy(self.projection_scene['policy']))
        return out


def trial(template,data,seed,index,max_rounds,trace,pulse):
    bound=copy(template);scenario=data['barrier']['launcher']['area']['spatial']['encounter'];bound.rolls=Rolls(seed,index,scenario['teams'])
    return encounter(bound,scenario,seed,index,max_rounds,trace,pulse)


def prepare(plan):
    bounded(plan,PLAN);rows=[];work=0;size=len(canonical(plan).encode())+65536;budget=[LIMITS['construction_steps']]
    if plan['trials']%2 or len({c['label'] for c in plan['cases']})!=len(plan['cases']):fail('$.plan','even paired trials and unique cases')
    if plan['trials']*len(plan['cases'])>LIMITS['encounters']:fail('$.plan','bounded total encounters')
    for case in plan['cases']:
        data=patch(plan['base'],case['changes']);s=Session(data,budget);spatial=data['barrier']['launcher']['area']['spatial'];world=spatial['world']
        if any(o['round']>plan['max_rounds'] for o in data['orders']):fail('$.orders','projection controls within declared study')
        baseline,bw=old_prepare(dict(plan,base=data['barrier'],cases=[dict(label=case['label'],changes=[])]))
        volumes=[prod(p[k] for k in ('width','depth','height')) for p in spatial['bodies']];ray=8*(world['width']+world['height']+world['levels']);query=ray+1+sum(volumes)
        paths=sum(min(world['width']*world['height']*world['levels'],ceil(4*(s.receipts[b]['movement']['speed'] if b in s.machines else s.profiles[b]['character_speed_feet'])/5))+1 for b in s.entities)
        cover_geometry=len(s.cover_features)*(ray+1)*len(s.entities)
        extra_geometry=plan['max_rounds']*(len(s.barriers)*(paths+32*len(s.entities)+4*len(s.machines))*query+cover_geometry)
        base_queries=16*len(s.entities)+len(spatial['encounter']['utilities'])+2*len(s.machines)+len(s.entities)*len(s.machines)
        base_geometry=plan['max_rounds']*(base_queries*(max(volumes)**2*(ray+1)+sum(volumes))+len(s.entities)*world['width']*world['height']*world['levels']*8*max(volumes))+2*sum(volumes)*len(s.entities)+len(s.machines)*(max(volumes)**2*(ray+1)+sum(volumes))
        if base_geometry+extra_geometry>LIMITS['geometry_steps']:fail('$.plan','combined base, continuous projection and cover geometry budget')
        extra=extra_geometry+plan['max_rounds']*len(s.entities)*(LIMITS['cover_expression_steps']+1024)
        work+=bw+plan['trials']*extra
        receipts=dict(baseline[0]['receipts'],projection_policy=deepcopy(data['policy']),cover=deepcopy(data['cover']),projection_orders=deepcopy(data['orders']),unsupported=list(UNSUPPORTED))
        size+=len(canonical(receipts).encode())+131072+plan['trials']*128+plan['trace_trials']*(LIMITS['trace_bytes']+len(canonical(s.snapshot()).encode())+plan['max_rounds']*len(s.entities)*1024)
        rows.append(dict(label=case['label'],data=data,template=s,receipts=receipts))
    if work>plan['max_work'] or size>LIMITS['result_bytes']:fail('$.plan','bounded projection work and stored results')
    return rows,work
