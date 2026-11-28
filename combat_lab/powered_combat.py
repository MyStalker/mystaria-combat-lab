"""Reusable executable attack kernel joining M1 engineering/resources with M2.

Weapon families are validated expression/effect data, never Python callbacks.
Every mutable entity, weapon memory and resource pool has a stable independent ID.
"""
from copy import deepcopy
from fractions import Fraction
from math import ceil,floor
from hashlib import sha256

from .engine import canonical
from .expressions import Evaluator,fail,validate as expression
from .engineering import validate as engineering_validate,construction,ResourceNetwork,named,references
from .character_rules import construct,commit_action
from .spatial_schema import check
from .powered_schema import ENGINE,MILESTONE,LIMITS,SCENE,SCRIPT

UNSUPPORTED = [
    'Stationary direct-damage research only; geometry is an explicitly declared in-range fixture, not pathfinding, area coverage or a spatial substitute.',
    'Material/tempering/Quality, complete structural loads, catalogue prices and anatomy remain conditional on declared sourced construction requirements.',
    'Remote scanning, group scheduling, machine control, shields/barriers, full status lifecycles, special ammunition and mission recovery remain later milestones.',
    'Overflow at Guard activation, memory replacement, shared-round resource clock and capacitor stale-charge handling are explicit experimental policies.',
    'Containment overflow rejects the whole transaction only under the declared test policy; canon escaping Hex/exposure/environmental routing is not implemented.',
    'Components and pool ratings are bound and accounted, but caller provenance labels are not independently certified canon.'
]


def bounded(value,shape):
    if len(canonical(value).encode())>LIMITS['payload_bytes']:
        fail('$','payload <=240000 bytes')
    check(value,shape,'$')


