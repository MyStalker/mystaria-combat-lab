"""Real hostile Reflex commitment and one-field incoming/outgoing packets."""
from copy import copy,deepcopy
from math import ceil,prod
from .engine import canonical
from .expressions import fail
from .spatial_schema import check
from .hp_interception import Session as InterceptionSession,prepare as old_prepare,UNSUPPORTED as OLD_GAPS
from .hp_projection import Session as ProjectionSession
from .hp_geometry import voxels
from .character_rules import commit_action
from .encounters import encounter
from .encounter_random import Rolls
from .powered_jobs import digest
from .research_jobs import patch
from .hp_hostile_schema import ENGINE,MILESTONE,LIMITS,SCENE,PLAN,EVENTS

UNSUPPORTED=[x for x in OLD_GAPS if not x.startswith(('Qualified direct','One-voxel','Status BR'))]+[
    'One dedicated handheld projector only. Willing same-team self/ally/unoccupied one-voxel machine, or contested opposing independent biological one-voxel body. No occupied/hostile-machine anchors, multiple fields, Collimator, Hardlight or physical shield order.',
    'Qualified direct weapon HP and Freeze/pure Binding/Sonic/ordinary Burning only. Area/grenade/launcher and internal packets reject. Remote weapons outside the anchored body are not automatically suppressed.',
    'Operator Attack basis, universal Quick/smoke DC, raw disadvantaged Reflex extremes and resisted-attempt fuel are explicit tests. Full upkeep must be available, but the resisted attempt spends only one action/offensive commitment; final resisted fuel treatment remains open.',
    'No grapple, movement restriction, personal mana shaping, new spell/weapon permission, extra attack, retroactive status removal or tactical knowledge is granted.'
]


def bounded(value,shape):
    if len(canonical(value).encode())>LIMITS['payload_bytes']:fail('$','bounded contested projector request')
    check(value,shape,'$')


