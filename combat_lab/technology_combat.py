"""Transactional effects layered over the frozen powered-1 attack kernel.

This is stationary combat, not a spatial or machine-combat substitute. Every
attack/utility resolves on a private copy, so a late failure cannot spend stock,
fuel, channel, actions, target memory or containment on the live encounter.
"""
from copy import deepcopy
from fractions import Fraction
from hashlib import sha256
from math import floor

from .engine import canonical
from .expressions import fail, op
from .engineering import named
from .powered_combat import Session as PoweredSession
from .spatial_schema import check
from .hp_status import Statuses, threshold, exact
from .technology_combat_schema import SCENE, SCRIPT, EVENT, ENGINE, MILESTONE, LIMITS

UNSUPPORTED = [
    'Stationary sourced effects only: no spatial area, shields/interception, machine/control or anatomical certification.',
    'Status hybrid ordering, retained active buildup, scheduled-turn clocks, field critical/suppression, trapped attacks and channel coefficient are explicit test policies.',
    'No emergency status Shimmer Break, general Cleanse, Blindness/Cipherlight, Hex medical model, grenades or complete gadget catalogue.',
    'Green stabilization and White range ammunition require mechanical/spatial interfaces and reject here.',
    'No spell or martial-spell empowerment; enchantment-native reserves cannot fund this extension or capacitor transfers.',
    'Actual component ratings and learned utility permissions are declared sourced inputs, not automatic complete-recipe certification.'
]


def bounded(value, shape):
    if len(canonical(value).encode()) > LIMITS['payload_bytes']:
        fail('$', 'payload <=240000 bytes')
    check(value, shape, '$')


