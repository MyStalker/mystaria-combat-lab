"""Typed incoming packets, conserved real fuel and common body/status resolution."""
from copy import copy,deepcopy
from math import ceil,floor,prod
from .engine import canonical
from .expressions import fail
from .spatial_schema import check
from .hp_projection import Session as ProjectionSession,prepare as projection_prepare
from .hp_launcher import Session as LauncherSession,prepare as launcher_prepare,MODELS
from .hp_spatial import F
from .hp_geometry import voxels
from .shared_status import SharedStatuses
from .shared_burning_schema import EVENT
from .hp_spatial_schema import MOVE
from .hp_area_schema import DRAW,THROW
from .hp_launcher_schema import RELOAD,FIRE
from .hp_projection_schema import EVENTS as CONTROLS
from .character_rules import commit_action
from .encounters import encounter
from .encounter_random import Rolls
from .powered_jobs import digest
from .research_jobs import patch
from .hp_barrier import BR
from .hp_interception_schema import ENGINE,MILESTONE,LIMITS,SCENE,PLAN

UNSUPPORTED=[
    'Qualified direct Freeze/Binding/Sonic/ordinary Burning and physical grenade/launcher bursts only. Sleep, psychic/internal effects, other status families, spell areas, status grenades, Sweep/automatic distributions and Rupture areas remain unsupported.',
    'One-voxel self/willing ally/allied unoccupied machine anchors and dedicated handheld hardware only. Hostile/outgoing suppression, other sizes, Collimated walls, Hardlight and physical shield ordering remain unsupported.',
    'Status BR after native delivery/critical multipliers, pre-damage status basis, snapshot blast fields, burst-center crossing and frozen half-damage miss pass-through are explicit tests, not final area/save or critical-order canon.',
    'Actual source, learned permission, medium, fuel, discharge, equipment, susceptibility and geometry must qualify. No new source, personal shaping, counter, maneuver, free attack or supply is granted.',
    'Programmable cover applies only to explicitly qualified direct ranged weapons/status sources and their hit/confirmation checks. No inferred area/save, armor, Pressure or permanent Agility bonus.',
    'Existing Binding source exclusivity, occupied-copy routing, sonic susceptibility and ongoing body clocks remain; no retroactive removal of status, emergency Break, medical/chronic Hex or new escape procedure.',
    'Hardware recipe/Weight/anatomy qualification, mixed-consumer field supplies, finer exposure/collision/structural geometry, spatial waves and tactical reasoning remain incomplete.',
    'All numerical source outputs, cover coefficients, geometry and control/Hex/clock policies retain explicit provenance. No full Orbcraft balance or installed-runtime certification.'
]


def bounded(value,shape):
    if len(canonical(value).encode())>LIMITS['payload_bytes']:fail('$','bounded interception request')
    check(value,shape,'$')


def hardware_view(projection):
    """Validate the unchanged projector/cover manifest separately from full delivery."""
    p=deepcopy(projection);launcher=p['barrier']['launcher'];area=launcher['area'];scenario=area['spatial']['encounter']
    launcher['launchers']=[];launcher['orders']=[];area['grenades']=[];area['orders']=[]
    scenario['utilities']=[]
    scenario['strategies']=[dict(kind='hold',body=s['body'],actor=s['actor']) if s['kind']=='condition' else s for s in scenario['strategies']]
    return p


class Receiver(SharedStatuses):
    def add(self,name,amount,basis,round_number,part=None):
        ctx=self.session.interception_context;before=F(amount);after=before
        if ctx is not None and ctx['target']==self.body and ctx['status']==name and ctx['paid'] and ctx['status_eligible']:
            after=max(F(0),before-ctx['br']);ctx['applications'].append(dict(body=self.body,status=name,before=float(before),after=float(after)))
            self.session.metrics[ctx['owner']]['barrier_buildup_reduced']+=float(before-after)
        result=super().add(name,after,basis,round_number,part)
        # The frozen Binding resolver stores a source key after add(). A fully
        # blocked packet must neither create nor refresh a Binding window.
        if ctx is not None and ctx['target']==self.body and name=='binding' and not after and before:
            ctx['binding_restore']=deepcopy(self.entries.get(name))
            if name not in self.entries:self.entries[name]=dict(buildup=0,severity=0,refreshed=round_number,part=None,next_tick=None)
        return result