class Session(InterceptionSession):
    def __init__(self,data,budget=None):
        bounded(data,SCENE);inner=data['interception'];p=inner['projection'];l=p['barrier']['launcher']
        if p['orders'] or p['barrier']['orders'] or l['orders'] or l['area']['orders']:fail('$.scope','anchor-layer controls and direct packets only; old controls/areas unsupported')
        super().__init__(inner,budget)
        self.hostile_scene=deepcopy(data);self.anchor_operators={o['barrier']:deepcopy(o) for o in data['operators']}
        if len(self.barriers)!=1 or set(self.anchor_operators)!=set(self.barriers):fail('$.operators','one actual projector and one explicit operator Attack basis')
        for b in self.barriers.values():
            equipped={cid for x in self.scene['loadouts'] if x['actor']==b['body'] and x['equipment']==b['equipment'] for aid in x['assemblies'] for cid in self.assemblies[aid]['component_ids']}
            if any(self.components[c]['classification']=='collimator' for c in equipped):fail('$.scope','actual equipped Collimator replaces creature-anchor operation')
            self.barrier_states[b['id']].update(bound_target=None,anchor_kind=None)
        self.anchor_orders={};self.anchor_startup_receipts=[]
        for o in data['orders']:
            key=(o['round'],o['body'])
            if key in self.anchor_orders:fail('$.orders','one anchor script per owner turn')
            for a in o['actions']:
                b=self.barrier(a['barrier'],o['body'])
                if a['kind'] in ('activate','hostile'):self.anchor_target(b,a['target'],a['kind']=='hostile')
            self.anchor_orders[key]=deepcopy(o)
        for m in self.metrics.values():m.update(hostile_attempts=0,hostile_anchors=0,hostile_resists=0,hostile_outgoing_intercepts=0,hostile_incoming_intercepts=0)
        self.initial['metrics']=deepcopy(self.metrics)

    def anchor(self,b,target):
        if target not in self.entities:fail('$.target','actual independent anchor body')
        if any(st['occupant']==target or mid==target and st['occupant'] is not None for mid,st in self.machine_states.items()):fail('$.target','independent target; occupied shell/pilot anchors unsupported')
        if prod(self.profiles[target][k] for k in ('width','depth','height'))!=1:fail('$.target','qualified handheld one-voxel anchor')
        return target

    def anchor_target(self,b,target,hostile):
        self.anchor(b,target);same=self.entities[target]['team']==self.entities[b['body']]['team']
        if hostile:
            if same or target not in self.characters:fail('$.target','opposing independent biological body for hostile Reflex anchoring')
        elif not same:fail('$.target','same-team willing target; opposing targets require the actual hostile contest')
        return target

    def fresh(self):
        s=super().fresh();s.__class__=Session;s.anchor_startup_receipts=[]
        for st in s.barrier_states.values():st.update(bound_target=None,anchor_kind=None)
        return s

    def projection(self,b,target,positions=None):
        st=self.barrier_states[b['id']];actual=st['bound_target'] if st['active'] else target
        return ProjectionSession.projection(self,b,actual,positions)

    def end_field(self,b,reason):
        result=super().end_field(b,reason);result['target']=self.barrier_states[b['id']]['bound_target'];return result

    def preview_field(self,bid):
        out=self.preview_barrier(bid);out.update(scope='single willing incoming or contested hostile incoming/outgoing direct packets',operator=deepcopy(self.anchor_operators[bid]));return out

    def hostile_check(self,bid,target,rolls,identifier='hostile_preview'):
        b=self.barrier(bid);self.anchor_target(b,target,True);link=ProjectionSession.projection(self,b,target)
        actor=b['body'];source=self.interface(actor);receiver=self.interface(target);basis=self.anchor_operators[bid]['attack_basis'];pid='projector_anchor'
        while any(x['id']==pid for x in source['profiles']+source['configuration']['build']['permissions']):pid+='x'
        source['configuration']['build']['permissions'].append(dict(id=pid,kind='tool',effects=['damage']))
        source['profiles'].append(dict(id=pid,kind='technological',permission_ids=[pid],accuracy_basis=basis,accuracy_bonus=link.get('accuracy_modifier',0),raw_damage=0))
        action=dict(id=identifier,turn=self.round,actor=actor,target=target,profile=pid,permission=pid,effect='damage',actions=1,
            geometry_confirmed=link['allowed'],mana_source='none',mana_investment=0,full_channel_limit=0,minimum_one_mp_eligible=False)
        legality,after=commit_action(action,source,receiver,self.budget(actor));modifier=receiver['stats']['reflex'];dc=10+legality['attack_bonus'];roll=min(rolls)
        result=dict(projection=link,check=legality,reflex_rolls=list(rolls),selected_roll=roll,reflex_modifier=modifier,save_total=roll+modifier,dc=dc,
            saved=roll+modifier>=dc,budget_after=deepcopy(after),numeric_preview_only=True)
        return result

    def control_anchor(self,e):
        b=self.barrier(e['barrier'],e['actor']);st=self.barrier_states[b['id']];actor=b['body'];kind=e['kind']
        if kind!='anchor_hostile':
            if kind=='anchor_activate':self.anchor_target(b,e['target'],False)
            inner=dict(e,kind=kind.replace('anchor_','projection_'));result=ProjectionSession.control_projection(self,inner)
            if result['committed']:
                if kind=='anchor_activate':st.update(bound_target=e['target'],anchor_kind='willing')
                result['state']=deepcopy(st)
            return result
        self.anchor_target(b,e['target'],True)
        if actor not in self.open:fail('$.event','actual open projector operator turn')
        if st['active']:return dict(committed=False,reason='deactivate the current field before targeting another body')
        effects=self.effects(actor)
        if not self.alive(actor) or effects['stunned'] or effects['incapacitated'] or self.sleep[actor]['severity']==2:return dict(committed=False,reason='operator unable to control projector')
        blocked=self.requirement_block(('barrier',b['id']),actor,actor)
        if blocked or effects['binding_part']=='eyes':return dict(committed=False,reason=blocked or 'hostile selection requires actual visual access; guessed tiles unsupported')
        preview=self.hostile_check(b['id'],e['target'],e['reflex_rolls'],e['id'])
        if not preview['check']['commitment_legal']:return dict(committed=False,reason='; '.join(preview['check']['rejected_reasons']),hostile_check=preview)
        # Pay on isolated copies to verify the complete first upkeep. Commit
        # these exact resource/metric objects only if the save fails. A resisted
        # attempt spends its shared offensive budget, without generating refunds/Hex.
        probe=copy(self);probe.network=deepcopy(self.network);probe.metrics=deepcopy(self.metrics)
        tx=probe.pay_barrier(b,'hu_'+digest([e['id'],b['id']]))
        if not tx['committed']:return dict(committed=False,reason='full first upkeep unavailable for hostile attempt',transaction=tx)
        self.budgets[(self.round,actor)]=preview['budget_after']
        if not preview['saved']:
            self.network=probe.network;self.metrics=probe.metrics
            st.update(active=True,mode=e['mode'],target=e['target'],bound_target=e['target'],anchor_kind='hostile',paid_round=self.round,end_reason=None)
            self.metrics[actor]['barrier_upkeeps']+=1;self.metrics[actor]['hostile_anchors']+=1;self.metrics[actor]['hits']+=1
        else:self.metrics[actor]['hostile_resists']+=1
        self.metrics[actor]['attempts']+=1;self.metrics[actor]['hostile_attempts']+=1
        preview['numeric_preview_only']=False
        return dict(committed=True,anchored=not preview['saved'],hostile_check=preview,barrier=b['id'],state=deepcopy(st),
            transaction=tx if not preview['saved'] else None,budget_after=deepcopy(self.budget(actor)))

    def direct_field(self,body,target,operation):
        self.refresh_links();b=next(iter(self.barriers.values()));st=self.barrier_states[b['id']];bound=st['bound_target'];direction=None
        if st['active'] and body!=target:
            if target==bound:direction='incoming'
            elif st['anchor_kind']=='hostile' and body==bound:direction='outgoing'
        st['target']=target if direction else None
        try:result=operation()
        finally:self.barrier_states[b['id']]['target']=self.barrier_states[b['id']]['bound_target']
        receipt=result.get('barrier_interception')
        if receipt and receipt.get('paid') and st['anchor_kind']=='hostile':self.metrics[b['body']]['hostile_'+direction+'_intercepts']+=1
        result['anchor_crossing']=dict(direction=direction,anchor_target=bound,anchor_kind=st['anchor_kind']);return result

    def attack(self,e):return self.direct_field(e['body'],e['target'],lambda:super(Session,self).attack(e))

    def condition_attack(self,e):return self.direct_field(self.packet(e['source'])['body'],e['target'],lambda:super(Session,self).condition_attack(e))

    def ordnance(self,actor):
        o=self.anchor_orders.get((self.round,actor));rows=[]
        if o is not None:
            for i,a in enumerate(o['actions']):
                e=dict(a,kind='anchor_'+a['kind'],id='hc_'+digest([o,i]),actor=actor,round=self.round)
                if a['kind']=='hostile':
                    if self.rolls is None:fail('$.orders','actual seeded hostile Reflex sampler required')
                    target=a['target'];e['reflex_rolls']=[self.rolls.d20(self.round,target,self.entities[target]['team'],'hostile_anchor_reflex',digest([o,i,n])) for n in (0,1)]
                rows.append(dict(event=e,result=self.resolve(e)))
        self.anchor_startup_receipts=rows;return super().ordnance(actor)

    def resolve(self,e):
        kind=e.get('kind','')
        if kind.startswith(('projection_','wall_')) or kind in ('grenade_draw','grenade_throw','launcher_fire','launcher_reload'):
            fail('$.scope','single creature-anchor direct packets only; area and Collimator controls unsupported')
        if kind not in EVENTS:
            result=super().resolve(e);result['engine']=ENGINE;return result
        check(e,EVENTS[kind],'$.event')
        if e['id'] in self.used or e['round']<self.round or e['actor'] not in self.entities:fail('$.event','unique IDs, monotonic clock and actual actor')
        if e['round']>self.round and self.open:fail('$.event','close actual turns before advancing')
        self.used.add(e['id']);self.round=e['round'];stage=deepcopy(self);result=stage.control_anchor(e)
        if result['committed']:self.__dict__.update(stage.__dict__);self.bind_receivers()
        return dict(result,engine=ENGINE)

    def _resolve(self,e):
        result=super()._resolve(e)
        if result['committed'] and e['kind']=='turn_start':result['anchor_controls']=deepcopy(self.anchor_startup_receipts)
        return result

    def snapshot(self):
        out=super().snapshot()
        if hasattr(self,'hostile_scene'):out['hostile_anchor']=dict(operators_sha256=digest(self.hostile_scene['operators']),policy=deepcopy(self.hostile_scene['policy']))
        return out