class Session:
    def __init__(self,scene,budget=None):
        check(scene,SCENE,'$.scene')
        self.scene=deepcopy(scene);self.budget=budget if budget is not None else [LIMITS['construction_steps']]
        if scene['engineering']['transactions']:
            fail('$.scene.engineering.transactions','empty initial transaction list; use explicit executable events')
        entities,components,assemblies,pools=engineering_validate(scene['engineering'])
        self.engineering=construction(scene['engineering'],entities,components,assemblies)
        self.budget[0]-=self.engineering['expression_steps']
        if self.budget[0]<0 or not self.engineering['feasible']:
            fail('$.scene.engineering','feasible declared construction within shared budget')
        self.characters=named([construct(c,self.budget) for c in scene['characters']],'$.scene.characters')
        if set(entities)!=set(self.characters):
            fail('$.scene.engineering.entities','same unique entity IDs as constructed characters')
        for eid,e in entities.items():
            if e['kind']=='mechanical' or e['controller']!={'mode':'self','entity':eid} or e['hero']!=self.characters[eid]['hero']:
                fail('$.scene.engineering.entities','self-controlled biological/hybrid characters; machinery/control comes in M4')
        self.entities=entities;self.components=components;self.assemblies=assemblies
        self.pools=pools;self.pool_components={};self.gear_assemblies={}
        accounted=set();burdens={eid:0 for eid in entities};seen_component_links={}
        for link in scene['loadouts']:
            actor=link['actor'];key=(actor,link['equipment'])
            if actor not in self.characters or key in self.gear_assemblies:
                fail('$.scene.loadouts','one loadout link per declared actor/equipment')
            gear=next((g for g in self.characters[actor]['configuration']['build']['equipment'] if g['id']==link['equipment']),None)
            references(link['assemblies'],assemblies,'$.scene.loadouts.assemblies')
            selected=[assemblies[a] for a in link['assemblies']]
            if gear is None or any(a['owner']!=actor or a['governing']!=gear['governing'] for a in selected):
                fail('$.scene.loadouts','actual owner and governing equipment matching its assemblies')
            ids=set(cid for a in selected for cid in a['component_ids'])
            weight=sum(Fraction(str(components[c]['finished_weight'])) for c in ids)
            if weight!=Fraction(str(gear['burden'])):
                fail('$.scene.loadouts','equipment burden equals unique finished components, including hardware')
            for cid in ids:
                if cid in seen_component_links and seen_component_links[cid]!=key:
                    fail('$.scene.loadouts','shared physical components grouped in one equipment link; never charged twice')
                seen_component_links[cid]=key
            self.gear_assemblies[key]=set(link['assemblies']);accounted.update(link['assemblies'])
            if gear['governing']=='weight':burdens[actor]+=weight
        if accounted!=set(assemblies):fail('$.scene.loadouts','all engineering assemblies equipped and accounted')
        for actor,f in self.characters.items():
            gears=f['configuration']['build']['equipment']
            if {(actor,g['id']) for g in gears}-set(self.gear_assemblies):
                fail('$.scene.loadouts','every equipped item has a construction receipt')
            if sum(Fraction(str(g['burden'])) for g in gears if g['governing']=='weight')!=burdens[actor]:
                fail('$.scene.loadouts','one shared equipped Weight total')
        for link in scene['pool_components']:
            pid,cid=link['pool'],link['component']
            if pid not in pools or cid not in components or pid in self.pool_components or cid in self.pool_components.values():
                fail('$.scene.pool_components','one distinct real component per declared hardware resource pool')
            p,c=pools[pid],components[cid];ratings={r['name']:r['value'] for r in c['ratings']}
            if c['classification']!=p['kind'] or assemblies[next(a for a in assemblies if cid in assemblies[a]['component_ids'])]['owner']!=p['owner']:
                fail('$.scene.pool_components','matching actual component classification and owner')
            if any(ratings.get(k)!=p[k] for k in ('capacity','discharge','recharge')):
                fail('$.scene.pool_components','capacity/discharge/recharge equal actual component ratings')
            self.pool_components[pid]=cid
        for pid,p in pools.items():
            if p['kind']=='personal_mana':
                if pid in self.pool_components or p['capacity']>self.characters[p['owner']]['stats']['usable_personal_mp']:
                    fail('$.scene.pools','personal capacity bounded by actual eligible character mana, with no hardware component')
            elif pid not in self.pool_components:
                fail('$.scene.pool_components','every external supply, containment or consumable has actual hardware')
            if p['kind']=='capacitor' and any(c['amount'] for c in p['contents']):
                fail('$.scene.pools','capacitors initially empty; explicitly charge to establish the one-minute clock')
        for eid in self.characters:
            if sum(p['kind']=='personal_mana' and p['owner']==eid for p in pools.values())>1:
                fail('$.scene.pools','one real personal mana reservoir per character, with shared multicolor capacity')
        self.network=ResourceNetwork(pools,entities)
        self.weapons=named(scene['weapons'],'$.scene.weapons')
        self.memory_keys={wid:'component.'+w['memory_component'] if w['memory_limit'] and w['memory_component'] else 'weapon.'+wid for wid,w in self.weapons.items()}
        self.memories={key:[] for key in self.memory_keys.values()};self.uses=set();self.budgets={};self.charges={};self.round=0
        self.states={eid:dict(hp=f['stats']['max_hp'],reserve=f['stats']['max_reserve'],
            guard='dormant' if f['hero'] else 'absent',armor_loss=0,er_loss=0) for eid,f in self.characters.items()}
        self.metrics={eid:dict(damage=0,attempts=0,hits=0,breaks=0,mp_spent=0,fuel_failures=0,unpowered_attacks=0) for eid in entities}
        memory_policies={}
        for wid,w in self.weapons.items():
            if w['actor'] not in self.characters or w['assembly'] not in assemblies:
                fail('$.scene.weapons','known actor and actual assembly')
            actor=self.characters[w['actor']];profiles={p['id']:p for p in actor['profiles']}
            if w['profile'] not in profiles or w['assembly'] not in self.gear_assemblies.get((w['actor'],w['equipment']),set()):
                fail('$.scene.weapons','constructed profile and bound equipped assembly')
            if w['unpowered_profile'] is not None and (w['unpowered_profile'] not in profiles or profiles[w['unpowered_profile']]['kind']!='physical'):
                fail('$.scene.weapons.unpowered_profile','explicit compatible constructed physical fallback')
            if w['unpowered_profile'] is not None:
                fallback=profiles[w['unpowered_profile']]
                bodies=[components[c] for c in assemblies[w['assembly']]['component_ids'] if components[c]['classification']=='weapon_body']
                if not any(dict((r['name'],r['value']) for r in c['ratings']).get('inherent_damage')==fallback['inherent_damage'] and
                           dict((r['name'],r['value']) for r in c['ratings']).get('reference_ap')==fallback['fixed_ap'] for c in bodies):
                    fail('$.scene.weapons.unpowered_profile','rated actual physical body/AP for fallback, not a free substitute')
            if w['insufficient']=='unpowered' and w['unpowered_profile'] is None:
                fail('$.scene.weapons.insufficient','fallback design required for unpowered operation')
            references(w['support'],components,'$.scene.weapons.support')
            hardware=set(assemblies[w['assembly']]['component_ids'])|set(w['support'])
            if any(seen_component_links[c][0]!=w['actor'] for c in hardware):
                fail('$.scene.weapons.support','actual owner-supported hardware')
            references(w['required_classes'],set(c['classification'] for c in components.values()),'$.scene.weapons.required_classes')
            if set(w['required_classes'])-{components[c]['classification'] for c in hardware}:
                fail('$.scene.weapons.required_classes','all required modules physically present')
            cid=w['inherent_component']
            if cid not in hardware or dict((r['name'],r['value']) for r in components[cid]['ratings']).get('inherent_damage')!=profiles[w['profile']]['inherent_damage'] or dict((r['name'],r['value']) for r in components[cid]['ratings']).get('reference_ap')!=profiles[w['profile']]['fixed_ap']:
                fail('$.scene.weapons.inherent_component','exactly one actual rated inherent-damage component, no added body damage')
            named(w['parameters'],'$.scene.weapons.parameters')
            references(w['accepted_colors'],('red','blue','green','white','black','neutral'),'$.scene.weapons.accepted_colors')
            for draw in w['draws']:
                pid=draw['pool']
                if draw['share']<=0:fail('$.scene.weapons.draws','positive actual supply shares')
                if pid not in pools or pid not in entities[w['actor']]['pool_ids'] or pools[pid]['unit']!='MP' or draw['color'] not in pools[pid]['colors'] or draw['color'] not in w['accepted_colors']:
                    fail('$.scene.weapons.draws','actual accessible compatible MP supply')
                if pools[pid]['kind']=='personal_mana' and pools[pid]['owner']!=w['actor']:
                    fail('$.scene.weapons.draws','personal shaping belongs to the actual actor')
                if pid in self.pool_components and self.pool_components[pid] not in hardware:
                    fail('$.scene.weapons.draws','supply component included in actual supported hardware')
            if w['draws'] and sum(Fraction(str(d['share'])) for d in w['draws'])!=1:
                fail('$.scene.weapons.draws','declared supply shares sum exactly to one')
            if len({(d['pool'],d['color']) for d in w['draws']})!=len(w['draws']):
                fail('$.scene.weapons.draws','unique supply/color draws')
            if w['waste_pool'] is not None:
                pid=w['waste_pool']
                if pid not in pools or pools[pid]['kind']!='hex_cell' or pid not in entities[w['actor']]['pool_ids'] or w['waste_color'] not in pools[pid]['colors'] or self.pool_components[pid] not in hardware:
                    fail('$.scene.weapons.waste_pool','real accessible compatible containment hardware')
            if w['memory_limit']:
                cid=w['memory_component']
                if cid not in hardware or dict((r['name'],r['value']) for r in components[cid]['ratings']).get('memory_capacity',0)<w['memory_limit']:
                    fail('$.scene.weapons.memory_component','real rated controller memory, not an inferred Orb')
                policy=(w['assembly'],w['memory_limit'],w['replacement'])
                if cid in memory_policies and memory_policies[cid]!=policy:
                    fail('$.scene.weapons.memory_component','one consistent assembly/capacity/replacement policy per actual controller; multi-device allocation deferred')
                memory_policies[cid]=policy
            elif any(e['kind']=='remember' for e in w['after_hit']):
                fail('$.scene.weapons.memory_limit','actual memory required for remember effect')
            ctx=self.context(w,next(iter(self.characters)),dict(overcharge=0,firing_mode='single',actions=2))
            for key in ('tariff','operating_requirements','accuracy_bonus','ap','raw','damage'):
                expression(w[key],set(ctx),'$.scene.weapons.'+key)
            for effect in w['after_hit']:
                expression(effect['when'],set(ctx),'$.scene.weapons.after_hit.when')
                expression(effect['value'],set(ctx),'$.scene.weapons.after_hit.value')

    def fresh(self):
        """Share immutable construction, reset only encounter-local mutable state."""
        s=object.__new__(Session);s.__dict__=dict(self.__dict__)
        s.network=ResourceNetwork(self.pools,self.entities)
        s.memories={key:[] for key in self.memory_keys.values()};s.uses=set();s.budgets={};s.charges={};s.round=0
        s.states={eid:dict(hp=f['stats']['max_hp'],reserve=f['stats']['max_reserve'],
            guard='dormant' if f['hero'] else 'absent',armor_loss=0,er_loss=0) for eid,f in self.characters.items()}
        s.metrics={eid:dict(damage=0,attempts=0,hits=0,breaks=0,mp_spent=0,fuel_failures=0,unpowered_attacks=0) for eid in self.entities}
        return s

    def context(self,w,target,event):
        actor=self.characters[w['actor']];t=self.characters[target];s=self.states[target]
        profile=next(p for p in actor['profiles'] if p['id']==w['profile'])
        gear_ar=max(0,t['stats']['armor']-t['receipt']['effects']['armor']-s['armor_loss'])
        gear_er=max(0,t['stats']['energy_resistance']-t['receipt']['effects']['energy_resistance']-s['er_loss'])
        c={'profile.inherent':profile['inherent_damage'],'profile.attribute':profile['attribute_contribution'],
           'profile.training':profile['trained_damage'],'profile.ap':profile['fixed_ap'],
           'profile.raw':profile['raw_damage'],'target.max_hp':t['stats']['max_hp'],
           'actor.physical_accuracy':actor['stats']['physical_accuracy'],'actor.magical_accuracy':actor['stats']['magical_accuracy'],
           'target.hp':s['hp'],'target.reserve':s['reserve'],
           'target.armor':gear_ar+t['receipt']['effects']['armor'],
           'target.er':gear_er+t['receipt']['effects']['energy_resistance'],
           'target.equipment_armor':gear_ar,'target.equipment_er':gear_er,
           'memory.attuned':target in self.memories[self.memory_keys[w['id']]],
           'event.overcharge':event['overcharge'],'event.fire_mode':('single','burst','concentrated_auto').index(event['firing_mode']),
           'event.actions':event['actions'],'event.raw':0,'event.ap':0,'event.hit':False,'event.critical':False,'event.damage':0}
        c.update({'parameter.'+p['name']:p['value'] for p in w['parameters']})
        for cid in set(self.assemblies[w['assembly']]['component_ids'])|set(w['support']):
            c['component.'+cid+'.quality']=self.components[cid]['quality']
            for rating in self.components[cid]['ratings']:c['component.'+cid+'.rating.'+rating['name']]=rating['value']
        return c

    def eval(self,expr,ctx,path,budget):
        value=Evaluator(ctx,budget=budget).evaluate(expr,path)
        if type(value) not in (int,float,bool):fail(path,'bounded numeric/Boolean result')
        return value

    def number(self,expr,ctx,path,budget):
        value=self.eval(expr,ctx,path,budget)
        if type(value) is bool or not 0<=value<=1e9:fail(path,'nonnegative numeric result <=1e9')
        return value

    def stale(self,pool,round_number):
        return pool in self.charges and bool(sum(self.network.amounts[pool].values())) and (round_number-self.charges[pool])*self.scene['policy']['seconds_per_round']>=60

    def alive(self,eid):
        s=self.states[eid]
        return s['hp']>0 or s['guard']=='active' and s['reserve']>0

    def resolve(self,event):
        if event['id'] in self.uses or event['round']<self.round or event['actor'] not in self.characters:
            fail('$.events','unique IDs, nondecreasing rounds and known actors')
        self.uses.add(event['id']);self.round=event['round'];actor=event['actor']
        key=(self.round,actor)
        state=self.budgets.get(key,dict(actions_remaining=2,offensive_used=False,personal_channel_used=0,charged=False))
        if not self.alive(actor):return dict(id=event['id'],committed=False,reason='actor defeated')
        if event['kind']=='charge':
            return self.charge(event,state,key)
        wid=event['weapon'];target=event['target']
        if wid not in self.weapons or target not in self.characters or self.weapons[wid]['actor']!=actor or target==actor:
            fail('$.events','known owned weapon and distinct declared target')
        if not self.alive(target):return dict(id=event['id'],committed=False,reason='target defeated')
        w=self.weapons[wid];powered=event['power']=='powered'
        if not powered and w['unpowered_profile'] is None:
            return dict(id=event['id'],committed=False,reason='design has no unpowered operation')
        budget=[LIMITS['effect_steps']];ctx=self.context(w,target,event)
        tariff=self.number(w['tariff'],ctx,'$.weapon.tariff',budget) if powered else 0
        if powered and type(self.eval(w['operating_requirements'],ctx,'$.weapon.operating_requirements',budget)) is not bool:
            fail('$.weapon.operating_requirements','Boolean result')
        if powered and not self.eval(w['operating_requirements'],ctx,'$.weapon.operating_requirements',budget):
            return dict(id=event['id'],committed=False,reason='actual operating/output requirements failed')
        if tariff and not w['draws'] or tariff*w['hex_per_mp'] and w['waste_pool'] is None:
            fail('$.weapon','real supply and containment for operating expenditure')
        failed_power=None
        def commitment(use_power):
            profile_id=w['profile'] if use_power else w['unpowered_profile']
            f=dict(self.characters[actor]);f['profiles']=[dict(p) for p in f['profiles']]
            profile=next(p for p in f['profiles'] if p['id']==profile_id)
            if use_power:
                bonus=self.eval(w['accuracy_bonus'],ctx,'$.weapon.accuracy_bonus',budget)
                if type(bonus) not in (int,float) or abs(bonus)>1e9:fail('$.weapon.accuracy_bonus','bounded signed numeric bonus')
                profile['accuracy_bonus']+=bonus
            personal=sum(Fraction(str(tariff))*Fraction(str(d['share'])) for d in w['draws'] if self.pools[d['pool']]['kind']=='personal_mana') if use_power else Fraction(0)
            action=dict(id=event['id'],turn=event['round'],actor=actor,target=target,profile=profile_id,
                permission=profile['permission_ids'][0],effect='damage',actions=event['actions'],geometry_confirmed=True,
                mana_source='personal' if personal else 'external' if tariff and use_power else 'none',
                mana_investment=float(personal) if personal else tariff if use_power else 0,
                full_channel_limit=event['full_channel_limit'],minimum_one_mp_eligible=event['minimum_one_mp_eligible'],
                roll=event['roll'],confirmation=event['confirmation'])
            return commit_action(action,f,self.characters[target],state)
        legality,next_state=commitment(powered)
        if not legality['commitment_legal']:return dict(id=event['id'],committed=False,reason='; '.join(legality['rejected_reasons']))
        def preview(use_power,check_result):
            pid=w['profile'] if use_power else w['unpowered_profile']
            p=next(p for p in self.characters[actor]['profiles'] if p['id']==pid)
            ap=self.number(w['ap'],ctx,'$.weapon.ap',budget) if use_power else p['fixed_ap']
            raw=self.number(w['raw'],ctx,'$.weapon.raw',budget) if use_power else p['raw_damage']
            context=dict(ctx,**{'event.ap':ap,'event.raw':raw,'event.hit':check_result['hit'],
                                'event.critical':check_result['critical_confirmed']})
            normal=0;effects=[]
            if check_result['hit']:
                normal=floor(self.number(w['damage'],context,'$.weapon.damage',budget) if use_power else
                             max(0,raw-max(0,ctx['target.armor']-ap)))
                context['event.damage']=normal*(2 if check_result['critical_confirmed'] else 1)
                if use_power:
                    for effect in w['after_hit']:
                        when=self.eval(effect['when'],context,'$.weapon.after_hit.when',budget)
                        if type(when) is not bool:fail('$.weapon.after_hit.when','Boolean result')
                        if when:effects.append((effect['kind'],self.number(effect['value'],context,'$.weapon.after_hit.value',budget)))
            return ap,raw,normal,effects
        # No runtime formula or effect may fail after an operating payment commits.
        ap,raw,normal,effects=preview(powered,legality)
        transaction=None
        if powered and tariff:
            operations=[]
            stale=any(self.stale(d['pool'],self.round) for d in w['draws'])
            for d in w['draws']:
                amount=Fraction(str(tariff))*Fraction(str(d['share']))
                operations.append(dict(kind='consume',pool=d['pool'],color=d['color'],amount=amount,waste=[]))
            if w['waste_pool'] is not None:
                operations[0]['waste']=[dict(pool=w['waste_pool'],color=w['waste_color'],amount=Fraction(str(tariff))*Fraction(str(w['hex_per_mp'])))]
            transaction=(dict(id=event['id'],committed=False,failure_reason='capacitor charge stale after one minute',entries=[]) if stale else
                self.network.execute(dict(id=event['id'],step=self.round,actor=actor,reason='powered attack including misses',operations=operations)))
            if not transaction['committed']:
                self.metrics[actor]['fuel_failures']+=1;failed_power=transaction
                if w['insufficient']!='unpowered':return dict(id=event['id'],committed=False,reason='power/containment unavailable',transaction=transaction)
                powered=False;tariff=0;legality,next_state=commitment(False)
                if not legality['commitment_legal']:return dict(id=event['id'],committed=False,reason='fallback is not legal',failed_power=failed_power)
                ap,raw,normal,effects=preview(False,legality)
        self.budgets[key]=next_state
        self.metrics[actor]['attempts']+=1
        self.metrics[actor]['mp_spent']=float(Fraction(str(self.metrics[actor]['mp_spent']))+Fraction(str(tariff)))
        self.metrics[actor]['unpowered_attacks']+=int(not powered)
        profile_id=w['profile'] if powered else w['unpowered_profile']
        profile=next(p for p in self.characters[actor]['profiles'] if p['id']==profile_id)
        memory_before=list(self.memories[self.memory_keys[wid]]);target_before=deepcopy(self.states[target])
        applied=0
        if legality['hit']:
            self.metrics[actor]['hits']+=1
            damage=normal*(2 if legality['critical_confirmed'] else 1)
            applied=self.damage(target,damage)
            losses=dict(armor_loss=0,er_loss=0)
            for kind,value in effects:
                if kind=='remember' and value:
                    memory=self.memories[self.memory_keys[wid]]
                    if target not in memory and (len(memory)<w['memory_limit'] or w['replacement']=='oldest'):
                        if len(memory)>=w['memory_limit']:memory.pop(0)
                        memory.append(target)
                elif kind in losses:
                    available=ctx['target.equipment_armor' if kind=='armor_loss' else 'target.equipment_er']
                    loss=min(value,max(0,available-losses[kind]));losses[kind]+=loss;self.states[target][kind]+=loss
        self.metrics[actor]['damage']+=applied
        return dict(id=event['id'],round=self.round,actor=actor,target=target,weapon=wid,committed=True,
            powered=powered,fallback=failed_power is not None,failed_power=failed_power,transaction=transaction,
            hit=legality['hit'],critical=legality['critical_confirmed'],attack_bonus=legality['attack_bonus'],
            roll=event['roll'],confirmation=event['confirmation'],defense_target=legality['defense_target'],
            baseline_ap=profile['fixed_ap'],effective_ap=ap,raw_damage=raw,normal_damage=normal,
            damage_applied=applied,memory_before=memory_before,memory_after=list(self.memories[self.memory_keys[wid]]),
            target_before=target_before,target_after=deepcopy(self.states[target]),budget_after=deepcopy(next_state))

    def damage(self,target,amount):
        s=self.states[target];f=self.characters[target];before=s['hp']+s['reserve']
        if s['guard']=='dormant' and amount>=ceil(Fraction(51,100)*(f['stats']['max_hp']+f['stats']['max_reserve'])):
            s.update(guard='broken',reserve=0);self.metrics[target]['breaks']+=1;return 0
        used=min(s['hp'],amount);s['hp']-=used;remaining=amount-used
        if s['hp']==0 and s['guard']=='dormant':
            s['guard']='active'
            if self.scene['policy']['guard_overflow']=='discard_test':remaining=0
        if s['guard']=='active':
            s['reserve']=max(0,s['reserve']-remaining)
            if s['reserve']==0:s['guard']='depleted'
        return before-s['hp']-s['reserve']

    def charge(self,event,state,key):
        source,target=event['source'],event['target'];actor=event['actor']
        if source not in self.pools or target not in self.pools or source==target or self.pools[target]['kind']!='capacitor' or self.pools[source]['unit']!='MP':
            fail('$.events.charge','real MP source and distinct actual capacitor')
        for pid in (source,target):
            if pid not in self.entities[actor]['pool_ids'] or event['color'] not in self.pools[pid]['colors']:
                fail('$.events.charge','accessible compatible resource pools')
        if self.pools[source]['kind']=='personal_mana':
            fail('$.events.charge','personal charging/Channel Limit transfer interface deferred; use actual external supply')
        if self.pools[source]['kind']=='capacitor':
            fail('$.events.charge','capacitor-to-capacitor charge-age routing deferred; transfer must not refresh expiry')
        if state['charged'] or state['actions_remaining']<1 or self.stale(source,self.round) or self.stale(target,self.round):
            return dict(id=event['id'],committed=False,reason='charge action/one-charge-per-turn/stale capacitor restriction')
        empty=not sum(self.network.amounts[target].values())
        t=self.network.execute(dict(id=event['id'],step=self.round,actor=actor,reason='capacitor transfer; not consumption',
            operations=[dict(kind='transfer',source=source,target=target,color=event['color'],amount=event['amount'])]))
        if t['committed']:
            state=deepcopy(state);state['actions_remaining']-=1;state['charged']=True;self.budgets[key]=state
            if empty and event['amount']:self.charges[target]=self.round
        return dict(id=event['id'],round=self.round,committed=t['committed'],transaction=t,budget_after=deepcopy(state))

    def snapshot(self):
        return dict(entities=deepcopy(self.states),memories=deepcopy(self.memories),resources=self.network.snapshot(),
            capacitor_clocks={pid:dict(first_charge_round=r,stale=self.stale(pid,self.round)) for pid,r in self.charges.items()},
            metrics=deepcopy(self.metrics))

    def receipts(self):
        return dict(construction=deepcopy(self.engineering),characters=deepcopy(list(self.characters.values())),
                    canonical_legality_certified=False)


def resolve_script(payload):
    bounded(payload,SCRIPT);s=Session(payload['scene']);named(payload['events'],'$.events')
    traces=[s.resolve(e) for e in payload['events']]
    from .training_batch import source_provenance
    result=dict(engine=ENGINE,milestone=MILESTONE,configuration=deepcopy(payload),
        configuration_sha256=sha256(canonical(payload).encode()).hexdigest(),receipts=s.receipts(),
        trace=traces,state=s.snapshot(),unsupported=list(UNSUPPORTED),provenance=source_provenance())
    if len(canonical(result).encode())>LIMITS['result_bytes']:fail('$','bounded result size; split scripted sequence')
    return result
