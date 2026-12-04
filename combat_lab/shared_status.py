"""Transactional shared Freeze/Binding/Sonic over the frozen body interface."""
from copy import deepcopy
from fractions import Fraction
from hashlib import sha256
from math import floor
from .engine import canonical
from .expressions import fail
from .engineering import named
from .character_rules import commit_action
from .body_interface import Session as BodySession,bounded,UNSUPPORTED as BODY_GAPS
from .hp_status import Statuses
from .spatial_schema import check
from .shared_status_schema import ENGINE,MILESTONE,LIMITS,SCENE,SCRIPT,EVENT

F=lambda x:Fraction(str(x))


class SharedStatuses(Statuses):
    def add(self,name,amount,basis,round_number,part=None):
        if name=='binding' and F(amount)>0 and not self.severity(name) and name in self.entries:
            self.entries[name]['part']=None
        return super().add(name,amount,basis,round_number,part)

    def reduce(self,name,amount,basis,clear=False):
        super().reduce(name,amount,basis,clear)
        if name=='binding' and not self.severity(name) and name in self.entries:self.entries[name]['part']=None

UNSUPPORTED=[s for s in BODY_GAPS if not s.startswith(('Sleep only:','Paired worker studies'))]+[
    'Shared Freeze/Binding/Sonic and existing Sleep only; Burning routing, emergency status Break, Barbed Binding and full medical Hex remain unsupported.',
    'Ordinary Binding spends actual prepared Frayed Stitches, one effective offensive MP each; Regalia creation/stock eligibility is not certified.',
    'Counter success is externally confirmed lawful intervention, not an invented escape/medical check formula.',
    'Shared copied applications/counters, body clocks, stationary blind location, unchanged initiative pressure and terminal-incapacitation outcomes are explicit tests.',
    'Unoccupied machine Sonic biology is unresolved and rejects; only actual selected acoustic inputs are scrambled.',
    'Geometry, shields, counter-pressure sources, groups and tactical selection remain unsupported; no free deafness cure or full-body attack ban at three PP.'
]