def trial(template,data,seed,index,max_rounds,trace,pulse):
    bound=copy(template);scenario=data['interception']['projection']['barrier']['launcher']['area']['spatial']['encounter'];bound.rolls=Rolls(seed,index,scenario['teams'])
    return encounter(bound,scenario,seed,index,max_rounds,trace,pulse)


def prepare(plan):
    bounded(plan,PLAN);rows=[];work=0;size=len(canonical(plan).encode())+65536;budget=[LIMITS['construction_steps']]
    for case in plan['cases']:
        data=patch(plan['base'],case['changes']);s=Session(data,budget)
        if any(o['round']>plan['max_rounds'] for o in data['orders']):fail('$.orders','anchor controls within declared study')
        baseline,bw=old_prepare(dict(plan,base=data['interception'],cases=[dict(label=case['label'],changes=[])]))
        spatial=data['interception']['projection']['barrier']['launcher']['area']['spatial'];world=spatial['world']
        volumes=[prod(p[k] for k in ('width','depth','height')) for p in spatial['bodies']];ray=8*(world['width']+world['height']+world['levels']);query=ray+1+sum(volumes)
        paths=sum(min(world['width']*world['height']*world['levels'],ceil(4*(s.receipts[b]['movement']['speed'] if b in s.machines else s.profiles[b]['character_speed_feet'])/5))+1 for b in s.entities)
        base_queries=16*len(s.entities)+len(spatial['encounter']['utilities'])+2*len(s.machines)+len(s.entities)*len(s.machines)
        base_geometry=plan['max_rounds']*(base_queries*(max(volumes)**2*(ray+1)+sum(volumes))+len(s.entities)*world['width']*world['height']*world['levels']*8*max(volumes))+2*sum(volumes)*len(s.entities)+len(s.machines)*(max(volumes)**2*(ray+1)+sum(volumes))
        extra_geometry=plan['max_rounds']*((paths+40*len(s.entities)+4*len(s.machines)+2*len(spatial['encounter']['utilities'])+4)*query+len(s.cover_features)*(ray+1)*len(s.entities))
        if base_geometry+extra_geometry>LIMITS['geometry_steps']:fail('$.plan','combined combat, stable hostile links, contests and cover geometry budget')
        work+=bw+plan['trials']*(extra_geometry+plan['max_rounds']*len(s.entities)*4096+sum(len(o['actions']) for o in data['orders'])*8192)
        receipts=dict(baseline[0]['receipts'],anchor_operators=deepcopy(data['operators']),anchor_orders=deepcopy(data['orders']),hostile_policy=deepcopy(data['policy']),unsupported=list(UNSUPPORTED))
        size+=len(canonical(receipts).encode())+131072+plan['trials']*128+plan['trace_trials']*(LIMITS['trace_bytes']+len(canonical(s.snapshot()).encode())+plan['max_rounds']*len(s.entities)*2048)
        rows.append(dict(label=case['label'],data=data,template=s,receipts=receipts))
    if len({c['label'] for c in plan['cases']})!=len(plan['cases']) or plan['trials']*len(rows)>LIMITS['encounters']:fail('$.plan','unique cases and bounded encounters')
    if work>plan['max_work'] or size>LIMITS['result_bytes']:fail('$.plan','bounded total hostile-anchor work and results')
    return rows,work