class Session:
    def __init__(self, scene, budget=None):
        bounded(scene, SCENE)
        self.scene = deepcopy(scene)
        self.kernel = PoweredSession(scene['kernel'], budget)
        k = self.kernel
        self.characters = k.characters
        if any(p['kind'] == 'magical' for c in self.characters.values() for p in c['profiles']):
            fail('$.scene.kernel.characters', 'physical technology profiles; spell-channel integration is not implemented')
        if scene['policy']['channel_per_int'] <= 0:
            fail('$.scene.policy.channel_per_int', 'positive explicit INT-only experimental coefficient')
        self.technology = {t['weapon']: deepcopy(t) for t in scene['technology']}
        if len(self.technology) != len(scene['technology']) or set(self.technology) != set(k.weapons):
            fail('$.scene.technology', 'exactly one technology binding per actual weapon')
        for wid, t in self.technology.items():
            w = k.weapons[wid]
            hardware = set(k.assemblies[w['assembly']]['component_ids']) | set(w['support'])
            if t['power_component'] not in hardware:
                fail('$.scene.technology.power_component', 'real equipped hardware')
            ratings = self.ratings(t['power_component'])
            if t['mode'] != 'direct' and ratings.get('status_power') != t['power']:
                fail('$.scene.technology.power', 'actual component status_power rating')
            if t['mode'] != 'direct' and ratings.get('output_limit_test',-1)<t['power']:
                fail('$.scene.technology.power','specialized output within actual declared hardware rating')
            if t['mode'].startswith('sonic') and k.components[t['power_component']]['classification'] != 'sonic_projector':
                fail('$.scene.technology', 'actual Sonic Projector')
            if t['mode'].startswith('disruptor') and k.components[t['power_component']]['classification'] != 'disruptor_emitter':
                fail('$.scene.technology', 'actual Disruptor Emitter')
            if t['mode'] != 'direct' and not w['draws']:
                fail('$.scene.technology', 'actual powered supply for specialized hardware')
        self.roles = {r['pool']: r['role'] for r in scene['pool_roles']}
        if len(self.roles) != len(scene['pool_roles']) or set(self.roles) != set(k.pools):
            fail('$.scene.pool_roles', 'one explicit reserve provenance per pool')
        for pid, role in self.roles.items():
            if (role == 'personal') != (k.pools[pid]['kind'] == 'personal_mana'):
                fail('$.scene.pool_roles', 'personal roles match actual personal reservoirs')
            if role == 'enchantment_native_only' and k.pools[pid]['unit'] != 'MP':
                fail('$.scene.pool_roles', 'enchantment reserve is an MP pool')
        self.fields = named(deepcopy(scene['fields']), '$.scene.fields')
        for f in self.fields.values():
            if f['owner'] not in k.characters or f['component'] not in k.components:
                fail('$.scene.fields', 'real owner and field component')
            owners = {a['owner'] for a in k.assemblies.values() if f['component'] in a['component_ids']}
            if owners != {f['owner']} or k.components[f['component']]['classification'] != f['kind']:
                fail('$.scene.fields', 'actual owned eligible magical field; physical matter, permanent enchantments and Shimmer are ineligible')
            ratings = self.ratings(f['component'])
            if any(ratings.get(key) != f[key] for key in ('hp','integrity','reinforcement')) or f['hp'] <= 0:
                fail('$.scene.fields', 'matching positive actual field durability/integrity ratings')
            f.update(suppressed_until=0)
        self.utilities = named(deepcopy(scene['utilities']), '$.scene.utilities')
        for u in self.utilities.values():
            if u['actor'] not in self.characters or u['component'] not in k.components or u['cost'] <= 0:
                fail('$.scene.utilities', 'actual actor/component and positive supply cost')
            actor = u['actor']
            permission = next((p for p in self.characters[actor]['configuration']['build']['permissions'] if p['id'] == u['permission']), None)
            owners = {a['owner'] for a in k.assemblies.values() if u['component'] in a['component_ids']}
            if owners != {actor} or permission is None or 'utility' not in permission['effects']:
                fail('$.scene.utilities', 'actual owned tool and learned utility permission')
            if u['effect']=='restore_hearing' and permission['kind']!='tool':
                fail('$.scene.utilities.permission','actual equipped magical hearing-restoration tool')
            if u['pool'] not in k.pools or u['pool'] not in k.entities[actor]['pool_ids']:
                fail('$.scene.utilities.pool', 'actual accessible utility supply')
            if u['color'] not in k.pools[u['pool']]['colors']:
                fail('$.scene.utilities.color', 'compatible actual supply')
            required = {'reduce':'rescue_tool','extinguish':'water_supply','restore_hearing':'hearing_restoration'}[u['effect']]
            if k.components[u['component']]['classification'] != required:
                fail('$.scene.utilities.component', 'actual '+required)
            if u['effect'] == 'reduce' and u['status'] not in ('freeze','binding'):
                fail('$.scene.utilities', 'ordinary ally physical rescue for Freeze or Binding only')
            if u['effect'] == 'extinguish' and u['status'] != 'burning' or u['effect'] == 'restore_hearing' and u['status'] != 'sonic':
                fail('$.scene.utilities.status', 'matching named counter')
        self.statuses = {eid: Statuses(scene['policy']) for eid in self.characters}
        self.open_turns = set()
        self.started = set()
        self.used = set()
        self.round = 0

    def ratings(self, cid):
        return {r['name']:r['value'] for r in self.kernel.components[cid]['ratings']}

    def fresh(self):
        # Reuse validated immutable construction. Re-running all M2 expressions
        # per trial would escape the plan's separate construction work budget.
        s=object.__new__(Session);s.__dict__=dict(self.__dict__)
        s.kernel=self.kernel.fresh();s.characters=s.kernel.characters
        s.statuses={e:Statuses(self.scene['policy']) for e in s.characters}
        s.fields={f['id']:dict(deepcopy(f),suppressed_until=0) for f in self.scene['fields']}
        s.open_turns=set();s.started=set();s.used=set();s.round=0
        return s

    def basis(self, eid):
        c = self.characters[eid]
        return threshold(self.kernel.states[eid]['hp'], c['stats']['max_hp'], c['hero'])

    def alive(self, eid):
        return self.kernel.alive(eid)

    def channel(self, actor):
        return floor(exact(self.characters[actor]['attributes']['effective']['int']) * exact(self.scene['policy']['channel_per_int']))

    def resolve(self, event):
        check(event, EVENT, '$.event')
        if event['id'] in self.used or event['round'] < self.round or event['actor'] not in self.characters:
            fail('$.event', 'unique event ID, nondecreasing rounds and real actor')
        if event['round'] > self.round and self.open_turns:
            fail('$.event.round', 'end all open turns before advancing the shared round')
        # Clock/identity use is not a resource transaction. Rejected commands cannot
        # be retried under the same ID to gain a second roll.
        self.used.add(event['id'])
        self.round=event['round']
        staged = deepcopy(self)
        result = staged._resolve(deepcopy(event))
        if result['committed']:
            self.__dict__.update(staged.__dict__)
        return dict(result, engine=ENGINE)

    def _resolve(self, e):
        self.round = e['round']
        actor = e['actor']; key = (self.round, actor); k = self.kernel
        if e['kind'] == 'turn_start':
            if key in self.started or any(a == actor for _, a in self.open_turns):
                fail('$.turn_start', 'one start per actual actor turn; prior turn ended')
            if not self.alive(actor):
                return dict(id=e['id'],committed=False,reason='actor defeated')
            self.started.add(key); self.open_turns.add(key)
            self.statuses[actor].start(self.round)
            return dict(id=e['id'],committed=True,effects=self.statuses[actor].effects(self.basis(actor)))
        if key not in self.open_turns:
            fail('$.event', 'actual open actor turn')
        if e['kind'] == 'turn_end':
            tick = self.statuses[actor].end(self.characters[actor]['stats']['max_hp'])
            if tick:
                self.tick_damage(actor, tick)
            self.open_turns.remove(key)
            return dict(id=e['id'],committed=True,burning_damage=tick,state=deepcopy(k.states[actor]))
        effects = self.statuses[actor].effects(self.basis(actor))
        if e['kind'] == 'counter':
            if effects['stunned']:
                return dict(id=e['id'],committed=False,reason='stunned')
            return self.counter(e, key, effects)
        if effects['incapacitated'] or effects['stunned']:
            return dict(id=e['id'],committed=False,reason='incapacitated or stunned')
        if e['kind'] == 'charge':
            if self.roles.get(e['source']) == 'enchantment_native_only':
                fail('$.event.source', 'enchantment reserve cannot fund capacitor delivery')
            return k.resolve(e)
        target=e['target']
        if target not in self.characters or target == actor or not self.alive(target):
            return dict(id=e['id'],committed=False,reason='invalid or defeated target')
        if e['weapon'] not in self.technology:
            fail('$.event.weapon', 'actual specialized weapon')
        t=self.technology[e['weapon']];w=k.weapons[e['weapon']]
        if set(t['required_parts']) & {effects['binding_part']} or effects['binding_part']=='eyes' or effects['trapped']:
            return dict(id=e['id'],committed=False,reason='required body part bound or trapped under explicit test policy')
        if w['actor'] != actor:
            fail('$.event.weapon', 'owned weapon')
        if e['power']=='powered' and any(self.roles[d['pool']] == 'enchantment_native_only' for d in w['draws']):
            fail('$.event', 'independent enchantment reserve cannot fund technological attack')
        full=self.channel(actor)
        if e['full_channel_limit'] != full:
            fail('$.event.full_channel_limit', 'derived INT-only channel '+str(full)+'; no caller inflation or trained channel')
        if e['minimum_one_mp_eligible']:
            fail('$.event.minimum_one_mp_eligible', 'minimum-one eligibility is not yet qualified for this extension')
        target_before=deepcopy(k.states[target]);basis=self.basis(target)
        breaks_before=k.metrics[target]['breaks']
        ammo=e.pop('ammunition',None);field_id=e.pop('field',None)
        mode=t['mode']
        if mode!='direct' and exact(t['power'])*exact((1,1.25,1.5,2)[e['overcharge']])>exact(self.ratings(t['power_component'])['output_limit_test']):
            return dict(id=e['id'],committed=False,reason='specialized Overcharge exceeds actual hardware output')
        field=None
        if mode.startswith('disruptor'):
            if field_id not in self.fields or self.fields[field_id]['owner'] != target:
                fail('$.event.field', 'actual eligible target field owned by target')
            field=self.fields[field_id]
            if field['hp'] <= 0:
                return dict(id=e['id'],committed=False,reason='field destroyed')
        elif field_id is not None:
            fail('$.event.field', 'field target only for Disruptor')
        original=deepcopy(w)
        if mode in ('sonic_pure','disruptor_breach','disruptor_interference'):
            w['damage']=0;w['after_hit']=[]
        ammo_power=0;ammo_tx=None;personal_extra=Fraction(0)
        if ammo:
            if mode != 'direct' or e['overcharge'] or t['native_enhancement'] or w['after_hit'] or w['memory_limit'] or e['power'] != 'powered':
                fail('$.event.ammunition', 'single supernatural attack enhancement; no Overcharge, martial spell, Vibro or other native rider')
            ammo_power,personal_extra,ammo_tx=self.ammunition(e,ammo,w)
            if not ammo_tx['committed']:
                return dict(id=e['id'],committed=False,reason='ammunition supply/stock unavailable',transaction=ammo_tx)
        tariff=k.number(w['tariff'],k.context(w,target,e),'$.weapon.tariff',[32768]) if e['power']=='powered' else 0
        native_personal=sum(exact(tariff)*exact(d['share']) for d in w['draws'] if self.roles[d['pool']]=='personal')
        state=k.budgets.get(key,dict(actions_remaining=2,offensive_used=False,personal_channel_used=0,charged=False))
        personal=native_personal+personal_extra
        if personal > (full if e['actions']==2 else floor(full/2)) or exact(state['personal_channel_used'])+personal > full:
            return dict(id=e['id'],committed=False,reason='combined native and ammunition personal Channel Limit exceeded')
        # Pressure modifies only the target's current defense, not immutable receipts.
        target_stats=k.characters[target]['stats'];old_defense=target_stats['evasive_defense']
        target_effects=self.statuses[target].effects(basis)
        target_stats['evasive_defense']+=target_effects['agility_penalty']
        result=k.resolve(e)
        target_stats['evasive_defense']=old_defense
        k.weapons[e['weapon']]=original
        if not result['committed']:
            return result
        if personal_extra:
            k.budgets[key]['personal_channel_used']=float(exact(k.budgets[key]['personal_channel_used'])+personal_extra)
            k.budgets[key]['full_channel_limit']=full
        result.update(ammunition_transaction=ammo_tx,status=None,field=None)
        if result['hit']:
            multiplier=2 if result['critical'] else 1
            if self.scene['policy']['hybrid_threshold']=='post_hit_test':
                basis=self.basis(target)
            if mode.startswith('sonic'):
                factor=Fraction(1,2) if mode=='sonic_hybrid' else Fraction(3,2)
                scale=(1,1.25,1.5,2)[e['overcharge']]
                result['status']=self.statuses[target].add('sonic',exact(t['power'])*factor*exact(scale)*multiplier,basis,self.round)
            elif mode=='disruptor_breach':
                critical=multiplier if self.scene['policy']['field_critical']=='double_test' else 1
                dealt=max(0,floor(exact(t['power'])*Fraction(3,2)*exact((1,1.25,1.5,2)[e['overcharge']])*critical-exact(field['reinforcement'])))
                before=field['hp'];field['hp']=max(0,field['hp']-dealt)
                result['field']=dict(id=field_id,damage=before-field['hp'],hp=field['hp'],overflow=0)
            elif mode=='disruptor_interference':
                # This inequality is a supplied experimental integrity contest,
                # not a newly inferred universal Dispel formula.
                success=result['roll']+t['power'] >= field['integrity']
                if success:field['suppressed_until']=self.round+1
                result['field']=dict(id=field_id,suppressed=success,until=field['suppressed_until'],contest='roll_plus_power_test')
            if ammo:
                kind=ammo['kind']
                if kind in ('inferno','frost','entanglement'):
                    name=dict(inferno='burning',frost='freeze',entanglement='binding')[kind]
                    result['status']=self.statuses[target].add(name,exact(ammo_power)*multiplier,basis,self.round,ammo.get('binding_part'))
                elif kind=='ruin':
                    er=k.context(original,target,e)['target.er']
                    extra=max(0,floor((exact(ammo_power)/2-exact(er))*multiplier))
                    old_applied=result['damage_applied']
                    k.states[target]=deepcopy(target_before)
                    k.metrics[target]['breaks']=breaks_before
                    combined=k.damage(target,result['normal_damage']*multiplier+extra)
                    k.metrics[actor]['damage']+=combined-old_applied
                    result['damage_applied']=combined
                    result['supplemental_damage']=extra
                elif kind=='lifeburst':
                    before=k.states[target]['hp'];maximum=k.characters[target]['stats']['max_hp']
                    k.states[target]['hp']=min(maximum,before+ammo_power)
                    result['healing']=k.states[target]['hp']-before
        result['target_before']=target_before;result['target_after']=deepcopy(k.states[target])
        result['budget_after']=deepcopy(k.budgets[key])
        return result

    def ammunition(self,e,a,w):
        k=self.kernel;actor=e['actor'];pid=a['funding'];stock=a['stock']
        if pid not in k.pools or stock not in k.pools or pid not in k.entities[actor]['pool_ids'] or stock not in k.entities[actor]['pool_ids']:
            fail('$.ammunition', 'actual accessible fuel and stock pools')
        if self.roles[pid]=='enchantment_native_only' or k.pools[pid]['unit']!='MP' or k.pools[stock]['kind']!='consumable':
            fail('$.ammunition', 'eligible mana and actual consumable stock; enchantment funding forbidden')
        if self.roles[pid]=='personal' and k.pools[pid]['owner']!=actor:
            fail('$.ammunition.funding','actual actor personal reservoir')
        if a['color'] not in k.pools[pid]['colors'] or 'neutral' not in k.pools[stock]['colors']:
            fail('$.ammunition', 'compatible fuel and neutral counted ammunition')
        cid=k.pool_components[stock];quality=k.components[cid]['quality']
        power=(25,50,100,150,200,250,292)[quality]
        if self.ratings(cid).get('payload_power')!=power:
            fail('$.ammunition.stock', 'actual quality-matched rated payload stock')
        if a['kind']=='entanglement' and 'binding_part' not in a:
            fail('$.ammunition.binding_part','explicit initial Binding target')
        if a['kind']!='entanglement' and 'binding_part' in a:
            fail('$.ammunition.binding_part','only Entanglement selects a Binding part')
        if k.stale(pid,self.round):
            return 0,Fraction(0),dict(committed=False,reason='stale capacitor')
        index=a['investment']-1;factor=(.5,1,1.5,2)[index]
        personal=self.roles[pid]=='personal';cost=(1,2,4,8)[index]*(1 if personal else 4)
        if a['kind']=='lifeburst':
            if a['investment']!=2:fail('$.ammunition.investment','fixed standard Lifeburst cost and healing')
            power=(20,40,85,135,175,225,265)[quality]
            w['damage']=0;w['after_hit']=[]
        elif a['kind'] in ('red_impact','black_destructive'):
            rate=.25 if a['kind']=='red_impact' else .5
            w['raw']=op('add',w['raw'],op('mul',{'ref':'profile.inherent'},rate,factor))
        elif a['kind']=='blue_precision':
            w['accuracy_bonus']=op('add',w['accuracy_bonus'],2*factor)
        if w['waste_pool'] is None:
            fail('$.ammunition', 'real waste containment required')
        count={'single':1,'burst':3,'concentrated_auto':5}[e['firing_mode']]
        # Ammo and native draws share the same exact ledger rate budget. The
        # enclosing event copy commits only when both transactions succeed.
        black=a['kind']=='black_destructive'
        waste=exact(cost)*(2 if black else 1)
        if black:
            w['hex_per_mp']*=2
        operations=[dict(kind='consume',pool=stock,color='neutral',amount=count,waste=[]),
            dict(kind='consume',pool=pid,color=a['color'],amount=cost,
                waste=[dict(pool=w['waste_pool'],color=w['waste_color'],amount=float(waste))])]
        tx=k.network.execute(dict(id=e['id']+'_ammo',step=self.round,actor=actor,reason='paid ammunition including misses',operations=operations))
        if tx['committed']:k.metrics[actor]['mp_spent']+=cost
        return power*factor if a['kind']!='lifeburst' else power,exact(cost) if personal else Fraction(0),tx

    def counter(self,e,key,effects):
        k=self.kernel;actor=e['actor'];target=e['target'];u=self.utilities.get(e['utility'])
        if u is None or u['actor']!=actor or target not in self.characters or not self.alive(target):
            fail('$.counter', 'owned qualified utility and living target')
        if effects['incapacitated'] and not (target==actor and u['effect']=='reduce' and u['status']=='binding'):
            return dict(id=e['id'],committed=False,reason='incapacitated actor cannot perform this counter')
        if u['effect']=='reduce' and target==actor:
            fail('$.counter', 'this physical rescue interface requires an ally; self-escape checks are not implemented')
        state=k.budgets.get(key,dict(actions_remaining=2,offensive_used=False,personal_channel_used=0,charged=False))
        if state['actions_remaining']<1:
            return dict(id=e['id'],committed=False,reason='no utility action remaining')
        if k.pools[u['pool']]['unit']=='MP':
            fail('$.counter', 'mana-funded cure channel/medical qualification is deferred; use actual counted prepared supplies')
        tx=k.network.execute(dict(id=e['id']+'_counter',step=self.round,actor=actor,reason='qualified rescue supply',
            operations=[dict(kind='consume',pool=u['pool'],color=u['color'],amount=u['cost'],waste=[])]))
        if not tx['committed']:
            return dict(id=e['id'],committed=False,transaction=tx)
        status=self.statuses[target];basis=self.basis(target)
        if u['effect']=='restore_hearing':status.restore_hearing()
        elif u['effect']=='extinguish':status.reduce('burning',0,basis,clear=True)
        else:status.reduce(u['status'],basis/(4 if status.severity(u['status'])==2 else 2),basis)
        state=deepcopy(state);state['actions_remaining']-=1;k.budgets[key]=state
        return dict(id=e['id'],committed=True,transaction=tx,status=status.snapshot())

    def tick_damage(self,target,amount):
        # Burning may use an existing active reserve, but never creates another
        # dormant emergency Break. Reuse ordinary routing after that distinction.
        state=self.kernel.states[target];before=state['hp']+state['reserve']
        used=min(state['hp'],amount);state['hp']-=used;remaining=amount-used
        if state['hp']==0 and state['guard']=='dormant':
            state['guard']='active'
            if self.scene['kernel']['policy']['guard_overflow']=='discard_test':remaining=0
        if state['guard']=='active':
            state['reserve']=max(0,state['reserve']-remaining)
            if not state['reserve']:state['guard']='depleted'
        return before-state['hp']-state['reserve']

    def snapshot(self):
        fields=deepcopy(self.fields)
        for f in fields.values():f['suppressed']=self.round<f['suppressed_until'] and f['hp']>0
        return dict(kernel=self.kernel.snapshot(),statuses={e:s.snapshot() for e,s in self.statuses.items()},
            fields=fields,open_turns=[list(k) for k in sorted(self.open_turns)])

    def receipts(self):
        return dict(kernel=self.kernel.receipts(),policy=deepcopy(self.scene['policy']),canonical_legality_certified=False)


def resolve_script(payload):
    bounded(payload,SCRIPT);s=Session(payload['scene'])
    trace=[s.resolve(e) for e in payload['events']]
    from .training_batch import source_provenance
    out=dict(engine=ENGINE,milestone=MILESTONE,configuration=deepcopy(payload),
        configuration_sha256=sha256(canonical(payload).encode()).hexdigest(),
        trace=trace,state=s.snapshot(),receipts=s.receipts(),unsupported=list(UNSUPPORTED),provenance=source_provenance())
    if len(canonical(out).encode())>LIMITS['result_bytes']:fail('$','bounded result; split script')
    return out
