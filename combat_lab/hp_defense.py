"""Instance-local combined defenses; all earlier engine contracts remain frozen."""
from copy import copy,deepcopy
from math import floor
from .engine import canonical
from .expressions import fail
from .spatial_schema import check
from .hp_geometry import voxels
from .hp_spatial import F
from .hp_area import Session as AreaSession
from .hp_interception import Session as InterceptionSession, prepare as interception_prepare
from .hp_hardlight import Session as HardlightSession, prepare as hardlight_prepare
from .hp_projector import Session as ProjectorSession, COMBINED, FACTORS, RATINGS, CLASSES, HANDHELD_WEIGHT, QUALITY_WEIGHT
from .hp_barrier import BR,COST
from .character_rules import commit_action
from .encounters import encounter
from .encounter_random import Rolls
from .powered_jobs import digest
from .research_jobs import patch
from .hp_defense_schema import ENGINE,MILESTONE,LIMITS,SCENE,PLAN

UNSUPPORTED=[
    'Explicit combined-defense ordering, shield crossing/coverage, half-miss shielding and startup/grip sequencing are research policies, not newly approved canon.',
    'Qualified direct weapons, Freeze/pure Binding/Sonic/ordinary Burning packets and physical grenade/launcher bursts only. No general spell/status areas, Sweep/Rupture distributions, internal effects, collision or terrain collapse.',
    'Native willing one-voxel projected fields and independent biological Hardlight users only; no hostile/Collimated combinations, conventional shields, new sizes/anatomy, mounted Hardlight or Magic Handling.',
    'Each field admits one actual Amplifier OR Economizer OR dual Emitter plus optional Shaper; the author-approved policy also admits one Amplifier with one Economizer, multiplied. Full recipes, prices and other module stacking remain open. Field/Hardlight support hardware and reservoirs are distinct.',
    'Hardlight shields absorb eligible physical HP only. Buildup, energy HP, existing conditions, ongoing ticks, counters and structural damage gain no shield or retroactive BR.',
    'The frozen anti-armor half-damage miss pays no BR interception. Its actual arriving physical HP may consume Hardlight shield HP under an explicit test.',
    'All old source permissions, geometry, hand/stock/action budgets, armor/AP/ER, body clocks, HP/Guard and atomic failures remain. No extra attack, item, fuel or midturn shield renewal.',
    'No full construction/anatomy/coverage certificate, balance conclusion, tactical policy, deployment or resource-policy change.'
]

def bounded(value,shape):
    if len(canonical(value).encode())>LIMITS['payload_bytes']:fail('$','bounded combined-defense request')
    check(value,shape,'$')

def spatial(data):
    return data['interception']['projection']['barrier']['launcher']['area']['spatial']

def hardlight_view(data):
    return dict(deepcopy(data['hardlight']),spatial=deepcopy(spatial(data)))

class PacketSession(InterceptionSession):
    """Dynamic field ratings without replacing the native source/body resolver."""
    def field_at(self,target):
        packet=getattr(self,'defense_packet',None)
        if packet is not None and packet['origin'] in voxels(self.profiles[target],self.positions[target]):return None
        return super().field_at(target)

    def field_rating(self,b):
        return F(BR[self.components[b['component']]['quality']])*FACTORS.get(self.field_outputs[b['id']],(F(1),F(1)))[0]

    def field_cost(self,b):
        return F(COST[self.components[b['component']]['quality']])*FACTORS.get(self.field_outputs[b['id']],(F(1),F(1)))[1]

    def matches_field(self,b,kind):
        return kind in ('physical','energy') and (self.field_outputs[b['id']]=='dual_field' or kind==('physical' if self.barrier_states[b['id']]['mode']=='kinetic' else 'energy'))

    def pay_barrier(self,b,identifier):
        return ProjectorSession.pay_barrier(self,b,identifier)

    def preview_barrier(self,bid):
        out=super().preview_barrier(bid);b=self.barrier(bid)
        out.update(br=float(self.field_rating(b)),mp_per_upkeep_and_hit=float(self.field_cost(b)),
            types=['physical','energy'] if self.field_outputs[bid]=='dual_field' else ['physical' if self.barrier_states[bid]['mode']=='kinetic' else 'energy'],
            attachments=deepcopy(self.attachments[bid]),free_mode_hardware=bid in self.field_shapers)
        return out

    def control_barrier(self,e):
        if e['kind']=='barrier_mode':
            if self.field_outputs[e['barrier']]=='dual_field':return dict(committed=False,reason='dual hardware protects both types; no single-type discounted fallback')
            if e['free'] and e['barrier'] not in self.field_shapers:return dict(committed=False,reason='actual Field Shaper required for free mode switching in this test')
        return super().control_barrier(e)

    def attack(self,e):return ProjectorSession.weapon_packet(self,e)

    def condition_attack(self,e):return ProjectorSession.status_packet(self,e)

    def preview_area(self,gid,center):return AreaSession.preview(self,gid,center)

    # The physical burst implementation below preserves the frozen native burst
    # check, stock, cockpit, wall and pre-damage snapshot operations. Only the
    # field's instance-local tariff/type/rating and preview entrypoint differ.

    def throw(self,e):
        g=self.grenade(e['grenade'],e['actor']);body=g['body'];reason=self.access(g)
        if reason:return dict(committed=False,reason=reason)
        if not g['quantity'] or not g['held']:return dict(committed=False,reason='actual held consumable required')
        rolls={r['body']:r['rolls'] for r in e['target_rolls']}
        if len(rolls)!=len(e['target_rolls']) or set(rolls)!=set(self.entities):fail('$.target_rolls','one actual Stability pair per entity')
        self.refresh_links();preview=self.preview_area(g['id'],e['center'])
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
            if b is not None and self.matches_field(b,'physical') and checked['hit'] and tuple(e['center']) not in voxels(self.profiles[target['body']],self.positions[target['body']]):
                tx=self.pay_barrier(b,'ai_'+digest([e['id'],target['body']]));rating=self.field_rating(b)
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


