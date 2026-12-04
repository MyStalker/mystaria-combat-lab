"""Paid ordinary fire and proper-body ticks over the frozen shared-status kernel."""
from copy import deepcopy
from hashlib import sha256
from math import floor
from .engine import canonical
from .expressions import fail
from .engineering import named
from .character_rules import commit_action
from .shared_status import Session as SharedSession,SharedStatuses,F,UNSUPPORTED as SHARED_GAPS,bounded
from .shared_burning_schema import ENGINE,MILESTONE,SCENE,SCRIPT

UNSUPPORTED=[x for x in SHARED_GAPS if not x.startswith('Shared Freeze/Binding/Sonic and existing Sleep only;')]+[
    'Ordinary red fire and rated Flame Projectors only; named three-flame exceptions, elemental cross-status interactions and terrain are unsupported.',
    'Applicable occupied bodies tick independently against their own ordinary maximum HP and one conserved reserve; order/link expiry are explicit research policies.',
    'Actual material/body susceptibility, complete Craft qualification and rescue/water sufficiency are caller-confirmed, not certified from labels.',
    'Emergency status Break remains unsupported; no automatic status sacrifice, free reaction or manufactured Guard is added.',
    'Ongoing packets are reported at receivers, not assigned to an invented last attacker; full groups, medical/chronic Hex, spatial play and tactics remain unsupported.'
]


def guard_receipt(g):
    if g is None:return None
    remaining=F(g['remaining']);return dict(g,remaining=float(remaining),remaining_fraction=[remaining.numerator,remaining.denominator])


