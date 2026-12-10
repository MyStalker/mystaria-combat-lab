"""Coordinated Hardlight equipment with actual inventory, fuel and native HP combat."""
from copy import copy, deepcopy
from math import floor
from .engine import canonical
from .expressions import fail
from .spatial_schema import check
from .hp_spatial import Session as SpatialSession, prepare as spatial_prepare, F, UNSUPPORTED as OLD_GAPS
from .encounters import encounter
from .encounter_random import Rolls
from .powered_jobs import digest
from .research_jobs import patch
from .hp_hardlight_schema import ENGINE, MILESTONE, LIMITS, SCENE, PLAN, EVENT

# Approved COMBINED three-Medium-projector operating rates, Junk through VI.
RATES = {k:tuple(map(F,v)) for k,v in dict(
    miniature=('.05','.1','.15','.2','.25','.3','.35'),
    handheld=('.125','.25','.375','.5','.625','.75','.875'),
    personal=('.25','.5','.75','1','1.25','1.5','1.75'),
    vehicle=('.5','1','1.5','2','2.5','3','3.5'),
    industrial=('2','4','6','8','10','12','14')).items()}
MULTIPLIERS = dict(light=F('.75'), medium=F(1), heavy=F('1.5'))
UNSUPPORTED = list(OLD_GAPS) + [
    'Hardlight is qualified only for independent one-voxel biological self-users with handheld/personal matched hardware. Mounted/occupied equipment, arbitrary anatomy, Magic Handling and manufacturing/price certification reject.',
    'Conventional profiles, governing thresholds, fitted armor/coverage, generalist reference HP, projection range and fabrication allowance are caller-sourced conditional inputs, not automatically certified catalogue rules.',
    'Shield interception is a labeled direct-physical post-armor/post-critical before-HP/Guard experiment. No status, energy, area, facing, bash, duplicate shields, conventional shield or Barrier Projector ordering is certified.',
    'Shield refresh phase, integer floor and positive-only midround tariff adjustment are explicit tests. Reshaping or reactivation never grants extra same-turn shield HP. No fuel refunds, extra attacks or detached projectiles.',
    'Only qualified Hardlight melee weapons may be used by a rig owner in this mode. No ordinary-weapon grip switching, thrown projector recovery, material-emulating modules or automatic enchantment inheritance.'
]

def bounded(value, shape):
    if len(canonical(value).encode()) > LIMITS['payload_bytes']:
        fail('$','bounded Hardlight request')
    check(value,shape,'$')