class Session(ProjectionSession):
    def __init__(self,data,budget=None):
        bounded(data,SCENE);p=data['projection'];actual=LauncherSession(p['barrier']['launcher'],budget)
        super().__init__(hardware_view(p),budget)
        if canonical(actual.scene)!=canonical(self.scene) or actual.profiles!=self.profiles:fail('$.manifest','identical fully validated hardware/body inventory')
        # Both complete constructors have validated the same body/resource
        # manifest. Restore the fully qualified encounter and delivery state.
        self.__dict__.update(actual.__dict__);self.projection_scene=deepcopy(p);self.barrier_scene=deepcopy(p['barrier'])
        self.interception_scene=deepcopy(data);self.interception_context=None;self.status_cover_context=None
        for b in self.barriers.values():self.requirements[('barrier',b['id'])]=dict(body_parts=['arm'],operator_parts=[],speech=False,sight=False)
        field_parts={b[k] for b in self.barriers.values() for k in ('component','mount','codex','hex_cell','filter')}
        if any(field_parts&{l['component'],l['mount']} for l in self.launchers.values()):fail('$.manifest','distinct actual functional hardware/mounts for projector and launcher')
        self.packets={r['source']:deepcopy(r) for r in data['packets']}
        if len(self.packets)!=len(data['packets']):fail('$.packets','unique actual source bindings')
        for r in self.packets.values():
            s=self.condition_sources.get(r['source'])
            if s is None or s['status'] not in ('freeze','binding','sonic','burning'):fail('$.packets','actual supported qualified condition source')
            expected='energy' if s['status'] in ('freeze','burning') else 'physical'
            if r['status_type']!=expected:fail('$.packets','qualified physical threads/Sonic or energy Freeze/ordinary fire buildup')
        scenario=p['barrier']['launcher']['area']['spatial']['encounter']
        for st in scenario['strategies']:
            if st['kind']=='condition' and st['source'] not in self.packets:fail('$.strategies','explicit eligible crossing packet for every condition strategy; Sleep/internal effects excluded')
        for m in self.metrics.values():m.update(barrier_upkeeps=0,barrier_intercepts=0,barrier_raw_prevented=0,barrier_mp_spent=0,
            cover_attacks=0,cover_bonus_total=0,projection_link_ends=0,barrier_condition_intercepts=0,barrier_area_intercepts=0,barrier_buildup_reduced=0)
        self.initial['metrics']=deepcopy(self.metrics);self.bind_receivers()

    def bind_receivers(self):
        for body,state in self.conditions.items():state.__class__=Receiver;state.session=self;state.body=body

    def fresh(self):
        s=super().fresh();s.__class__=Session;s.interception_context=None;s.status_cover_context=None;s.bind_receivers();return s

    def field_at(self,target):
        return next((b for b in self.barriers.values() if self.barrier_states[b['id']]['active'] and self.barrier_states[b['id']]['target']==target),None)

    def packet(self,identifier):
        r=self.packets.get(identifier)
        if r is None:fail('$.source','explicit qualified crossing source; Sleep/internal effects and unbound packets unsupported')
        s=self.condition_sources[identifier];mounted=s['kind']=='mounted';w=self.weapons[s['weapon']] if mounted else None
        damage_type=None if s['delivery']=='pure' else ('energy' if s['status']=='burning' else w['damage_type'] if mounted else s['damage_type'])
        return dict(binding=r,source=s,mounted=mounted,body=s['body'] if mounted else s['actor'],weapon=w,damage_type=damage_type)

    def preview_packet(self,identifier):
        p=self.packet(identifier)
        return dict(source=identifier,status=p['source']['status'],delivery=p['source']['delivery'],body=p['body'],damage_type=p['damage_type'],
            status_type=p['binding']['status_type'],cover_eligible=p['binding']['cover_eligible'],crossing_qualified=True)

    def status_cover(self,identifier,target):
        p=self.packet(identifier);g=super().geometry(p['body'],'condition',identifier,target)
        out=dict(allowed=g['allowed'],bonus=0,feature=None,tier=None,geometry=deepcopy(g),candidates=[])
        if not g['allowed'] or not p['binding']['cover_eligible']:return out
        a=g['source_cell'];z=g['target_cell'];ray={tuple(c) for c in g['ray']}-voxels(self.profiles[p['body']],self.positions[p['body']])-voxels(self.profiles[target],self.positions[target])
        context=dict(distance_feet=g['distance_feet'],smoke_tiles=g['smoke_tiles'],round=self.round,**{'target.agility':super().interface(target)['stats']['evasive_defense']})
        budget=[LIMITS['cover_expression_steps']]
        for f in sorted(self.cover_features.values(),key=lambda f:f['id']):
            self.board.tick(1+len(ray))
            if f['incoming_sign'] and (z[f['axis']]-a[f['axis']])*f['incoming_sign']<=0 or not ray&self.cover_cells[f['id']]:continue
            bonus=self.cover_value(self.cover_tiers[f['tier']],context,budget);out['candidates'].append(dict(feature=f['id'],tier=f['tier'],bonus=bonus))
            if bonus>out['bonus']:out.update(bonus=bonus,feature=f['id'],tier=f['tier'])
        return out

    def geometry(self,body,kind,source,target,sight_only=False):
        ctx=getattr(self,'status_cover_context',None)
        if ctx is not None and (body,kind,source,target,sight_only)==(ctx['body'],'condition',ctx['source'],ctx['target'],False):return deepcopy(ctx['cover']['geometry'])
        return super().geometry(body,kind,source,target,sight_only)

    def interface(self,body,w=None):
        out=super().interface(body,w);ctx=getattr(self,'status_cover_context',None)
        if ctx is not None and body==ctx['target']:out['stats']['evasive_defense']+=ctx['cover']['bonus']
        return out

    def damage(self,target,amount,critical,rolls,structural=False,recheck=True):
        ctx=getattr(self,'interception_context',None)
        if ctx is not None and target==ctx['target'] and ctx['paid'] and ctx['damage_eligible'] and not ctx['damage_used'] and not structural:
            baseline=max(0,floor(ctx['raw']-ctx['mitigation']))*ctx['critical_factor']
            if F(amount)!=F(baseline):fail('$.packet','unchanged native immediate hybrid damage packet')
            amount=max(0,floor(max(F(0),ctx['raw']-ctx['br'])-ctx['mitigation']))*ctx['critical_factor'];ctx['damage_used']=True
        return super().damage(target,amount,critical,rolls,structural,recheck)

    def condition_attack(self,e):
        p=self.packet(e['source']);s=p['source'];body=p['body'];target=e['target'];w=p['weapon'];b=self.field_at(target);receipt=None
        source=self.interface(body,w);receiver=self.interface(target);pid=w['id'] if p['mounted'] else s['profile'];profile=next(x for x in source['profiles'] if x['id']==pid)
        cost=w['mp'] if p['mounted'] else s['cost'];frayed=not p['mounted'] and s['fuel']=='frayed_stitches'
        action=dict(id=e['id'],turn=self.round,actor=body,target=target,profile=pid,permission='hardware' if p['mounted'] else s['permission'],effect='damage',actions=e['actions'],
            geometry_confirmed=e['access_confirmed'],mana_source='external' if p['mounted'] or frayed else 'personal',mana_investment=cost,
            full_channel_limit=0 if p['mounted'] else floor(F(self.characters[body]['attributes']['effective']['int'])*F(self.policy['channel_per_int'])),
            minimum_one_mp_eligible=False,roll=e['roll'],confirmation=e['confirmation'])
        checked,_=commit_action(action,source,receiver,self.budget(e['actor']));ctx=None
        if b is not None and checked['commitment_legal'] and checked['hit']:
            typ='physical' if self.barrier_states[b['id']]['mode']=='kinetic' else 'energy'
            dmg=p['damage_type']==typ;status=p['binding']['status_type']==typ
            if dmg or status:
                tx=self.pay_barrier(b,'ci_'+digest([e['id'],e['source'],target]));rating=F(BR[self.components[b['component']]['quality']]);raw=F(checked['raw_damage'])
                ap=w['ap'] if p['mounted'] else profile['fixed_ap'];mit=max(F(0),F(receiver['stats']['armor'])-F(ap)) if p['damage_type']=='physical' else F(receiver['stats']['energy_resistance'])
                ctx=dict(target=target,status=s['status'],owner=b['body'],paid=tx['committed'],br=rating,raw=raw,mitigation=mit,critical_factor=2 if checked['critical_confirmed'] else 1,
                    damage_eligible=dmg,status_eligible=status,damage_used=False,applications=[])
                receipt=dict(barrier=b['id'],target=target,paid=tx['committed'],transaction=tx,damage_eligible=dmg,status_eligible=status,
                    damage_raw_before=float(raw) if p['damage_type'] else None,damage_raw_after=float(max(F(0),raw-rating)) if tx['committed'] and dmg else float(raw) if p['damage_type'] else None)
                if tx['committed']:
                    self.metrics[b['body']]['barrier_intercepts']+=1;self.metrics[b['body']]['barrier_condition_intercepts']+=1
                    if dmg:self.metrics[b['body']]['barrier_raw_prevented']+=float(min(raw,rating))
        self.interception_context=ctx
        try:
            result=super().condition_attack(e)
            if ctx is not None:
                if 'binding_restore' in ctx:
                    if ctx['binding_restore'] is None:self.conditions[target].entries.pop('binding',None)
                    else:self.conditions[target].entries['binding']=ctx['binding_restore']
                if receipt is not None:receipt['status_packets']=deepcopy(ctx['applications'])
                if ctx['applications'] and not any(a['after'] for a in ctx['applications']):result['affected']=[]
                if ctx['applications'] and 'buildup' in result:
                    result['native_buildup']=result['buildup'];result['buildup']=ctx['applications'][0]['after']
        finally:self.interception_context=None
        if not result['committed'] and receipt is not None:receipt=dict(paid=False,reason='uncommitted source attack; interception rolled back')
        result['barrier_interception']=receipt;return result

    def throw(self,e):
        g=self.grenade(e['grenade'],e['actor']);body=g['body'];reason=self.access(g)
        if reason:return dict(committed=False,reason=reason)
        if not g['quantity'] or not g['held']:return dict(committed=False,reason='actual held consumable required')
        rolls={r['body']:r['rolls'] for r in e['target_rolls']}
        if len(rolls)!=len(e['target_rolls']) or set(rolls)!=set(self.entities):fail('$.target_rolls','one actual Stability pair per entity')
        self.refresh_links();preview=self.preview(g['id'],e['center'])
        if not preview['delivery']['allowed']:return dict(committed=False,reason=preview['delivery']['reason'],preview=preview)
        source=deepcopy(self.interface(body));pid='area_grenade'
        while any(x['id']==pid for x in source['profiles']+source['configuration']['build']['permissions']):pid+='x'
        source['configuration']['build']['permissions'].append(dict(id=pid,kind='weapon',effects=['damage']))
        source['stats']['physical_accuracy']=g['printed_accuracy']+source['stats']['physical_accuracy']-self.characters[body]['stats']['physical_accuracy']+preview['delivery']['accuracy_modifier']
        source['profiles'].append(dict(id=pid,kind='physical',permission_ids=[pid],accuracy_basis='physical_accuracy',accuracy_bonus=0,raw_damage=g['power']))
        action=dict(id=e['id'],actor=body,target=body,profile=pid,permission=pid,effect='damage',actions=1,geometry_confirmed=True,mana_source='none',mana_investment=0,
            full_channel_limit=0,minimum_one_mp_eligible=False,roll=e['roll'],confirmation=e['confirmation'])
        before=deepcopy(self.budget(body));legal,after=commit_action(action,source,self.interface(body),before)
        if not legal['commitment_legal']:return dict(committed=False,reason='; '.join(legal['rejected_reasons']))
        recipients=[]
        # Qualify/pay all fields from the same pre-damage blast snapshot. A
        # projector owner defeated by this blast cannot retroactively unpay it.
        for target in preview['entities']:
            receiver=self.interface(target['body']);receiver['stats']['evasive_defense']+=target['cover'];checked,_=commit_action(dict(action,target=target['body']),source,receiver,before)
            raw=F(g['power']);b=self.field_at(target['body']);receipt=None
            if b is not None and self.barrier_states[b['id']]['mode']=='kinetic' and checked['hit'] and tuple(e['center']) not in voxels(self.profiles[target['body']],self.positions[target['body']]):
                tx=self.pay_barrier(b,'ai_'+digest([e['id'],target['body']]));rating=F(BR[self.components[b['component']]['quality']])
                receipt=dict(barrier=b['id'],paid=tx['committed'],transaction=tx,raw_before=float(raw),raw_after=float(max(F(0),raw-rating)) if tx['committed'] else float(raw))
                if tx['committed']:
                    self.metrics[b['body']]['barrier_intercepts']+=1;self.metrics[b['body']]['barrier_area_intercepts']+=1;self.metrics[b['body']]['barrier_raw_prevented']+=float(min(raw,rating));raw=max(F(0),raw-rating)
            armor=F(receiver['stats']['armor'])*2 if g['variant']=='anti_infantry' else max(F(0),F(receiver['stats']['armor'])-F(g['ap']))
            factor=2 if checked['critical_confirmed'] else 1 if checked['hit'] else F('.5') if g['variant']=='anti_armor' else 0
            recipients.append(dict(body=target['body'],damage=floor(max(F(0),raw-armor)*factor),check=checked,barrier_interception=receipt))
        self.budgets[(self.round,body)]=after;g['quantity']-=1;g['held']=False;self.metrics[body]['grenades_thrown']+=1;self.metrics[body]['attempts']+=1
        for row in recipients:
            target=row['body'];old_hp=F(self.vitals[target]['hp']);guard=self.guards.get(self.guard_owner(target));old_g=F(guard['remaining']) if guard else F(0);old_state=guard['state'] if guard else None
            row['stability']=self.damage(target,row['damage'],row['check']['critical_confirmed'],rolls[target]);reserve=old_g-F(guard['remaining']) if guard else F(0)
            if old_state=='dormant' and guard['state']=='broken':reserve=0
            row['damage_applied']=float(old_hp-F(self.vitals[target]['hp'])+reserve);self.metrics[body]['damage']+=row['damage_applied'];self.metrics[target]['blast_exposures']+=1
            if row['check']['hit']:self.metrics[body]['hits']+=1
        walls=[]
        for target in preview['walls']:
            wall=self.walls[target['id']];armor=2*F(wall['armor']) if g['variant']=='anti_infantry' else max(F(0),F(wall['armor'])-F(g['ap']))
            amount=floor(max(F(0),F(g['power'])-armor)*(1 if target['full_coverage'] else F('.5')));applied=min(wall['remaining'],amount);wall['remaining']-=applied;self.metrics[body]['wall_damage']+=applied
            walls.append(dict(target,damage=amount,damage_applied=applied,remaining=wall['remaining']))
        ended=self.refresh_links()
        return dict(committed=True,grenade=g['id'],quantity_remaining=g['quantity'],attack_roll=e['roll'],confirmation=e['confirmation'],preview=preview,
            recipients=recipients,walls=walls,budget_after=deepcopy(after),personal_mana_paid=0,projection_ends=ended)

    def fire(self,e):
        l=self.launcher(e['launcher'],e['actor'],e['slot']);reason=self.launcher_access(l)
        if reason:return dict(committed=False,reason=reason)
        gid=l['slots'][e['slot']]
        if gid is None:return dict(committed=False,reason='actual launcher position is empty')
        g=self.grenade(gid,e['actor']);original=g['range_feet'];g['range_feet']=MODELS[l['model']][1];g['held']=True
        try:
            shot=dict(e,kind='grenade_throw',grenade=gid);shot.pop('launcher');shot.pop('slot');result=self.throw(shot)
        finally:g['range_feet']=original;g['held']=False
        if result['committed']:l['slots'][e['slot']]=None;self.metrics[e['actor']]['launcher_shots']+=1;self.metrics[e['actor']]['grenades_thrown']-=1
        return dict(result,launcher=l['id'],slot=e['slot'],delivery_range_feet=MODELS[l['model']][1])

    def ordnance(self,actor):
        if self.rolls is None and ((self.round,actor) in self.grenade_orders or (self.round,actor) in self.launcher_orders):fail('$.orders','actual seeded encounter sampler')
        def roll(body,kind,detail=''):return self.rolls.d20(self.round,body,self.entities[body]['team'],kind,detail)
        def stability(kind,source):return [dict(body=b,rolls=[roll(b,kind,source+str(i)) for i in (0,1)]) for b in sorted(self.entities)]
        rows=[];o=self.grenade_orders.get((self.round,actor))
        if o is not None:
            prefix='g_'+digest([self.round,o]);events=[]
            if o['draw']:events.append(dict(kind='grenade_draw',id=prefix+'_draw',actor=actor,round=self.round,grenade=o['grenade']))
            events.append(dict(kind='grenade_throw',id=prefix+'_throw',actor=actor,round=self.round,grenade=o['grenade'],center=o['center'],
                roll=roll(actor,'grenade_attack',o['grenade']),confirmation=roll(actor,'grenade_confirmation',o['grenade']),target_rolls=stability('grenade_stability',o['grenade'])))
            rows += [dict(event=e,result=self.resolve(e)) for e in events]
        o=self.launcher_orders.get((self.round,actor))
        if o is not None:
            for i,a in enumerate(o['actions']):
                e=dict(a,kind='launcher_'+a['kind'],actor=actor,round=self.round,id='l_'+digest([o,i]))
                if a['kind']=='fire':e.update(roll=roll(actor,'launcher_attack',a['launcher']),confirmation=roll(actor,'launcher_confirmation',a['launcher']),target_rolls=stability('launcher_stability',a['launcher']))
                rows.append(dict(event=e,result=self.resolve(e)))
        return rows

    def resolve(self,e):
        if e.get('kind') in CONTROLS:
            result=super().resolve(e)
            if result['committed']:self.bind_receivers()
            return result
        if e.get('kind') in ('status_cast','control','recharge') or e.get('kind','').startswith('barrier_'):fail('$.scope','qualified crossing conditions and existing spatial controls only; Sleep/internal effects and servicing unsupported')
        shape=dict(move=MOVE,grenade_draw=DRAW,grenade_throw=THROW,launcher_reload=RELOAD,launcher_fire=FIRE).get(e.get('kind'),EVENT);check(e,shape,'$.event')
        if e['id'] in self.used or e['round']<self.round or e['actor'] not in self.entities:fail('$.event','unique IDs, monotonic clock and actual actor')
        if e['round']>self.round and self.open:fail('$.event','close actual turns before advancing')
        self.used.add(e['id']);self.round=e['round']
        if e['kind']=='move':
            if e['body'] not in self.entities:fail('$.body','actual moving body')
            self.metrics[e['body']]['movement_attempts']+=1
        stage=deepcopy(self);result=stage._resolve(deepcopy(e));self.board.steps=stage.board.steps
        if result['committed']:self.__dict__.update(stage.__dict__);self.bind_receivers()
        elif result.get('geometry',{}).get('allowed') is False:self.metrics[result['spatial_body']]['geometry_blocks']+=1
        return dict(result,engine=ENGINE)

    def _resolve(self,e):
        self.refresh_links();kind=e['kind'];cover=None
        if kind in ('launcher_fire','launcher_reload'):
            result=self.fire(e) if kind=='launcher_fire' else self.reload(e)
            if result['committed']:result['projection_ends']=result.get('projection_ends',[])+self.refresh_links()
            return result
        if kind=='condition_attack':
            packet=self.packet(e['source']);cover=self.status_cover(e['source'],e['target']);self.status_cover_context=dict(body=packet['body'],source=e['source'],target=e['target'],cover=cover)
        grenade_orders=self.grenade_orders;launcher_orders=self.launcher_orders
        if kind=='turn_start':self.grenade_orders={};self.launcher_orders={}
        try:result=super()._resolve(e)
        finally:
            self.status_cover_context=None
            if kind=='turn_start':self.grenade_orders=grenade_orders;self.launcher_orders=launcher_orders
        if result['committed']:
            if cover is not None:
                result['cover']=cover
                if cover['bonus']:self.metrics[e['target']]['cover_attacks']+=1;self.metrics[e['target']]['cover_bonus_total']+=cover['bonus']
            if kind=='turn_start':result['ordnance_actions']=self.ordnance(e['actor'])
            result['projection_ends']=result.get('projection_ends',[])+self.refresh_links()
        return result

    def snapshot(self):
        out=super().snapshot()
        if hasattr(self,'interception_scene'):out['interception']=dict(packet_sources_sha256=digest(self.interception_scene['packets']),policy=deepcopy(self.interception_scene['policy']))
        return out