class Session(SharedSession):
    def __init__(self,scene,budget=None):
        bounded(scene,SCENE);super().__init__(scene['shared'],budget);self.burning_scene=deepcopy(scene)
        qualified=scene['burning_qualified']
        if len(set(qualified))!=len(qualified) or set(qualified)-set(self.entities):fail('$.burning_qualified','unique real bodies with confirmed applicable fire susceptibility')
        self.fire_sources=named(deepcopy(scene['sources']),'$.sources');self.fire_counters=named(deepcopy(scene['counters']),'$.counters')
        if set(self.fire_sources)&(set(self.condition_sources)|set(self.spells)) or set(self.fire_counters)&set(self.counters):fail('$.sources','distinct actual source/counter identities')
        expected={('spell',s['id']) for s in self.fire_sources.values() if s['kind']=='spell'}|{('counter',c) for c in self.fire_counters}
        actual=set()
        for r in scene['requirements']:
            key=(r['kind'],r['id'])
            if key in self.requirements or key in actual or not r['qualification_confirmed'] or any(len(set(r[k]))!=len(r[k]) for k in ('body_parts','operator_parts')):fail('$.requirements','unique qualified actual added capability requirements')
            actual.add(key);self.requirements[key]=deepcopy(r)
        if actual!=expected:fail('$.requirements','exact requirements for added spells and counters')
        for s in self.fire_sources.values():
            if not s['qualification_confirmed']:fail('$.sources','actual qualified ordinary fire source')
            if s['kind']=='spell':super().bind_source(s)
            else:
                w=self.weapons.get(s['weapon']);body=s['body']
                if w is None or body not in self.machines or w['owner']!=body or self.components[w['component']]['classification']!='flame_projector':fail('$.sources','actual owned Flame Projector')
                rates=self.ratings(w['component'])
                if F(rates.get('status_power',-1))!=F(s['power']) or F(rates.get('output_limit_test',-1))<F(s['power']) or not w['mp']:fail('$.sources','actual matching powered flame output')
        for c in self.fire_counters.values():self.bind_fire_counter(c)
        self.condition_sources.update(self.fire_sources);self.counters.update(self.fire_counters)
        self.conditions={e:SharedStatuses({'burning_upgrade':scene['policy']['upgrade_clock']}) for e in self.entities};self.tick_owners={}
        for m in self.metrics.values():m.update(burning_ticks=0,burning_packet_total=0)
        self.initial['metrics']=deepcopy(self.metrics)

    def bind_fire_counter(self,c):
        actor=c['actor'];char=self.characters.get(actor)
        permission=next((p for p in char['configuration']['build']['permissions'] if p['id']==c['permission']),None) if char else None
        if permission is None or 'utility' not in permission['effects'] or not c['qualification_confirmed']:fail('$.counters','actual qualified utility permission')
        cid=c['component'];kind='water_applicator' if c['effect']=='extinguish' else 'rescue_tool'
        if cid is None or self.owners.get(cid)!=actor or self.components[cid]['classification']!=kind:fail('$.counters','actual owned rescue or water equipment')
        pid=c['stock']
        if pid is None:
            if c['cost'] or c['effect']=='extinguish':fail('$.counters.stock','full dousing requires actual positive prepared water supply')
        else:
            p=self.pools.get(pid)
            if not c['cost'] or p is None or p['owner']!=actor or pid not in self.entities[actor]['pool_ids'] or p['kind']!='consumable' or p['unit']!='count' or 'neutral' not in p['colors']:fail('$.counters.stock','actual owned counted supply')
            if c['effect']=='extinguish' and self.ratings(pid).get('extinguishing_supply')!=1:fail('$.counters.stock','actual qualified prepared water, not an unrelated consumable')

    def fresh(self):
        s=super().fresh();s.__class__=Session;s.conditions={e:SharedStatuses({'burning_upgrade':s.burning_scene['policy']['upgrade_clock']}) for e in s.entities};s.tick_owners={};return s

    def resolve(self,e):
        from .spatial_schema import check
        from .shared_burning_schema import EVENT
        check(e,EVENT,'$.event')
        if e['id'] in self.used or e['round']<self.round or e['actor'] not in self.entities:fail('$.event','unique IDs, monotonic clock and actual actor')
        if e['round']>self.round and self.open:fail('$.event','end open turns before advancing round')
        self.used.add(e['id']);self.round=e['round'];stage=deepcopy(self);result=stage._resolve(deepcopy(e))
        if result['committed']:self.__dict__.update(stage.__dict__)
        return dict(result,engine=ENGINE)

    def pending_tick_bodies(self,actor):
        return sorted(body for body,owner in self.tick_owners.items() if owner==(self.round,actor))

    def tick_roll_bodies(self,actor):
        return [body for body in self.pending_tick_bodies(actor) if body in self.machines and self.alive(body) and
            (entry:=self.conditions[body].entries.get('burning')) and entry['severity'] and self.conditions[body].turn>=entry['next_tick']]

    def _resolve(self,e):
        before=dict(self.turns);actor=e['actor'];kind=e['kind']
        if kind=='turn_end':
            if actor not in self.open:fail('$.turn','actual open turn before any end damage')
            rolls={r['body']:r['rolls'] for r in e['tick_stability']}
            if len(rolls)!=len(e['tick_stability']) or set(rolls)!=set(self.tick_roll_bodies(actor)):fail('$.tick_stability','exact actual due mechanical body rolls, including possible Stability failures')
            ticks=[]
            for body in self.pending_tick_bodies(actor):
                if self.alive(body):
                    amount=self.conditions[body].end(self.vitals[body]['maximum'])
                    if amount:
                        hp=self.vitals[body]['hp'];owner=self.guard_owner(body);guard=guard_receipt(self.guards.get(owner))
                        stability=self.damage(body,amount,False,rolls.get(body,[20,20]))
                        self.metrics[body]['burning_ticks']+=1;self.metrics[body]['burning_packet_total']+=amount
                        ticks.append(dict(body=body,packet=amount,ordinary_hp_lost=hp-self.vitals[body]['hp'],
                            guard_owner=owner,guard_before=guard,guard_after=guard_receipt(self.guards.get(owner)),stability=stability))
                del self.tick_owners[body]
            result=super()._resolve(e);result['burning_ticks']=ticks;return result
        result=super()._resolve(e)
        if result['committed']:
            for body,count in self.turns.items():
                if count>before[body]:
                    if body in self.tick_owners:fail('$.turn','finish previous proper body turn before another controller advances it')
                    self.tick_owners[body]=(self.round,actor)
        return result

    def condition_attack(self,e):
        if e['source'] not in self.fire_sources:return super().condition_attack(e)
        s=self.fire_sources[e['source']];actor=e['actor'];target=e['target'];mounted=s['kind']=='mounted';body=s['body'] if mounted else s['actor']
        if self.control_actor(body)!=actor or target not in self.entities or target==body or e['binding_part'] is not None:fail('$.condition_attack','actual controller, real distinct target and no Binding part')
        if not self.alive(body) or not self.alive(target) or not e['access_confirmed']:return dict(committed=False,reason='live bodies and actual qualified stationary fire contact required')
        affected=self.paired_bodies(target) if target in self.machines else [target]
        if set(affected)-set(self.burning_scene['burning_qualified']):fail('$.burning_qualified','actual susceptible bodies; no inferred biological machine or fire immunity rule')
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
        channel=0 if mounted else floor(F(self.characters[actor]['attributes']['effective']['int'])*F(self.policy['channel_per_int']))
        cost=w['mp'] if mounted else s['cost']
        action=dict(id=e['id'],turn=self.round,actor=body,target=target,profile=profile,permission='hardware' if mounted else s['permission'],effect='damage',actions=e['actions'],geometry_confirmed=True,
            mana_source='external' if mounted else 'personal',mana_investment=cost,full_channel_limit=channel,minimum_one_mp_eligible=False,roll=e['roll'],confirmation=e['confirmation'])
        legality,after=commit_action(action,source,receiver,self.budget(actor))
        if not legality['commitment_legal']:return dict(committed=False,reason='; '.join(legality['rejected_reasons']))
        basis=self.basis(target)
        if mounted:
            operation=self.operation(body);tx=self.pay(body,cost*operation['mana_multiplier']*operation['piloting_multiplier'],e['id']+'_flame');power=F(s['power'])*F(operation['performance'])
        else:
            tx=self.network.execute(dict(id=e['id']+'_fire',step=self.round,actor=actor,reason='actual ordinary fire spell MP',operations=[dict(kind='consume',pool=s['pool'],color=s['color'],amount=cost,waste=[])]));power=F(legality['raw_damage'])
        if not tx['committed']:return dict(committed=False,reason='actual fire supply unavailable',transaction=tx)
        if not mounted:self.metrics[body]['mp_spent']+=cost
        self.budgets[(self.round,actor)]=after;self.metrics[body]['attempts']+=1
        if mounted:self.machine_states[body]['offensive_round']=self.round
        buildup=F(0);applied=0;status_results={}
        if legality['hit']:
            self.metrics[body]['hits']+=1;critical=2 if legality['critical_confirmed'] else 1
            if s['delivery']=='hybrid':
                packet=max(0,floor(F(legality['raw_damage'])-F(receiver['stats']['energy_resistance'])))*critical
                hp=self.vitals[target]['hp'];owner=self.guard_owner(target);guard=deepcopy(self.guards.get(owner,{}))
                self.damage(target,packet,legality['critical_confirmed'],e['stability_rolls'])
                reserve=max(F(0),F(guard.get('remaining',0))-F(self.guards.get(owner,{}).get('remaining',0)))
                if guard.get('state')=='dormant' and self.guards[owner]['state']=='broken':reserve=0
                applied=float(F(hp-self.vitals[target]['hp'])+reserve);self.metrics[body]['damage']+=applied
            # Burning does not incapacitate: preserve full outgoing status Power.
            buildup=power*(3 if s['delivery']=='pure' else 1)*critical
            if buildup>0:
                for member in affected:status_results[member]=self.conditions[member].add('burning',buildup,basis,self.round)
        if mounted and self.machine_states[body]['mode']=='remote':self.command(body)
        return dict(committed=True,hit=legality['hit'],critical=legality['critical_confirmed'],damage_applied=applied,buildup=float(buildup),
            status_basis=float(basis),affected=affected if buildup>0 else [],statuses=status_results,check=legality,transaction=tx,budget_after=deepcopy(after))

    def counter(self,e):
        if e['counter'] not in self.fire_counters:return super().counter(e)
        actor=e['actor'];target=e['target'];c=self.fire_counters[e['counter']]
        if c['actor']!=actor or target not in self.entities:fail('$.counter','actual own fire counter and real target')
        if not self.alive(target) or not e['access_confirmed']:return dict(committed=False,reason='live target and actual counter access required')
        state=self.conditions[target];entry=state.entries.get('burning');budget=self.budget(actor)
        if not entry or c['effect']=='reduce' and not entry['severity']:return dict(committed=False,reason='applicable real Burning or qualified accumulated fire required')
        if c['effect']=='reduce' and (actor==target or self.entities[actor]['team']!=self.entities[target]['team']):fail('$.counter','ordinary proportional fire rescue requires an ally; qualified dousing is separate')
        if budget['actions_remaining']<1:return dict(committed=False,reason='one actual counter action required')
        tx=None
        if c['stock'] is not None:
            tx=self.network.execute(dict(id=e['id']+'_water',step=self.round,actor=actor,reason='actual prepared qualified counter supply',operations=[dict(kind='consume',pool=c['stock'],color='neutral',amount=c['cost'],waste=[])]))
            if not tx['committed']:return dict(committed=False,reason='actual counter supply unavailable',transaction=tx)
        after=deepcopy(budget);after['actions_remaining']-=1;self.budgets[(self.round,actor)]=after;affected=[];amount=F(0)
        if e['success_confirmed']:
            basis=self.basis(target);amount=basis/(4 if entry['severity']==2 else 2);affected=self.paired_bodies(target)
            for member in affected:self.conditions[member].reduce('burning',amount if c['effect']=='reduce' else 0,basis,clear=c['effect']=='extinguish')
        return dict(committed=True,success_confirmed=e['success_confirmed'],transaction=tx,affected=affected,reduction=float(amount) if c['effect']=='reduce' and e['success_confirmed'] else None,budget_after=deepcopy(after),check_scope='lawful physical success and sufficient water confirmed by caller')

    def snapshot(self):
        out=super().snapshot();out['burning_turn_owners']={k:list(v) for k,v in self.tick_owners.items()};return out

    def receipts_report(self):
        out=super().receipts_report();out.update(burning_sources=deepcopy(self.burning_scene['sources']),burning_counters=deepcopy(self.burning_scene['counters']),burning_policy=deepcopy(self.burning_scene['policy']),burning_requirements=deepcopy(self.burning_scene['requirements']),unsupported=list(UNSUPPORTED));return out


def resolve_script(payload):
    bounded(payload,SCRIPT);s=Session(payload['scene']);trace=[s.resolve(e) for e in payload['events']]
    from .training_batch import source_provenance
    out=dict(engine=ENGINE,milestone=MILESTONE,configuration=deepcopy(payload),configuration_sha256=sha256(canonical(payload).encode()).hexdigest(),trace=trace,state=s.snapshot(),receipts=s.receipts_report(),unsupported=list(UNSUPPORTED),provenance=source_provenance())
    if len(canonical(out).encode())>1048576:fail('$','bounded Burning response <=1 MiB')
    return out