class Session(BodySession):
    def __init__(self,scene,budget=None):
        bounded(scene,SCENE);self.shared_scene=deepcopy(scene)
        super().__init__(scene['body'],budget)
        if len(set(scene['sonic_qualified']))!=len(scene['sonic_qualified']) or set(scene['sonic_qualified'])-set(self.entities):fail('$.sonic_qualified','unique real targets with confirmed applicable hearing/occupied susceptibility')
        self.condition_sources=named(deepcopy(scene['sources']),'$.sources')
        if set(self.condition_sources)&set(self.spells):fail('$.sources','distinct new condition/Sleep source identities')
        self.counters=named(deepcopy(scene['counters']),'$.counters')
        self.requirements={}
        for r in scene['requirements']:
            key=(r['kind'],r['id'])
            if key in self.requirements or not r['qualification_confirmed']:fail('$.requirements','unique confirmed actual capability requirements')
            if len(set(r['body_parts']))!=len(r['body_parts']) or len(set(r['operator_parts']))!=len(r['operator_parts']):fail('$.requirements','unique actual required body parts')
            self.requirements[key]=deepcopy(r)
        expected={('weapon',w) for w in self.weapons}|{('control',m) for m in self.machines}|{('recharge',m) for m in self.machines}|{('wake',e) for e in self.entities}
        expected|={('support',m) for m,v in self.machines.items() if v['hardening'] is not None}
        expected|={('function',f) for f in self.functions}|{('spell',s) for s in self.spells}|{('counter',c) for c in self.counters}
        expected|={('spell',s) for s,v in self.condition_sources.items() if v['kind']=='spell'}
        if set(self.requirements)!=expected:fail('$.requirements','exact requirements for every actual weapon, control, recharge, wake, support, function, spell and counter')
        self.frayed_ages={}
        for s in self.condition_sources.values():self.bind_source(s)
        for c in self.counters.values():self.bind_counter(c)
        self.conditions={e:SharedStatuses({'burning_upgrade':'preserve_test'}) for e in self.entities}
        for m in self.metrics.values():m['frayed_spent']=0
        self.initial['metrics']=deepcopy(self.metrics)

    def bind_source(self,s):
        if not s['qualification_confirmed']:fail('$.sources','confirmed actual source qualification')
        if s['kind']=='mounted':
            w=self.weapons.get(s['weapon']);body=s['body']
            if w is None or body not in self.machines or w['owner']!=body or self.components[w['component']]['classification']!='sonic_projector':fail('$.sources','actual mounted Sonic Projector')
            rates=self.ratings(w['component'])
            if F(rates.get('status_power',-1))!=F(s['power']) or rates.get('output_limit_test',-1)<s['power'] or not w['mp']:fail('$.sources','actual rated powered Sonic output')
            return
        actor=s['actor'];c=self.characters.get(actor);p=self.pools.get(s['pool'])
        profile=next((p for p in c['profiles'] if p['id']==s['profile']),None) if c else None
        permission=next((p for p in c['configuration']['build']['permissions'] if p['id']==s['permission']),None) if c else None
        if profile is None or profile['kind']!='magical' or permission is None or permission['kind']!='spell' or s['permission'] not in profile['permission_ids'] or 'damage' not in permission['effects']:fail('$.sources','actual learned/innate qualified offensive spell and profile')
        if p is None or p['owner']!=actor or s['pool'] not in self.entities[actor]['pool_ids'] or s['color'] not in p['colors']:fail('$.sources.pool','actual owned accessible compatible supply')
        if s['status']=='binding':
            cid=s['medium']
            if s['fuel']!='frayed_stitches' or s['delivery']!='pure' or cid is None or self.owners.get(cid)!=actor or self.components[cid]['classification']!='jester_draped':fail('$.sources.binding','ordinary pure Binding from actual owned Draped medium and Frayed offensive fuel')
            if p['unit']!='count' or p['kind']!='consumable' or self.roles[s['pool']]!='hardware' or s['color']!='neutral' or self.ratings(p['id']).get('frayed_stitches')!=1:fail('$.sources.binding','actual counted prepared Frayed supply; no MP substitution')
            if s['pool'] in self.frayed_ages and self.frayed_ages[s['pool']]!=s['charged_age_seconds']:fail('$.sources.binding','one actual charge age per shared Frayed stock')
            self.frayed_ages[s['pool']]=s['charged_age_seconds']
        elif s['fuel']!='personal_mp' or self.roles[s['pool']]!='personal' or p['unit']!='MP' or s['medium'] is not None or s['charged_age_seconds']!=0:fail('$.sources','personal spell MP and no unrelated Frayed/medium claims')
        if s['status']=='sonic' and s['damage_type']!='physical':fail('$.sources.sonic','physical Sonic damage, not armor-bypassing energy')

    def bind_counter(self,c):
        actor=c['actor'];char=self.characters.get(actor)
        permission=next((p for p in char['configuration']['build']['permissions'] if p['id']==c['permission']),None) if char else None
        if permission is None or 'utility' not in permission['effects'] or not c['qualification_confirmed']:fail('$.counters','actual qualified utility permission')
        cid=c['component']
        if c['effect']=='escape':
            if c['status']!='binding' or cid is not None or c['stock'] is not None or c['cost']:fail('$.counters.escape','ordinary confirmed self-escape; no invented supply or Barbed effect')
        else:
            kind='hearing_restoration' if c['effect']=='hearing' else 'rescue_tool'
            if cid is None or self.owners.get(cid)!=actor or self.components[cid]['classification']!=kind:fail('$.counters','actual owned named rescue/restoration tool')
            if c['effect']=='hearing' and (c['status']!='sonic' or permission['kind']!='tool' or not c['cost']):fail('$.counters.hearing','actual prepared magical hearing cure, not ordinary physical reduction')
            if c['effect']=='reduce' and c['status'] not in ('freeze','binding'):fail('$.counters.reduce','physical ice/thread rescue only')
        pid=c['stock']
        if pid is None:
            if c['cost']:fail('$.counters.stock','no charge without actual stock')
        else:
            p=self.pools.get(pid)
            if not c['cost'] or p is None or p['owner']!=actor or pid not in self.entities[actor]['pool_ids'] or p['kind']!='consumable' or p['unit']!='count' or 'neutral' not in p['colors']:fail('$.counters.stock','actual owned counted prepared supplies')

    def fresh(self):
        s=super().fresh();s.__class__=Session;s.conditions={e:SharedStatuses({'burning_upgrade':'preserve_test'}) for e in s.entities}
        return s

    def effects(self,e):
        basis=self.basis(e) if self.alive(e) else F(self.vitals[e]['maximum'])
        return self.conditions[e].effects(basis)

    def persistent_incapacitation(self,body):
        for e in {body,self.control_actor(body)}:
            if self.sleep[e]['severity']==2 or self.conditions[e].severity('freeze')==2 or self.conditions[e].severity('binding')==2:return True
        return False

    def temporary_disable(self,body):
        return any(self.effects(e)['stunned'] for e in {body,self.control_actor(body)}) or (body in self.machines and self.disabled(body))

    def interface(self,body,w=None):
        result=super().interface(body,w)
        if hasattr(self,'conditions'):
            effects=self.effects(body);operator=self.effects(self.control_actor(body));blind=effects['binding_part']=='eyes' or operator['binding_part']=='eyes'
            result['stats']['evasive_defense']+=effects['agility_penalty']
            if 'reflex' in result['stats']:result['stats']['reflex']+=effects['agility_penalty']
            if blind:
                for key in ('physical_accuracy','magical_accuracy'):
                    if key in result['stats']:result['stats'][key]-=4
        return result

    def requirement_block(self,key,actor,body):
        r=self.requirements[key]
        for e,parts in [(body,r['body_parts'])]+([(actor,r['operator_parts'])] if actor!=body else []):
            st=self.conditions[e];part=st.effects(self.basis(e) if self.alive(e) else F(self.vitals[e]['maximum']))['binding_part']
            if parts and (st.severity('binding')==2 or part in parts):return 'required actual body part is bound'
        if r['speech'] and (self.conditions[actor].severity('binding')==2 or self.effects(actor)['binding_part']=='mouth'):return 'actual speech-dependent capability is silenced'
        if r['sight'] and (self.effects(actor)['binding_part']=='eyes' or self.effects(body)['binding_part']=='eyes'):return 'actual visual detection required; a confirmed location does not restore sight'
        return None

    def event_capability(self,e):
        kind=e['kind'];actor=e['actor']
        if kind=='attack':return ('weapon',e['weapon']),e['body']
        if kind=='condition_attack':
            s=self.condition_sources.get(e['source'])
            if s is None:fail('$.source','actual condition source')
            return (('weapon',s['weapon']),s['body']) if s['kind']=='mounted' else (('spell',s['id']),s['actor'])
        if kind=='status_cast':return ('spell',e['source']),actor
        if kind=='condition_counter':return ('counter',e['counter']),actor
        if kind=='implant_use':return ('function',e['function']),actor
        if kind=='wake':return ('wake',actor),actor
        if kind in ('control','operate','activate'):return ('control',e['machine']),e['machine']
        return (kind,e['machine']),actor

    def resolve(self,e):
        check(e,EVENT,'$.event')
        if e['id'] in self.used or e['round']<self.round or e['actor'] not in self.entities:fail('$.event','unique IDs, monotonic clock, actual actor')
        if e['round']>self.round and self.open:fail('$.event','end open turns before advancing round')
        self.used.add(e['id']);self.round=e['round'];staged=deepcopy(self);result=staged._resolve(deepcopy(e))
        if result['committed']:self.__dict__.update(staged.__dict__)
        return dict(result,engine=ENGINE)

    def _resolve(self,e):
        actor=e['actor'];kind=e['kind'];before=dict(self.turns)
        if kind not in ('turn_start','turn_end'):
            if actor not in self.open:fail('$.event','actual open actor turn')
            if not self.alive(actor):return dict(committed=False,reason='actor defeated')
            key,body=self.event_capability(e)
            if key not in self.requirements or body not in self.entities:fail('$.event','actual qualified capability and body')
            escape=kind=='condition_counter' and e['counter'] in self.counters and self.counters[e['counter']]['effect']=='escape' and e['target']==actor
            for target in {actor,body}:
                effects=self.effects(target)
                if effects['stunned'] or effects['incapacitated'] and not (escape and self.conditions[target].severity('freeze')<2):return dict(committed=False,reason='affected controller/body stunned or incapacitated')
            if self.sleep[actor]['severity']==2 or self.sleep[body]['severity']==2:return dict(committed=False,reason='affected controller/body unconscious')
            blocked=self.requirement_block(key,actor,body)
            if blocked:return dict(committed=False,reason=blocked)
            if body in self.machines and kind in ('attack','condition_attack','operate','activate'):
                sensor=self.machines[body]['sensor']
                if self.components[sensor]['classification']=='acoustic_sensor' and self.effects(body)['acoustic_scrambled']:return dict(committed=False,reason='actual selected Acoustic Sensor scrambled; other modalities are not disabled')
            if kind=='condition_attack':return self.condition_attack(e)
            if kind=='condition_counter':return self.counter(e)
        result=super()._resolve(e)
        if result['committed']:
            for target,count in self.turns.items():
                if count>before[target]:self.conditions[target].start(self.round)
            # Frayed charge lifetime is 45 seconds. The required coarse clock
            # samples actions at six-second round starts; no subturn expiry claim.
            for pid,age in self.frayed_ages.items():
                if F(age)+6*(self.round-1)>=45:self.network.amounts[pid]={c:F(0) for c in self.network.amounts[pid]}
        return result

    def condition_attack(self,e):
        s=self.condition_sources[e['source']];actor=e['actor'];target=e['target'];mounted=s['kind']=='mounted';body=s['body'] if mounted else s['actor']
        if self.control_actor(body)!=actor or target not in self.entities or target==body:fail('$.condition_attack','actual controller, real body and distinct target')
        if not self.alive(body) or not self.alive(target) or not e['access_confirmed']:return dict(committed=False,reason='live bodies and confirmed lawful stationary contact required')
        if s['status']=='sonic' and target in self.machines and self.machine_states[target]['occupant'] is None:fail('$.sonic','unoccupied machine Sonic susceptibility unresolved')
        if s['status']=='sonic' and any(member not in self.shared_scene['sonic_qualified'] for member in (self.paired_bodies(target) if target in self.machines else [target])):fail('$.sonic','actual qualified Sonic susceptibility; hearingless/custom physiology is not assumed')
        if (s['status']=='binding')!=(e['binding_part'] is not None):fail('$.binding_part','exact one initial part for Binding only')
        cover=0
        for mid,state in self.machine_states.items():
            if state['occupant']==target and self.machines[mid]['closed_cockpit']:
                if self.vitals[mid]['hp']>self.vitals[mid]['maximum']/2:return dict(committed=False,reason='pilot has complete cover')
                cover=max(cover,self.policy['improved_cover'])
        w=self.weapons[s['weapon']] if mounted else None
        if mounted:
            state=self.machine_states[body];r=self.receipts[body]
            if not state['active'] or state['paid_round']!=self.round or state['offensive_round']==self.round or self.disabled(body):return dict(committed=False,reason='actual paid functioning body and unused offensive allowance required')
            if r['strength']<w['required_str'] or r['dexterity']<w['required_dex']:return dict(committed=False,reason='actual mounted handling unavailable')
        source=self.interface(body,w);receiver=self.interface(target);receiver['stats']['evasive_defense']+=cover
        profile=w['id'] if mounted else s['profile'];p=next(p for p in source['profiles'] if p['id']==profile)
        channel=floor(F(self.characters[actor]['attributes']['effective']['int'])*F(self.policy['channel_per_int'])) if not mounted else 0
        frayed=not mounted and s['fuel']=='frayed_stitches';cost=w['mp'] if mounted else s['cost']
        action=dict(id=e['id'],turn=self.round,actor=body,target=target,profile=profile,permission='hardware' if mounted else s['permission'],effect='damage',actions=e['actions'],geometry_confirmed=True,
            mana_source='external' if mounted or frayed else 'personal',mana_investment=cost,full_channel_limit=channel,minimum_one_mp_eligible=False,roll=e['roll'],confirmation=e['confirmation'])
        budget=self.budget(actor)
        if frayed:
            if F(s['charged_age_seconds'])+6*(self.round-1)>=45:return dict(committed=False,reason='prepared Frayed charge expired; no stock regeneration')
            if cost>(channel if e['actions']==2 else channel//2) or F(budget['personal_channel_used'])+cost>channel or budget.get('full_channel_limit',channel)!=channel:return dict(committed=False,reason='combined actual nominal Channel Limit exceeded')
        legality,after=commit_action(action,source,receiver,budget)
        if not legality['commitment_legal']:return dict(committed=False,reason='; '.join(legality['rejected_reasons']))
        basis=self.basis(target)
        binding_key=[s['actor'],s['profile'],s['medium']] if s['status']=='binding' else None
        if binding_key and legality['hit'] and legality['raw_damage']>0:
            members=self.paired_bodies(target) if target in self.machines else [target]
            for member in members:
                old=self.conditions[member].entries.get('binding')
                if old and (old['severity'] or self.round-old['refreshed']<3) and old.get('source_key',binding_key)!=binding_key:fail('$.binding','independent simultaneous Binding source bookkeeping unresolved')
        if mounted:
            operation=self.operation(body);tx=self.pay(body,cost*operation['mana_multiplier']*operation['piloting_multiplier'],e['id']+'_native');power=F(s['power'])*F(operation['performance'])
        else:
            tx=self.network.execute(dict(id=e['id']+'_fuel',step=self.round,actor=actor,reason='actual Frayed fuel' if frayed else 'actual personal condition spell MP',operations=[dict(kind='consume',pool=s['pool'],color=s['color'],amount=cost,waste=[])]));power=F(legality['raw_damage'])
        if not tx['committed']:return dict(committed=False,reason='actual condition fuel unavailable',transaction=tx)
        if frayed:after['personal_channel_used']+=cost;after['full_channel_limit']=channel;self.metrics[body]['frayed_spent']+=cost
        elif not mounted:self.metrics[body]['mp_spent']+=cost
        self.budgets[(self.round,actor)]=after;self.metrics[body]['attempts']+=1
        if mounted:self.machine_states[body]['offensive_round']=self.round
        applied=0;affected=[];status_result=None
        if legality['hit']:
            self.metrics[body]['hits']+=1;critical=2 if legality['critical_confirmed'] else 1
            if s['delivery']=='hybrid':
                kind='physical' if mounted else s['damage_type'];mitigation=max(0,receiver['stats']['armor']-(w['ap'] if mounted else p['fixed_ap'])) if kind=='physical' else receiver['stats']['energy_resistance']
                packet=max(0,floor(F(legality['raw_damage'])-F(mitigation)))*critical
                old=self.vitals[target]['hp'];owner=self.guard_owner(target);g=deepcopy(self.guards.get(owner,{}))
                self.damage(target,packet,legality['critical_confirmed'],e['stability_rolls'])
                reserve=max(F(0),F(g.get('remaining',0))-F(self.guards.get(owner,{}).get('remaining',0)))
                if g.get('state')=='dormant' and self.guards[owner]['state']=='broken':reserve=0
                applied=float(F(old-self.vitals[target]['hp'])+reserve);self.metrics[body]['damage']+=applied
            buildup=power*(F('1.5') if s['delivery']=='pure' else F('.5'))*critical
            affected=(self.paired_bodies(target) if target in self.machines else [target]) if buildup>0 else []
            for member in affected:
                status_result=self.conditions[member].add(s['status'],buildup,basis,self.round,e['binding_part'])
                if binding_key:self.conditions[member].entries['binding']['source_key']=list(binding_key)
        if mounted and self.machine_states[body]['mode']=='remote':self.command(body)
        return dict(committed=True,hit=legality['hit'],critical=legality['critical_confirmed'],damage_applied=applied,
            status_basis=float(basis),affected=affected,status=status_result,check=legality,transaction=tx,budget_after=deepcopy(after),frayed_spent=cost if frayed else 0)

    def counter(self,e):
        actor=e['actor'];target=e['target'];c=self.counters.get(e['counter'])
        if c is None or c['actor']!=actor or target not in self.entities:fail('$.counter','actual own counter and target')
        if not self.alive(target) or not e['access_confirmed']:return dict(committed=False,reason='live target and lawful counter access required')
        status=c['status'];state=self.conditions[target];budget=self.budget(actor)
        if c['effect']=='escape':
            if target!=actor or not state.severity('binding'):return dict(committed=False,reason='actual self-directed Binding escape only')
        elif c['effect']=='reduce' and (target==actor or self.entities[target]['team']!=self.entities[actor]['team']):fail('$.counter','ordinary proportional physical rescue requires an ally; self-escape is separate')
        if not state.severity(status) and not (status=='sonic' and state.deafened):return dict(committed=False,reason='no applicable active condition')
        if budget['actions_remaining']<1:return dict(committed=False,reason='one actual counter action required')
        tx=None
        if c['stock'] is not None:
            tx=self.network.execute(dict(id=e['id']+'_counter',step=self.round,actor=actor,reason='actual prepared counter supply',operations=[dict(kind='consume',pool=c['stock'],color='neutral',amount=c['cost'],waste=[])]))
            if not tx['committed']:return dict(committed=False,reason='actual counter supply unavailable',transaction=tx)
        after=deepcopy(budget);after['actions_remaining']-=1;self.budgets[(self.round,actor)]=after;affected=[];amount=F(0)
        if e['success_confirmed']:
            basis=self.basis(target);amount=basis/(4 if state.severity(status)==2 else 2)
            affected=self.paired_bodies(target)
            for member in affected:
                st=self.conditions[member]
                if c['effect']=='hearing':st.restore_hearing()
                else:st.reduce(status,amount,basis,clear=c['effect']=='escape')
        return dict(committed=True,success_confirmed=e['success_confirmed'],transaction=tx,affected=affected,
            reduction=float(amount) if c['effect']=='reduce' and e['success_confirmed'] else None,budget_after=deepcopy(after),check_scope='lawful intervention outcome confirmed by caller')

    def snapshot(self):
        out=super().snapshot();out['conditions']={e:s.snapshot() for e,s in self.conditions.items()};return out

    def receipts_report(self):
        out=super().receipts_report();out.update(shared_status_sources=deepcopy(self.shared_scene['sources']),capability_requirements=deepcopy(self.shared_scene['requirements']),unsupported=list(UNSUPPORTED));return out


def resolve_script(payload):
    bounded(payload,SCRIPT);s=Session(payload['scene']);trace=[s.resolve(e) for e in payload['events']]
    from .training_batch import source_provenance
    result=dict(engine=ENGINE,milestone=MILESTONE,configuration=deepcopy(payload),configuration_sha256=sha256(canonical(payload).encode()).hexdigest(),trace=trace,state=s.snapshot(),receipts=s.receipts_report(),unsupported=list(UNSUPPORTED),provenance=source_provenance())
    if len(canonical(result).encode())>1048576:fail('$','bounded shared-status response <=1 MiB')
    return result