class Session(HardlightSession,PacketSession):
    def __init__(self,data,budget=None):
        bounded(data,SCENE)
        InterceptionSession.__init__(self,data['interception'],budget)
        qualified=HardlightSession(hardlight_view(data),budget)
        if canonical(qualified.scene)!=canonical(self.scene) or qualified.network.amounts!=self.network.amounts:
            fail('$.manifest','identical independently validated body/inventory/resource manifest')
        for key in ('rigs','projectors','forms','weapon_projectors','hardlight_states','hardlight_orders','hardlight_context'):
            self.__dict__[key]=deepcopy(qualified.__dict__[key])
        # The immutable plan retains the complete supplied manifests. Runtime
        # rollback copies need only their policies here, not two additional
        # copies of the already independently validated native spatial scene.
        self.hardlight_scene=dict(config_version=1,policy=deepcopy(data['hardlight']['policy']))
        self.defense_scene={key:deepcopy(data[key]) for key in ('policy','enhancements','launcher_grips')}
        self.defense_packet=None;self.packet_shields={};self.hardlight_absorption=None
        self._defense_ordnance_ready=False;self._defense_launcher=None
        self.field_outputs={bid:None for bid in self.barriers};self.field_shapers=set();self.attachments={}
        rows={r['barrier']:r['devices'] for r in data['enhancements']}
        if len(rows)!=len(data['enhancements']) or set(rows)!=set(self.barriers):fail('$.enhancements','one explicit attachment record per actual field')
        hard_parts={cid for r in self.rigs.values() for cid in self.assemblies[r['assembly']]['component_ids']}
        field_parts={b[k] for b in self.barriers.values() for k in ('component','mount','codex','hex_cell','filter')}
        if hard_parts&field_parts:fail('$.manifest','distinct actual field and Hardlight functions, Mounts and reservoirs')
        used=set()
        for bid,devices in rows.items():
            b=self.barrier(bid);q=self.components[b['component']]['quality'];kinds=set()
            equipped={cid for x in self.scene['loadouts'] if x['actor']==b['body'] and x['equipment']==b['equipment'] for aid in x['assemblies'] for cid in self.assemblies[aid]['component_ids']}
            for d in devices:
                c=self.components.get(d['component']);a=self.assemblies.get(d['assembly']);kind=d['kind']
                if kind in kinds or d['component'] in used or d['component'] in hard_parts|field_parts:fail('$.enhancements','unique actual attachment kinds/components; no reused hardware')
                if not c or c['classification']!=CLASSES[kind] or c['size']!='handheld' or c['quality']!=q or c['finished_weight']<=0:
                    fail('$.enhancements','actual positive-Weight same-size/Quality attachment')
                ratings={'br':BR[q],'mp':COST[q]} if kind=='dual_field' else RATINGS[kind]
                if self.ratings(c['id'])!=ratings:fail('$.enhancements','exact sourced output/cost attachment ratings')
                if kind in HANDHELD_WEIGHT and F(c['finished_weight'])!=HANDHELD_WEIGHT[kind]*QUALITY_WEIGHT[q]:fail('$.enhancements','approved working handheld attachment Weight ladder')
                if not a or a['owner']!=b['body'] or a['component_ids']!=[c['id']] or d['assembly']==b['assembly']:
                    fail('$.enhancements','distinct owned one-component attachment assembly')
                if c['id'] not in equipped or any(c['id'] in other['component_ids'] for aid,other in self.assemblies.items() if aid!=d['assembly']):
                    fail('$.enhancements','same equipped item accounts the actual distinct attachment')
                if kind=='field_shaper':self.field_shapers.add(bid)
                elif self.field_outputs[bid] is not None:
                    if data['policy']['enhancements']!=COMBINED or {self.field_outputs[bid],kind}!={'amplifier','economizer'}:fail('$.enhancements','one output/cost attachment; unresolved stacking rejects')
                    self.field_outputs[bid]='amplifier+economizer'
                else:self.field_outputs[bid]=kind
                kinds.add(kind);used.add(c['id'])
            actual={cid for cid in equipped if self.components[cid]['classification'] in set(CLASSES.values()) and cid!=b['component']}
            if actual!=set(d['component'] for d in devices):fail('$.enhancements','every equipped attachment/second Emitter bound exactly once')
            self.attachments[bid]=deepcopy(devices)
        if len(used)>LIMITS['field_attachments']:fail('$.enhancements','bounded complete attachment work')
        self.launcher_grips={r['launcher']:r['hands'] for r in data['launcher_grips']}
        if len(self.launcher_grips)!=len(data['launcher_grips']) or set(self.launcher_grips)!=set(self.launchers):fail('$.launcher_grips','one explicit actual grip qualification per launcher')
        for o in self.hardlight_orders.values():
            for c in o['controls']:self.selection(self.rig(c['rig'],o['body']),c['selections'])
        for body,m in self.metrics.items():
            m.update({k:v for k,v in qualified.metrics[body].items() if k.startswith('hardlight_')})
        self.initial['metrics']=deepcopy(self.metrics);self.bind_receivers()

    def fresh(self):
        s=super().fresh();s.__class__=Session;s.defense_packet=None;s.packet_shields={};s.hardlight_absorption=None
        s._defense_ordnance_ready=False;s._defense_launcher=None;s.bind_receivers();return s

    def occupied_hands(self,body,states=None,grenades=True):
        count=sum(1 for b in self.barriers.values() if b['body']==body and self.barrier_states[b['id']]['active'])
        for r in self.rigs.values():
            if r['body']==body:count+=sum(f['hands'] for p in r['projectors'] if (f:=self.selected_form(p['id'],states)) is not None)
        if grenades:count+=sum(g['body']==body and g['held'] for g in self.grenades.values())
        return count

    def free_grip(self,body,additional,grenades=True):
        r=next((r for r in self.rigs.values() if r['body']==body),None)
        return r is None or self.occupied_hands(body,grenades=grenades)+additional<=r['available_hands']

    def selection(self,r,selections):
        states=super().selection(r,selections)
        if self.occupied_hands(r['body'],states)>r['available_hands']:fail('$.selections','actual hands include active field and held grenade commitments')
        return states

    def control_projection(self,e):
        if e['kind']=='projection_activate' and not self.free_grip(e['actor'],1):return dict(committed=False,reason='a real hand is required for the additional handheld field')
        return super().control_projection(e)

    def access(self,g):
        reason=super().access(g)
        if reason:return reason
        if self._defense_launcher is None and not self.free_grip(g['body'],1,grenades=False):return 'actual hand unavailable for grenade delivery'
        return None

    def launcher_access(self,l):
        reason=super().launcher_access(l)
        if reason:return reason
        if not self.free_grip(l['body'],self.launcher_grips[l['id']]):return 'actual qualified launcher grips unavailable'
        return None

    def ordnance(self,actor):
        return super().ordnance(actor) if self._defense_ordnance_ready else []

    def _resolve(self,e):
        out=super()._resolve(e)
        if out['committed'] and e['kind']=='turn_start':
            self._defense_ordnance_ready=True
            try:out['ordnance_actions']=InterceptionSession.ordnance(self,e['actor'])
            finally:self._defense_ordnance_ready=False
            out['projection_ends']=out.get('projection_ends',[])+self.refresh_links()
        return out

    def resolve(self,e):
        out=super().resolve(e)
        self.bind_receivers();out['engine']=ENGINE
        return out

    def begin_packet(self,kind,origin):
        self.defense_packet=dict(kind=kind,origin=tuple(origin));self.packet_shields={};self.hardlight_absorption=None

    def attack(self,e):
        self.begin_packet('weapon',self.positions[e['body']])
        try:return super().attack(e)
        finally:self.defense_packet=None

    def condition_attack(self,e):
        packet=self.packet(e['source']);self.begin_packet('hybrid',self.positions[packet['body']])
        old=self.hardlight_context;self.hardlight_context='physical' if packet['damage_type']=='physical' else None
        try:
            out=super().condition_attack(e);out['hardlight_shield']=deepcopy(self.packet_shields.get(e['target']))
            return out
        finally:self.hardlight_context=old;self.defense_packet=None

    def damage(self,target,amount,critical,rolls,structural=False,recheck=True):
        # Apply the native typed hybrid BR transform before the finite shield.
        # Mark it used so the unchanged interception resolver cannot apply it twice.
        ctx=self.interception_context
        if ctx is not None and ctx['target']==target and ctx['paid'] and ctx['damage_eligible'] and not ctx['damage_used'] and not structural:
            baseline=max(0,floor(ctx['raw']-ctx['mitigation']))*ctx['critical_factor']
            if F(amount)!=F(baseline):fail('$.packet','unchanged native immediate hybrid packet before BR')
            amount=max(0,floor(max(F(0),ctx['raw']-ctx['br'])-ctx['mitigation']))*ctx['critical_factor'];ctx['damage_used']=True
        old=self.hardlight_context;packet=self.defense_packet
        if packet is None or packet['origin'] in voxels(self.profiles[target],self.positions[target]):self.hardlight_context=None
        self.hardlight_absorption=None
        try:out=super().damage(target,amount,critical,rolls,structural=structural,recheck=recheck)
        finally:self.hardlight_context=old
        if packet is not None and self.hardlight_absorption is not None:self.packet_shields[target]=deepcopy(self.hardlight_absorption)
        return out

    def throw(self,e):
        self.begin_packet('burst',e['center']);old=self.hardlight_context;self.hardlight_context='physical'
        try:
            out=super().throw(e)
            for row in out.get('recipients',[]):row['hardlight_shield']=deepcopy(self.packet_shields.get(row['body']))
            return out
        finally:self.hardlight_context=old;self.defense_packet=None

    def fire(self,e):
        old=self._defense_launcher;self._defense_launcher=e['launcher']
        try:return super().fire(e)
        finally:self._defense_launcher=old

    def snapshot(self):
        out=super().snapshot()
        if hasattr(self,'defense_scene'):out['defense']=dict(policy=deepcopy(self.defense_scene['policy']),enhancements=deepcopy(self.defense_scene['enhancements']),launcher_grips=deepcopy(self.defense_scene['launcher_grips']))
        return out