def trial(template,data,seed,index,max_rounds,trace,pulse):
    bound=copy(template);scenario=data['projection']['barrier']['launcher']['area']['spatial']['encounter'];bound.rolls=Rolls(seed,index,scenario['teams'])
    return encounter(bound,scenario,seed,index,max_rounds,trace,pulse)


def prepare(plan):
    bounded(plan,PLAN);rows=[];work=0;size=len(canonical(plan).encode())+65536;budget=[LIMITS['construction_steps']]
    if plan['trials']%2 or len({c['label'] for c in plan['cases']})!=len(plan['cases']):fail('$.plan','even paired trials and unique cases')
    if plan['trials']*len(plan['cases'])>LIMITS['encounters']:fail('$.plan','bounded total encounters')
    for case in plan['cases']:
        data=patch(plan['base'],case['changes']);s=Session(data,budget);p=data['projection'];launcher=p['barrier']['launcher'];area=launcher['area'];spatial=area['spatial'];world=spatial['world']
        if any(o['round']>plan['max_rounds'] for o in p['orders']):fail('$.orders','field controls within declared study')
        base,bw=launcher_prepare(dict(plan,base=launcher,cases=[dict(label=case['label'],changes=[])]))
        _,pw=projection_prepare(dict(plan,base=hardware_view(p),cases=[dict(label=case['label'],changes=[])]))
        volumes=[prod(profile[k] for k in ('width','depth','height')) for profile in spatial['bodies']];ray=8*(world['width']+world['height']+world['levels']);query=ray+1+sum(volumes)
        paths=sum(min(world['width']*world['height']*world['levels'],ceil(4*(s.receipts[b]['movement']['speed'] if b in s.machines else s.profiles[b]['character_speed_feet'])/5))+1 for b in s.entities)
        queries=16*len(s.entities)+len(spatial['encounter']['utilities'])+2*len(s.machines)+len(s.entities)*len(s.machines)
        base_geometry=plan['max_rounds']*(queries*(max(volumes)**2*(ray+1)+sum(volumes))+len(s.entities)*world['width']*world['height']*world['levels']*8*max(volumes))+2*sum(volumes)*len(s.entities)+len(s.machines)*(max(volumes)**2*(ray+1)+sum(volumes))
        projection_geometry=plan['max_rounds']*(len(s.barriers)*(paths+32*len(s.entities)+4*len(s.machines)+2*len(spatial['encounter']['utilities']))*query+len(s.cover_features)*(ray+1)*len(s.entities))
        blasts=len(area['orders'])+sum(a['kind']=='fire' for o in launcher['orders'] for a in o['actions'])
        blast_work=world['width']*world['height']*world['levels']+(sum(volumes)+sum(len(w['cells']) for w in s.walls.values())+16)*ray+4*len(s.barriers)*query
        if base_geometry+projection_geometry+blasts*blast_work>LIMITS['geometry_steps']:fail('$.plan','one combined base/projection/status/area geometry budget')
        work+=bw+pw+plan['trials']*(blasts*2048+plan['max_rounds']*len(s.entities)*2048)
        receipts=dict(base[0]['receipts'],projectors=deepcopy(p['barrier']['barriers']),projection_policy=deepcopy(p['policy']),cover=deepcopy(p['cover']),
            projection_orders=deepcopy(p['orders']),typed_packets=deepcopy(data['packets']),interception_policy=deepcopy(data['policy']),unsupported=list(UNSUPPORTED))
        size+=len(canonical(receipts).encode())+131072+plan['trials']*128+plan['trace_trials']*(LIMITS['trace_bytes']+len(canonical(s.snapshot()).encode())+plan['max_rounds']*len(s.entities)*2048)
        rows.append(dict(label=case['label'],data=data,template=s,receipts=receipts))
    if work>plan['max_work'] or size>LIMITS['result_bytes']:fail('$.plan','bounded total interception work and stored results')
    return rows,work