class Session(SpatialSession):
    def __init__(self, data, budget=None):
        bounded(data,SCENE)
        super().__init__(data['spatial'],budget)
        self.hardlight_scene = deepcopy(data)
        self.rigs = {r['id']:deepcopy(r) for r in data['rigs']}
        if len(self.rigs)!=len(data['rigs']) or len({r['body'] for r in self.rigs.values()})!=len(self.rigs):
            fail('$.rigs','unique rig IDs and one coordinated loadout per actual body')
        self.projectors={}; self.forms={}; self.weapon_projectors={}; used=set()
        for r in self.rigs.values():
            body=r['body']
            if body not in self.characters or self.group(body)!={body} or any(self.profiles[body][k]!=1 for k in ('width','depth','height')):
                fail('$.rigs','independent one-voxel biological wielder')
            a=self.assemblies.get(r['assembly'])
            if a is None or a['owner']!=body or not any(x['actor']==body and x['equipment']==r['equipment'] and r['assembly'] in x['assemblies'] for x in self.scene['loadouts']):
                fail('$.rigs','actual owned and equipped assembly with complete hardware burden')
            if len(r['projectors'])>min(r['fabrication_mount_allowance'],4 if r['form_factor']=='handheld' else 8):
                fail('$.rigs','both declared Fabrication and actual assembly form-factor Mount limits')
            codex=self.components.get(r['codex']); pool=self.pools.get(r['codex'])
            if not codex or codex['classification']!='codex' or codex['size'] not in ('handheld','personal'):
                fail('$.rigs.codex','actual matched handheld/personal Codex')
            q=codex['quality']; size=codex['size']
            if not pool or pool['kind']!='codex' or pool['owner']!=body or r['color'] not in pool['colors'] or F(pool['capacity'])!=RATES[size][q]*30:
                fail('$.rigs.codex','real matched Codex capacity, ownership and compatible color')
            hp=self.pools.get(r['hex_cell'])
            if not hp or hp['kind']!='hex_cell' or hp['owner']!=body or 'neutral' not in hp['colors']:
                fail('$.rigs.hex_cell','actual owned neutral Hex reservoir')
            cids=[r[k] for k in ('codex','hex_cell','filter')]+([r['shaper']] if r['shaper'] else [])
            classes={'codex':'codex','hex_cell':'hex_cell','filter':'filter','shaper':'field_shaper'}
            for key,classification in classes.items():
                if key=='shaper' and r[key] is None:continue
                c=self.components.get(r[key])
                if not c or c['classification']!=classification:fail('$.rigs','actual matching support hardware')
            if r['generalist_hp']<=0 or r['projection_range_feet']<=0:fail('$.rigs','positive qualified HP/range references')
            gear=self.characters[body]['configuration']['build']['equipment']
            actual={g['id'] for g in gear if g['armor']>0}
            if len(set(r['armor_equipment']))!=len(r['armor_equipment']) or set(r['armor_equipment'])!=actual:
                fail('$.rigs.armor_equipment','all equivalent worn physical armor items counted exactly once')
            categories=set()
            for p in r['projectors']:
                if p['id'] in self.projectors or p['category'] in categories:fail('$.projectors','unique projector IDs and one of each installed category')
                categories.add(p['category']);self.projectors[p['id']]=(r['id'],p)
                pc=self.components.get(p['component']);mount=self.components.get(p['mount']);fc=self.components.get(p['focuser'])
                if not pc or pc['classification']!='hardlight_'+p['category']+'_projector' or not mount or mount['classification']!='gadget_mount' or self.ratings(p['mount'])!={'capacity':1} or not fc or fc['classification']!='focuser':
                    fail('$.projectors','separate actual projector, one Gadget Mount and Focuser per output')
                cids += [p[k] for k in ('component','mount','focuser')]
                modules={c: m['id'] for m in a['modules'] for c in m['component_ids'] if len(m['component_ids'])==1}
                for start,end,kind in [(p['mount'],p['component'],'structure'),(r['codex'],p['component'],'power'),(p['component'],p['focuser'],'data'),(p['component'],r['filter'],'fluid'),(r['filter'],r['hex_cell'],'fluid')]:
                    if start not in modules or end not in modules or not any(e==dict(source=modules[start],target=modules[end],kind=kind) for e in a['connections']):
                        fail('$.projectors','actual declared mount, power, focusing and waste routes')
                if len(p['forms'])>1 and r['shaper'] is None:fail('$.projectors','actual shaping hardware for multiple output forms')
                if len({f['id'] for f in p['forms']})!=len(p['forms']):fail('$.forms','unique per-projector form IDs')
                for f in p['forms']:
                    if f['kind']!=p['category'] and not (p['category']=='weapon' and f['kind']=='shield'):
                        fail('$.forms','actual Armor/Shield output or Weapon output switching between melee and shield')
                    if f['governing']=='magic_handling':fail('$.forms','Magic Handling thresholds not yet executable in this body constructor')
                    if (f['kind']=='armor')!=(f['hands']==0) or f['kind']=='shield' and f['hands']!=1:
                        fail('$.forms','qualified ordinary armor/grip allocation')
                    if f['kind']=='weapon':
                        w=self.weapons.get(p['weapon']); profiles=self.characters[body]['profiles']
                        ref=next((x for x in profiles if x['id']==f['profile']),None)
                        if not w or w['owner']!=body or w['component']!=p['component'] or w['mp'] or w['damage_type']!='physical' or not ref or ref['kind']!='physical' or not 0<f['reach_feet']<=r['projection_range_feet']:
                            fail('$.forms','actual physical melee weapon and resolved conventional reference within projection range')
                        if size=='handheld' and f['hands']!=1:fail('$.forms','handheld projector only ordinary one-handed forms')
                    elif f['profile'] is not None or f['reach_feet']:
                        fail('$.forms','nonweapon forms grant no attack profile or reach')
                    if f['kind']!='armor' and f['armor']:fail('$.forms','only fitted armor grants AR; shields have finite HP')
                    self.forms[(p['id'],f['id'])]=deepcopy(f)
                if p['category']=='weapon':
                    if p['weapon'] in self.weapon_projectors:fail('$.projectors','one source weapon per actual emitter')
                    self.weapon_projectors[p['weapon']]=p['id']
                elif p['weapon'] is not None:fail('$.projectors','Armor/Shield projector is not a free weapon')
            if len(set(cids))!=len(cids) or used&set(cids):fail('$.rigs','no duplicate or shared functional projector/Mount/Focuser/support hardware')
            for cid in cids:
                c=self.components[cid]
                if cid not in a['component_ids'] or c['finished_weight']<=0 or c['quality']!=q or c['size']!=size or any(cid in other['component_ids'] for aid,other in self.assemblies.items() if aid!=r['assembly']):
                    fail('$.rigs','distinct positive-Weight same-Quality/size components in the actual equipped rig')
            used.update(cids)
        self.hardlight_states={p:dict(form=None,shield_hp=0,shield_epoch=None) for p in self.projectors}
        self.hardlight_orders={}; self.hardlight_context=None
        if sum(len(o['controls']) for o in data['orders'])>LIMITS['controls']:fail('$.orders','bounded total Hardlight control work')
        actual={c['id'] for c in self.components.values() if c['classification'].startswith('hardlight_')}
        if actual!={p['component'] for _,p in self.projectors.values()}:fail('$.rigs','every actual Hardlight projector must be bound exactly once')
        for o in data['orders']:
            key=(o['round'],o['body'])
            if key in self.hardlight_orders:fail('$.orders','one Hardlight control script per owner turn')
            for c in o['controls']:
                r=self.rig(c['rig'],o['body']);self.selection(r,c['selections'])
            self.hardlight_orders[key]=deepcopy(o)
        for m in self.metrics.values():m.update(hardlight_mp_spent=0,hardlight_controls=0,hardlight_upkeeps=0,hardlight_absorbed=0)
        self.initial['metrics']=deepcopy(self.metrics)

    def fresh(self):
        s=super().fresh();s.__class__=Session
        s.hardlight_states={p:dict(form=None,shield_hp=0,shield_epoch=None) for p in self.projectors}
        s.hardlight_context=None
        return s

    def rig(self, identifier, owner=None):
        r=self.rigs.get(identifier)
        if r is None or owner is not None and r['body']!=owner:fail('$.rig','actual owned Hardlight assembly')
        return r

    def selected_form(self, pid, states=None):
        st=(states or self.hardlight_states)[pid]
        return self.forms.get((pid,st['form']))

    def selection(self, r, selections):
        states=deepcopy(self.hardlight_states);seen=set()
        for x in selections:
            pid=x['projector']
            if pid in seen or pid not in self.projectors or self.projectors[pid][0]!=r['id']:fail('$.selections','unique actual installed projectors in the same assembly')
            seen.add(pid)
            if x['form'] is not None and (pid,x['form']) not in self.forms:fail('$.selections','supported actual projector form')
            states[pid]['form']=x['form']
        selected=[self.selected_form(p['id'],states) for p in r['projectors']]
        selected=[f for f in selected if f is not None]
        if sum(f['hands'] for f in selected)>r['available_hands'] or sum(f['kind']=='shield' for f in selected)>1:
            fail('$.selections','actual available grips and no unresolved duplicate shield stacking')
        stats=self.characters[r['body']]['stats']
        for f in selected:
            value=stats['weight_capacity' if f['governing']=='weight' else 'handling']
            if F(value)<F(f['minimum']):fail('$.selections','actual appropriate governing requirement for every active form')
        return states

    def rate(self, r, states=None):
        c=self.components[r['codex']]
        return sum((RATES[c['size']][c['quality']]*MULTIPLIERS[f['weight_class']]/3 for p in r['projectors'] if (f:=self.selected_form(p['id'],states)) is not None),F(0))

    def preview(self, identifier, selections=()):
        r=self.rig(identifier);states=self.selection(r,selections)
        return dict(rig=identifier,mp_per_round=float(self.rate(r,states)),
            projectors=[dict(id=p['id'],state=deepcopy(states[p['id']]),maximum_shield_hp=self.shield_max(r,f) if (f:=self.selected_form(p['id'],states)) and f['kind']=='shield' else None) for p in r['projectors']],
            policy=deepcopy(self.hardlight_scene['policy']))

    def shield_max(self, r, f):
        return floor(F(r['generalist_hp'])/(3 if f['weight_class']=='heavy' else 6))

    def pay_hardlight(self, r, amount, identifier):
        amount=F(amount)
        if not amount:return dict(committed=True,mp=0,escaped_hex=0)
        pid=r['hex_cell'];p=self.pools[pid]
        capture=max(F(0),1-F(max(0,self.components[r['codex']]['quality']-self.components[r['filter']]['quality']))/3)
        used=self.network.recharge_used[pid] if self.network.step==self.round else F(0)
        contained=max(F(0),min(amount*capture,F(p['capacity'])-sum(self.network.amounts[pid].values()),F(p['recharge'])-used))
        tx=self.network.execute(dict(id=identifier,step=self.round,actor=r['body'],reason='actual Hardlight upkeep and Hex',operations=[dict(kind='consume',pool=r['codex'],color=r['color'],amount=amount,waste=[dict(pool=pid,color='neutral',amount=contained)] if contained else [])]))
        if tx['committed']:
            self.metrics[r['body']]['mp_spent']+=float(amount);self.metrics[r['body']]['hardlight_mp_spent']+=float(amount)
        return dict(tx,mp=float(amount) if tx['committed'] else 0,mp_exact=[amount.numerator,amount.denominator] if tx['committed'] else [0,1],escaped_hex=float(amount-contained) if tx['committed'] else 0)

    def refresh_shields(self, r, states):
        epoch=(self.round,self.turns[r['body']])
        for p in r['projectors']:
            st=states[p['id']];f=self.selected_form(p['id'],states)
            if f and f['kind']=='shield':
                maximum=self.shield_max(r,f)
                if st['shield_epoch']!=epoch:st.update(shield_hp=maximum,shield_epoch=epoch)
                else:st['shield_hp']=min(st['shield_hp'],maximum)

    def control_hardlight(self,e):
        r=self.rig(e['rig'],e['actor']);body=r['body'];state=self.budget(body)
        if body not in self.open:fail('$.event','actual open owner turn')
        effects=self.effects(body)
        if not self.alive(body) or effects['stunned'] or effects['incapacitated'] or effects['binding_part']=='arm' or self.sleep[body]['severity']==2 or state['actions_remaining']<1:
            return dict(committed=False,reason='actual living capable operator, free arm and one shared action required')
        selected=self.selection(r,e['selections'])
        if all(selected[p['id']]['form']==self.hardlight_states[p['id']]['form'] for p in r['projectors']):return dict(committed=False,reason='no actual loadout change')
        before=self.rate(r);after=self.rate(r,selected)
        # Activation pays the first upkeep; an already active paid loadout pays
        # only positive increases this round. Deactivation gives no fuel refund.
        tx=self.pay_hardlight(r,max(F(0),after-before),e['id']+'_fuel')
        if not tx['committed']:return dict(committed=False,reason='complete shared fuel/discharge unavailable',transaction=tx)
        self.refresh_shields(r,selected);self.hardlight_states=selected
        updated=deepcopy(state);updated['actions_remaining']-=1;self.budgets[(self.round,body)]=updated
        self.metrics[body]['hardlight_controls']+=1
        return dict(committed=True,transaction=tx,budget_after=deepcopy(updated),loadout=self.preview(r['id']))

    def upkeep_hardlight(self,body):
        out=[]
        for r in self.rigs.values():
            if r['body']!=body or not self.rate(r):continue
            tx=self.pay_hardlight(r,self.rate(r),'hl_up_'+digest([self.round,body,r['id']]))
            if tx['committed']:
                self.refresh_shields(r,self.hardlight_states);self.metrics[body]['hardlight_upkeeps']+=1
            else:
                for p in r['projectors']:self.hardlight_states[p['id']]['form']=None
            out.append(dict(rig=r['id'],transaction=tx,ended=not tx['committed']))
        return out

    def profile(self,body,kind,source):
        p=deepcopy(super().profile(body,kind,source))
        pid=getattr(self,'weapon_projectors',{}).get(source)
        if pid and (f:=self.selected_form(pid)) and f['kind']=='weapon':p['range_feet']=min(p['range_feet'],f['reach_feet'],self.rigs[self.projectors[pid][0]]['projection_range_feet'])
        return p

    def interface(self,body,w=None):
        out=super().interface(body,w)
        for r in getattr(self,'rigs',{}).values():
            if r['body']!=body:continue
            f=next((f for p in r['projectors'] if (f:=self.selected_form(p['id'])) and f['kind']=='armor'),None)
            if f:
                worn=sum(g['armor'] for g in self.characters[body]['configuration']['build']['equipment'] if g['id'] in r['armor_equipment'])
                out['stats']['armor']+=max(0,f['armor']-worn)
        return out

    def attack(self,e):
        pid=self.weapon_projectors.get(e['weapon']);r=next((r for r in self.rigs.values() if r['body']==e['body']),None)
        if r and pid is None:return dict(committed=False,reason='rig owner requires a qualified Hardlight melee form; ordinary grip switching unsupported')
        original=None
        if pid:
            f=self.selected_form(pid)
            if f is None or f['kind']!='weapon':return dict(committed=False,reason='actual paid weapon projection required')
            original=self.weapons[e['weapon']];ref=next(p for p in self.characters[e['body']]['profiles'] if p['id']==f['profile'])
            self.weapons[e['weapon']]=dict(original,profile=f['profile'],inherent=ref['inherent_damage'],ap=ref['fixed_ap'])
        self.hardlight_context=self.weapons.get(e['weapon'],{}).get('damage_type')
        self.hardlight_absorption=None
        try:out=super().attack(e)
        finally:
            self.hardlight_context=None
            if original is not None:self.weapons[e['weapon']]=original
        out['hardlight_shield']=deepcopy(self.hardlight_absorption)
        return out

    def damage(self,target,amount,critical,rolls,structural=False,recheck=True):
        if not structural and getattr(self,'hardlight_context',None)=='physical':
            for r in self.rigs.values():
                if r['body']!=target:continue
                for p in r['projectors']:
                    f=self.selected_form(p['id']);st=self.hardlight_states[p['id']]
                    if f and f['kind']=='shield':
                        absorbed=min(max(0,amount),st['shield_hp']);st['shield_hp']-=absorbed;amount-=absorbed
                        self.metrics[target]['hardlight_absorbed']+=absorbed
                        self.hardlight_absorption=dict(projector=p['id'],absorbed=absorbed,remaining=st['shield_hp'],overflow=amount,per_hit_mp=0,experimental_order=self.hardlight_scene['policy']['shield'])
        return super().damage(target,amount,critical,rolls,structural=structural,recheck=recheck)

    def _resolve(self,e):
        if e['kind']=='hardlight_control':return self.control_hardlight(e)
        out=super()._resolve(e)
        if out['committed'] and e['kind']=='turn_start':
            out['hardlight_upkeep']=self.upkeep_hardlight(e['actor']);out['hardlight_controls']=[]
            o=self.hardlight_orders.get((self.round,e['actor']))
            for i,c in enumerate(o['controls'] if o else []):
                control=dict(c,kind='hardlight_control',id='hlc_'+digest([o,i]),actor=e['actor'],round=self.round)
                out['hardlight_controls'].append(self.resolve(control))
        return out

    def resolve(self,e):
        if e.get('kind')!='hardlight_control':
            out=super().resolve(e)
        else:
            check(e,EVENT,'$.event')
            if e['id'] in self.used or e['round']!=self.round or e['actor'] not in self.open:fail('$.event','unique ID and current open owner turn')
            self.used.add(e['id']);stage=deepcopy(self);out=stage._resolve(deepcopy(e))
            if out['committed']:self.__dict__.update(stage.__dict__)
        if out['committed']:
            for r in self.rigs.values():
                if not self.alive(r['body']):
                    for p in r['projectors']:self.hardlight_states[p['id']]['form']=None
        return dict(out,engine=ENGINE)

    def snapshot(self):
        out=super().snapshot()
        if hasattr(self,'hardlight_states'):out['hardlight']=dict(states=deepcopy(self.hardlight_states),policy=deepcopy(self.hardlight_scene['policy']))
        return out