def trial(template,data,seed,index,max_rounds,trace,pulse):
    s=copy(template);scenario=spatial(data)['encounter'];s.rolls=Rolls(seed,index,scenario['teams'])
    return encounter(s,scenario,seed,index,max_rounds,trace,pulse)


def prepare(plan):
    bounded(plan,PLAN);rows=[];work=0;size=len(canonical(plan).encode());budget=[LIMITS['construction_steps']]
    for case in plan['cases']:
        data=patch(plan['base'],case['changes']);s=Session(data,budget)
        old,bw=interception_prepare(dict(plan,base=data['interception'],cases=[dict(label=case['label'],changes=[])]))
        _,hw=hardlight_prepare(dict(plan,base=hardlight_view(data),cases=[dict(label=case['label'],changes=[])]))
        extra=plan['trials']*plan['max_rounds']*(len(s.entities)*2048+len(s.projectors)*512+sum(len(v) for v in s.attachments.values())*512)
        work+=bw+hw+extra
        receipts=dict(old[0]['receipts'],hardlight_rigs=deepcopy(data['hardlight']['rigs']),enhancements=deepcopy(data['enhancements']),
            defense_policy=deepcopy(data['policy']),hardlight_policy=deepcopy(data['hardlight']['policy']),launcher_grips=deepcopy(data['launcher_grips']),unsupported=list(UNSUPPORTED))
        size+=len(canonical(receipts).encode())+131072+plan['trials']*128+plan['trace_trials']*(LIMITS['trace_bytes']+len(canonical(s.snapshot()).encode())+plan['max_rounds']*len(s.entities)*4096)
        rows.append(dict(label=case['label'],data=data,template=s,receipts=receipts))
    if len({c['label'] for c in plan['cases']})!=len(rows) or plan['trials']*len(rows)>LIMITS['encounters'] or work>plan['max_work'] or size>LIMITS['result_bytes']:
        fail('$.plan','bounded combined cases, total work, trials and stored results')
    return rows,work