def trial(template,data,seed,index,max_rounds,trace,pulse):
    s=copy(template);scenario=data['spatial']['encounter'];s.rolls=Rolls(seed,index,scenario['teams'])
    return encounter(s,scenario,seed,index,max_rounds,trace,pulse)

def prepare(plan):
    bounded(plan,PLAN);rows=[];work=0;size=len(canonical(plan).encode());budget=[LIMITS['construction_steps']]
    for case in plan['cases']:
        data=patch(plan['base'],case['changes']);s=Session(data,budget)
        if any(o['round']>plan['max_rounds'] for o in data['orders']):fail('$.orders','controls within declared study')
        base,bw=spatial_prepare(dict(plan,base=data['spatial'],cases=[dict(label=case['label'],changes=[])]))
        extra=plan['trials']*plan['max_rounds']*(len(s.projectors)*512+sum(len(o['controls']) for o in data['orders'])*1024)
        work+=bw+extra
        receipts=dict(base[0]['receipts'],hardlight_rigs=deepcopy(data['rigs']),hardlight_policy=deepcopy(data['policy']),unsupported=list(UNSUPPORTED))
        size+=len(canonical(receipts).encode())+131072+plan['trials']*128+plan['trace_trials']*(LIMITS['trace_bytes']+len(canonical(s.snapshot()).encode())+plan['max_rounds']*len(s.entities)*2048)
        rows.append(dict(label=case['label'],data=data,template=s,receipts=receipts))
    if len({c['label'] for c in plan['cases']})!=len(rows) or plan['trials']*len(rows)>LIMITS['encounters'] or work>plan['max_work'] or size>LIMITS['result_bytes']:
        fail('$.plan','unique bounded Hardlight cases, work, trials and stored results')
    return rows,work
