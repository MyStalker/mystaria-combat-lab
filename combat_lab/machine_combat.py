"""Current machine durability, control and resource transactions.

Machines are module receipts, never manufactured M2 characters. The M2 action
checker receives only a transient combat interface with real mechanical output
and one selected source of purchased training. Historical engines are untouched.
"""
from copy import deepcopy
from fractions import Fraction
from math import ceil,floor
from hashlib import sha256

from .engine import canonical
from .expressions import fail
from .engineering import validate as validate_engineering,construction,ResourceNetwork,named,references
from .character_rules import construct,commit_action,marginal
from .machine_construction import evaluate as machine_receipt,integration,structure_check
from .spatial_schema import check
from .machine_combat_schema import ENGINE,MILESTONE,LIMITS,SCENE,SCRIPT,EVENT

UNSUPPORTED=[
    'Stationary serial damage/control only; no spatial access, hatch-grapple procedure, shields or area interception is inferred.',
    'Occupied-shell and direct-pilot status sharing, implants, full medical Hex, turret/squad orders, rogue Prismind turns and N-actor scheduling remain unsupported.',
    'Complete recipes, attachment/cockpit geometry, learned Craft qualification and final prices are not certified.',
    'Integration output scope, serial Guard/Break routing, reserve fractions, structural rounding, simultaneous checks and Stability timing/damage are explicit test policies.',
    'Hex uses exact fractional environment-only accounting; whole-particle rounding and absorbed medical exposure are not silently approximated.',
    'Hardening tariffs/qualification and improved cover remain declared experiments; missing canonical ladders are not invented.'
]


def F(x):return Fraction(str(x))


def bounded(value,shape):
    if len(canonical(value).encode())>LIMITS['payload_bytes']:fail('$','bounded machine-combat request <=240000 bytes')
    check(value,shape,'$')


class Session:
    def __init__(self,scene,budget=None):
        bounded(scene,SCENE);self.scene=deepcopy(scene);scene=self.scene;self.policy=scene['policy']
        if scene['engineering']['transactions']:fail('$.engineering.transactions','empty initial transactions; use executable events')
        self.entities,self.components,self.assemblies,self.pools=validate_engineering(scene['engineering'])
        self.construction=construction(scene['engineering'],self.entities,self.components,self.assemblies)
        if not self.construction['feasible']:fail('$.engineering','feasible actual declared construction')
        budget=budget if budget is not None else [LIMITS['construction_steps']]
        budget[0]-=self.construction['expression_steps']
        self.characters=named([construct(c,budget) for c in scene['characters']],'$.characters')
        self.machines=named(deepcopy(scene['machines']),'$.machines')
        if set(self.characters)&set(self.machines) or set(self.entities)!=set(self.characters)|set(self.machines):
            fail('$.entities','distinct exact character and mechanical entity identities')
        if len(self.entities)>LIMITS['entities']:fail('$.entities','at most 16 total entities')
        self.network=ResourceNetwork(self.pools,self.entities)
        self.roles={r['pool']:r['role'] for r in scene['pool_roles']}
        if len(self.roles)!=len(scene['pool_roles']) or set(self.roles)!=set(self.pools):fail('$.pool_roles','one reserve provenance per actual pool')
        for pid,p in self.pools.items():
            if (self.roles[pid]=='personal')!=(p['kind']=='personal_mana'):fail('$.pool_roles','actual personal provenance')
            if p['kind']=='personal_mana' and (p['owner'] not in self.characters or p['capacity']>self.characters[p['owner']]['stats']['usable_personal_mp']):
                fail('$.pools','real body mana within its constructed capacity')
        if any(sum(p['kind']=='personal_mana' and p['owner']==eid for p in self.pools.values())>1 for eid in self.characters):
            fail('$.pools','one actual personal reservoir per body')
        self.owners={}
        for aid,a in self.assemblies.items():
            for cid in a['component_ids']:self.owners[cid]=a['owner']
        for pid,p in self.pools.items():
            if p['kind']=='personal_mana':continue
            if self.owners.get(pid)!=p['owner'] or self.components[pid]['classification']!=p['kind']:
                fail('$.pools','nonpersonal pools use the ID of their actual accounted hardware component')
            if any(F(p[k])!=F(self.ratings(pid).get(k,-1)) for k in ('capacity','discharge','recharge')):
                fail('$.pools','actual matching hardware reservoir ratings')
        self.bind_loadouts(scene['loadouts'])
        self.minds=named(deepcopy(scene['minds']),'$.minds')
        for mind in self.minds.values():
            if mind['teacher'] not in self.characters or mind['component'] not in self.components or self.components[mind['component']]['classification']!='prismind_orb':
                fail('$.minds','real instructor and actual Prismind-hosting Orb')
            references(mind['known_training'],('accuracy','agility','physical_damage','armor','energy_resistance'),'$.minds.known_training')
        self.receipts={};self.machine_states={};self.links={}
        self.vitals={eid:dict(hp=c['stats']['max_hp'],maximum=c['stats']['max_hp']) for eid,c in self.characters.items()}
        self.guards={eid:dict(maximum=c['stats']['max_reserve'],remaining=c['stats']['max_reserve'],state='dormant') for eid,c in self.characters.items() if c['hero']}
        for mid,m in self.machines.items():self.bind_machine(mid,m)
        occupants=[s['occupant'] for s in self.machine_states.values() if s['occupant'] is not None]
        if len(set(occupants))!=len(occupants):fail('$.occupants','one physical occupied shell per character; nested armor qualification deferred')
        if len(set(self.links.values()))!=len(self.links):fail('$.machines','only one linked machine per Hero; multi-machine reserve routing unresolved')
        for owner in self.guards:self.rebase(owner)
        self.weapons=named(deepcopy(scene['weapons']),'$.weapons')
        for w in self.weapons.values():self.bind_weapon(w)
        self.budgets={};self.turns={e:0 for e in self.entities};self.started=set();self.open=set();self.used=set();self.round=0
        self.metrics={e:dict(attempts=0,hits=0,damage=0,mp_spent=0,structure_failures=0,stability_failures=0) for e in self.entities}
        self.initial=deepcopy(dict(vitals=self.vitals,guards=self.guards,machine_states=self.machine_states,links=self.links,metrics=self.metrics))

    def ratings(self,cid):return {r['name']:r['value'] for r in self.components[cid]['ratings']}

    def bind_loadouts(self,links):
        seen=set();accounted=set();component_links={}
        for link in links:
            actor,key=link['actor'],link['equipment']
            if actor not in self.characters or (actor,key) in seen:fail('$.loadouts','unique real character equipment links')
            seen.add((actor,key));gear=next((g for g in self.characters[actor]['configuration']['build']['equipment'] if g['id']==key),None)
            references(link['assemblies'],self.assemblies,'$.loadouts.assemblies')
            selected=[self.assemblies[a] for a in link['assemblies']]
            ids={c for a in selected for c in a['component_ids']}
            if gear is None or any(a['owner']!=actor or a['governing']!=gear['governing'] for a in selected) or sum(F(self.components[c]['finished_weight']) for c in ids)!=F(gear['burden']):
                fail('$.loadouts','actual owned equipment and unique finished burden')
            if accounted&set(link['assemblies']):fail('$.loadouts','one equipment binding per actual assembly')
            if any(cid in component_links and component_links[cid]!=(actor,key) for cid in ids):
                fail('$.loadouts','shared components belong in one equipment link, never duplicate Weight or gear')
            component_links.update({cid:(actor,key) for cid in ids})
            accounted.update(link['assemblies'])
        for eid,c in self.characters.items():
            if self.entities[eid]['kind']=='mechanical' or self.entities[eid]['hero']!=c['hero']:fail('$.entities','matching biological Hero identity')
            if self.entities[eid]['controller']!={'mode':'self','entity':eid}:fail('$.entities','characters use their own actions')
            if {(eid,g['id']) for g in c['configuration']['build']['equipment']}-seen:fail('$.loadouts','all equipped character hardware accounted')
        expected={aid for aid,a in self.assemblies.items() if a['owner'] in self.characters}
        if accounted!=expected:fail('$.loadouts','all character-owned assemblies accounted once')

    def bind_machine(self,mid,m):
        if m['operator'] not in self.characters or m['assembly'] not in self.assemblies:fail('$.machines','real controller and assembly')
        e=self.entities[mid];a=self.assemblies[m['assembly']]
        if e['kind']!='mechanical' or e['hero'] or a['owner']!=mid or a['governing']!='installed':fail('$.machines','independent non-Hero mechanical body')
        if set(a['component_ids'])!={p['id'] for p in m['recipe']['components']} or any(self.owners[c]!=mid for c in a['component_ids']):
            fail('$.machines.recipe','all actual owned components exactly once')
        if any(x['owner']==mid and x['id']!=m['assembly'] for x in self.assemblies.values()):fail('$.machines','one complete machine assembly; no hidden physical stock')
        r=machine_receipt(m['recipe']);self.receipts[mid]=r
        for p in r['components']:
            c=self.components[p['id']]
            if c['quality']!=p['quality'] or c['material']!=p['material'] or F(c['finished_weight'])!=F(p['weight']):fail('$.machines.recipe','independent actual component material, Quality and Weight')
            for field in ('sustained','burst','mp'):
                if F(self.ratings(c['id']).get(field,-1))!=F(p[field]):fail('$.machines.recipe','actual component '+field+' matches its profile')
        if m['recipe']['control']['mode']=='hybrid':fail('$.machines.control','explicit current occupied/remote/autonomous mode, then actual transitions')
        mode=m['recipe']['control']['mode'];expected={'mode':mode,'entity':mid if mode=='autonomous' else m['operator']}
        if e['controller']!=expected:fail('$.machines.control','engineering ownership and current control mode agree')
        if m['recipe']['control']['capability']!=self.characters[m['operator']]['attributes']['effective']['int']:
            fail('$.machines.control.capability','actual effective operator INT, never an invented machine attribute')
        declared=m['recipe']['control'];active=mode in ('occupied','remote')
        if declared['active_integration']!=active or declared['active_piloting']!=active or declared['independent_combat']!=(mode in ('autonomous','prismind')):
            fail('$.machines.control','actual current Integration, piloting and computation allocation')
        if m['orb'] is not None and m['orb'] not in self.components:fail('$.machines.orb','actual Orb component')
        if m['orb'] is not None and declared['computation_quality']!=self.components[m['orb']]['quality']:
            fail('$.machines.control','computation Quality from actual Orb')
        if m['occupant'] not in (None,m['operator']):fail('$.machines.occupant','actual controller occupying this shell')
        if mode=='occupied' and m['occupant']!=m['operator']:fail('$.machines.occupant','occupied operation requires actual pilot')
        if m['training_source']=='prismind' and (m['mind'] not in self.minds or self.owners[self.minds[m['mind']]['component']]!=mid):fail('$.machines.mind','actual onboard educated mind')
        if mode=='autonomous' and (m['training_source']=='operator' or m['mind'] is not None):fail('$.machines.control','ordinary programmed autonomy has no remote operator training or extra caged-mind turn')
        if mode=='prismind' and m['mind'] not in self.minds:fail('$.machines.control','actual caged educated Prismind; rogue turns are deferred')
        if m['sensor'] not in a['component_ids'] or self.ratings(m['sensor']).get('target_capable')!=1:fail('$.machines.sensor','actual target-capable sensor')
        if m['orb'] is not None and (m['orb'] not in a['component_ids'] or self.components[m['orb']]['classification'] not in ('orb','prismind_orb')):fail('$.machines.orb','actual onboard computation')
        if mode in ('autonomous','prismind') and m['orb'] is None:fail('$.machines.orb','actual autonomous computation hardware')
        self.validate_control(mid,mode,m['occupant'])
        if len({c['pool'] for c in m['codexes']})!=len(m['codexes']) or len({c['component'] for c in m['codexes']})!=len(m['codexes']):fail('$.codexes','unique actual Codexes')
        for c in m['codexes']:self.bind_codex(mid,c)
        chambers=[c['chamber'] for c in m['codexes'] if c['chamber'] is not None]
        if len(set(chambers))!=len(chambers):fail('$.codexes','a distinct actual Stabilizing Chamber for each claimed bonus')
        waste=m['waste'];pid=waste['pool'];cid=waste['component']
        if pid!=cid or pid not in self.pools or self.owners.get(cid)!=mid or self.pools[pid]['kind']!='hex_cell' or self.components[cid]['classification']!='hex_cell':fail('$.waste','actual owned Hex-Cell with stable pool/component identity')
        self.match_pool(mid,pid,cid)
        if waste['filter'] is not None and (self.owners.get(waste['filter'])!=mid or self.components[waste['filter']]['classification']!='filter'):fail('$.waste.filter','actual onboard Filter')
        reference=(15,30,45,60,75,90,105)[self.components[cid]['quality']]*self.size_factor(self.components[cid]['size'])
        if self.pools[pid]['capacity']!=2*reference:fail('$.waste','standard Cell capacity from actual own size/Quality')
        if any(d['pool'] not in {c['pool'] for c in m['codexes']} or d['color'] not in self.pools[d['pool']]['colors'] for d in m['draws']) or sum(F(d['share']) for d in m['draws'])!=1:
            fail('$.machines.draws','compatible actual Codex shares sum exactly to one')
        if len({(d['pool'],d['color']) for d in m['draws']})!=len(m['draws']):fail('$.machines.draws','unique draws')
        hard=m['hardening']
        if (m['recipe']['hardening']>1)!=(hard is not None):fail('$.hardening','real conditional Anchor and upkeep required for any bonus')
        anchor_hp=0
        if hard:
            if self.owners.get(hard['anchor'])!=mid or self.components[hard['anchor']]['classification']!='anchor_sigil':fail('$.hardening','actual Anchor Sigil')
            ratings=self.ratings(hard['anchor']);anchor_hp=ratings.get('hp',0)
            if anchor_hp<=0 or ratings.get('magical_reinforcement',0):fail('$.hardening','ordinary positive substrate HP; no sigil reinforcement')
            if hard['supporter'] not in self.characters:fail('$.hardening','real supporting caster')
            permission=next((p for p in self.characters[hard['supporter']]['configuration']['build']['permissions'] if p['id']==hard['permission']),None)
            if permission is None or permission['kind']!='spell' or 'utility' not in permission['effects']:fail('$.hardening','actual learned/innate spell utility permission; full Wetcraft qualification remains conditional')
            p=self.pools.get(hard['pool'])
            if p is None or p['owner']!=hard['supporter'] or self.roles[p['id']]!='personal' or hard['color'] not in p['colors']:fail('$.hardening','real supporting personal mana and color')
        self.vitals[mid]=dict(hp=r['max_hp'],maximum=r['max_hp'])
        self.machine_states[mid]=dict(mode=mode,occupant=m['occupant'],active=False,activated=False,paid_round=0,
            disabled_through=0,destroyed=False,hardened=hard is not None,support_round=0,anchor_hp=anchor_hp,
            sustained_round=0,remote_until=None,turn_round=0,offensive_round=0)
        if m['occupant'] in self.guards:
            if self.operation(mid,'occupied')['performance']==0:fail('$.machines','meaningful occupied Integration required for shared Guard')
            self.links[mid]=m['operator']

    @staticmethod
    def size_factor(size):
        if size not in ('miniature','handheld','personal','vehicle','industrial'):fail('$.pool.component.size','actual supported hardware size')
        return dict(miniature=.1,handheld=.25,personal=.5,vehicle=1,industrial=4)[size]

    def match_pool(self,mid,pid,cid):
        p=self.pools[pid];ratings=self.ratings(cid)
        if p['owner']!=mid or pid not in self.entities[mid]['pool_ids'] or self.roles[pid]!='hardware':fail('$.pools','actual accessible hardware reserve, not personal/enchantment funding')
        if any(F(p[k])!=F(ratings.get(k,-1)) for k in ('capacity','discharge','recharge')):fail('$.pools','matching actual component capacity/discharge/recharge')

    def bind_codex(self,mid,b):
        p=self.pools.get(b['pool']);c=self.components.get(b['component'])
        if b['pool']!=b['component'] or p is None or c is None or self.owners[c['id']]!=mid or c['classification']!='codex' or p['kind']!='codex':fail('$.codexes','actual independent Codex components with stable pool identity')
        self.match_pool(mid,p['id'],c['id'])
        cap,dis,recharge=(15,30,45,60,75,90,105)[c['quality']],(6,12,18,24,30,36,42)[c['quality']],(7.5,15,22.5,30,37.5,45,52.5)[c['quality']]
        factors=dict(standard=(1,1,1),reservoir=(2,.5,.75),pulse=(.75,3,.75),rapid_cycle=(.75,1,3))[b['design']]
        chamber=b['chamber']
        if chamber is not None and (self.owners.get(chamber)!=mid or self.components[chamber]['classification']!='stabilizing_chamber'):fail('$.codexes.chamber','actual per-Codex Stabilizing Chamber')
        size=self.size_factor(c['size']);expected=(cap*size*factors[0]*(1.5 if b['colored'] else 1),dis*size*factors[1]*(.9 if chamber else 1),recharge*size*factors[2])
        if any(F(p[k])!=F(v) for k,v in zip(('capacity','discharge','recharge'),expected)) or F(c['finished_weight'])!=F(b['base_weight'])*F(1.25 if chamber else 1):
            fail('$.codexes','own Quality/size/design ratings and real Chamber Weight')
        if b['colored'] and (len(p['colors'])!=1 or p['colors']==['neutral']):fail('$.codexes.colored','one real constructed mana color')

    def bind_weapon(self,w):
        owner=w['owner'];cid=w['component']
        if owner not in self.entities or self.owners.get(cid)!=owner:fail('$.weapons','actual owned weapon component')
        ratings=self.ratings(cid)
        if any(F(ratings.get(k,-1))!=F(w[k]) for k in ('inherent','ap','mp','required_str','required_dex')):fail('$.weapons','actual rated weapon output, tariff and qualification')
        if owner in self.characters:
            p=next((p for p in self.characters[owner]['profiles'] if p['id']==w['profile']),None)
            if p is None or p['kind']=='magical' or p['inherent_damage']!=w['inherent'] or p['fixed_ap']!=w['ap'] or w['mp']:
                fail('$.weapons','actual constructed physical character profile; powered personal weapon adapter is deferred')
        else:
            profile=next(p for p in self.receipts[owner]['components'] if p['id']==cid)
            if w['profile'] is not None or profile['family']!='hardware' or profile['mp']!=w['mp'] or profile['sustained'] or profile['burst']:
                fail('$.weapons','actual mounted hardware; ordinary weapons add Weight but no duplicate active Load')
        if any(x['component']==cid and x['id']!=w['id'] for x in self.weapons.values()):fail('$.weapons','one executable firing identity per actual weapon')

    def validate_control(self,mid,mode,occupant):
        m=self.machines[mid]
        if mode=='occupied' and occupant!=m['operator']:fail('$.control','actual occupied pilot')
        if mode=='remote':
            cid=m['remote_component']
            if self.owners.get(cid)!=mid or self.components[cid]['classification']!='transmission' or not m['remote_path']:
                fail('$.control','actual connected remote transmission; no invented spatial path')
            q=self.components[cid]['quality'];maximum=(0,30,45,60,80,100,0)[q]
            if not maximum or m['remote_distance']>maximum:fail('$.control','sourced short-range remote link; longer directional/VI qualification deferred')
        if mode in ('autonomous','prismind') and m['orb'] is None:fail('$.control','real computation hardware')
        if mode=='prismind' and m['mind'] not in self.minds:fail('$.control','actual caged educated mind')
        if mode=='autonomous' and m['mind'] is not None:fail('$.control','caged mind cannot create an independent NPC turn')

    def operation(self,mid,mode=None):
        m=self.machines[mid];mode=mode or self.machine_states[mid]['mode']
        active=mode in ('occupied','remote')
        q=self.components[m['orb']]['quality'] if m['orb'] else 0
        c=dict(m['recipe']['control'],mode=mode if mode!='standby' else 'autonomous',
            active_integration=active,active_piloting=active,independent_combat=mode in ('autonomous','prismind'),computation_quality=q)
        result=integration(c)
        if mode=='prismind':
            teacher=self.characters[self.minds[m['mind']]['teacher']]
            inherited=integration(dict(c,mode='occupied',capability=teacher['attributes']['effective']['int'],
                active_integration=True,active_piloting=False,independent_combat=False))
            # Output qualification inherits the recorded instructor's Integration.
            # Its combination with autonomous fuel has no finalized formula;
            # require the explicit no-discount experimental policy in every scene.
            result.update(performance=inherited['performance'],inherited_ratio=inherited['ratio'],prismind_policy=self.policy['prismind_policy'])
        return result

    def training(self,mid):
        m=self.machines[mid];mode=self.machine_states[mid]['mode'];source=m['training_source']
        zero=dict.fromkeys(('accuracy','agility','physical_damage','armor','energy_resistance'),0)
        if source=='operator' and mode in ('occupied','remote'):
            return {k:self.characters[m['operator']]['receipt']['effects'][k] for k in zero}
        if source=='prismind':
            mind=self.minds[m['mind']];teacher=self.characters[mind['teacher']]
            return {k:teacher['receipt']['effects'][k] if k in mind['known_training'] else 0 for k in zero}
        return zero

    def rebase(self,owner):
        g=self.guards[owner];maximum=max([self.vitals[owner]['maximum']]+[self.vitals[mid]['maximum'] for mid,eid in self.links.items() if eid==owner])
        g['remaining']=F(g['remaining'])*F(maximum)/F(g['maximum']);g['maximum']=maximum

    def link(self,mid,enabled):
        owner=self.machines[mid]['operator']
        if owner not in self.guards:return
        if enabled and any(e==owner and m!=mid for m,e in self.links.items()):fail('$.control','one shared linked body per Hero in this substage')
        if enabled:self.links[mid]=owner
        else:self.links.pop(mid,None)
        self.rebase(owner)

    def guard_owner(self,body):return body if body in self.guards else self.links.get(body)

    def alive(self,body):
        if body in self.machine_states and self.machine_states[body]['destroyed']:return False
        owner=self.guard_owner(body);g=self.guards.get(owner)
        return self.vitals[body]['hp']>0 or bool(g and g['state']=='active' and g['remaining']>0)

    def control_actor(self,body):
        if body in self.characters:return body
        return body if self.machine_states[body]['mode']=='autonomous' else self.machines[body]['operator']

    def budget(self,actor):return self.budgets.get((self.round,actor),dict(actions_remaining=2,offensive_used=False,personal_channel_used=0))

    def disabled(self,mid):
        s=self.machine_states[mid]
        return s['disabled_through']>0 and self.turns[mid]<=s['disabled_through']

    def pay(self,mid,amount,identifier):
        m=self.machines[mid];amount=F(amount);ops=[];generated=amount
        if not amount:return dict(committed=True,entries=[],escaped_hex=0,mp=0)
        waste=m['waste'];pid=waste['pool'];f=waste['filter']
        highest=max(self.components[c['component']]['quality'] for c in m['codexes'])
        capture=max(F(0),1-Fraction(max(0,highest-self.components[f]['quality']),3)) if f else F(0)
        desired=generated*capture
        p=self.pools[pid]
        # Resource rates share the same clock as real expenditure, even if the
        # next payment happens before another machine takes its own turn.
        used=self.network.recharge_used[pid] if self.network.step==self.round else F(0)
        room=min(F(p['capacity'])-sum(self.network.amounts[pid].values()),F(p['recharge'])-used)
        contained=max(F(0),min(desired,room));escaped=generated-contained
        for d in m['draws']:ops.append(dict(kind='consume',pool=d['pool'],color=d['color'],amount=float(amount*F(d['share'])),waste=[]))
        if contained:ops[0]['waste']=[dict(pool=pid,color='neutral',amount=float(contained))]
        tx=self.network.execute(dict(id=identifier,step=self.round,actor=mid,reason='actual machine MP and Hex',operations=ops))
        if tx['committed']:
            self.metrics[mid]['mp_spent']+=float(amount);self.machine_states[mid]['escaped_hex']=self.machine_states[mid].get('escaped_hex',0)+float(escaped)
        return dict(tx,escaped_hex=float(escaped) if tx['committed'] else 0,mp=float(amount) if tx['committed'] else 0)

    def lose_hardening(self,mid):
        self.machine_states[mid]['hardened']=False

    def structural_receipt(self,mid):
        r=deepcopy(self.receipts[mid])
        if not self.machine_states[mid]['hardened']:
            factor=r['configuration']['hardening'];r['capacities']={k:v/factor for k,v in r['capacities'].items()};r['configuration']['hardening']=1
        return r

    def damage(self,target,amount,critical,rolls,structural=False,recheck=True):
        amount=max(0,amount);v=self.vitals[target];before=v['hp'];owner=self.guard_owner(target);g=self.guards.get(owner)
        if structural:v['hp']=max(0,v['hp']-amount)
        elif g and g['state']=='dormant' and amount>=ceil(F(51)/100*(F(v['maximum'])+F(g['maximum']))):
            g.update(state='broken',remaining=0)
        else:
            ordinary=min(v['hp'],amount);v['hp']-=ordinary;remaining=amount-ordinary
            if v['hp']==0 and g and g['state']=='dormant':
                g['state']='active'
                if self.policy['guard_overflow']=='discard_test':remaining=0
            if g and g['state']=='active':
                g['remaining']=max(F(0),F(g['remaining'])-F(remaining))
                if not g['remaining']:g['state']='depleted'
        if target in self.machine_states:
            if structural and not v['hp']:self.machine_states[target]['destroyed']=True
            if recheck and (critical or before>=v['maximum']/2>v['hp']):return self.stability(target,rolls)
        return None

    def stability(self,mid,rolls):
        m=self.machines[mid];s=self.machine_states[mid]
        total=sum(sum(self.network.amounts[c['pool']].values()) for c in m['codexes'])
        capacity=sum(F(self.pools[c['pool']]['capacity']) for c in m['codexes'])
        modifier=-4*(len(m['codexes'])-1)+2*sum(c['chamber'] is not None for c in m['codexes'])
        if total/capacity<=F(1)/4:return dict(checked=False,automatic=True,success=True,stored_fraction=float(total/capacity))
        roll=min(rolls) if total/capacity>=F(3)/4 else rolls[0];score=roll+modifier;success=score>=10
        released=[];loss=0
        if not success:
            self.metrics[mid]['stability_failures']+=1
            s['disabled_through']=self.turns[mid]+1;s['active']=False;self.lose_hardening(mid)
            for c in m['codexes']:
                pid=c['pool']
                for color,value in self.network.amounts[pid].items():
                    lost=value/2;self.network.amounts[pid][color]-=lost
                    if lost:released.append(dict(pool=pid,color=color,mp=float(lost)))
            if score<=0:
                loss=(floor if self.policy['structure_rounding']=='floor_test' else ceil)(F(self.vitals[mid]['maximum'])/4)
                self.damage(mid,loss,False,rolls,structural=True,recheck=False)
        return dict(checked=True,automatic=False,success=success,roll=roll,modifier=modifier,score=score,
            stored_fraction=float(total/capacity),released_mana=released,hp_loss=loss,hex_unchanged=True,recursive_check=False)

    def interface(self,body,w=None):
        if body in self.characters:return deepcopy(self.characters[body])
        m=self.machines[body];r=self.receipts[body];s=self.machine_states[body];training=self.training(body)
        active=s['active'] and s['paid_round']==self.round and not self.disabled(body) and self.alive(body)
        accuracy=r['physical_accuracy']+training['accuracy']+r['movement']['accuracy_penalty']
        evasion=r['hardware_evasion']+training['agility'] if active else 0
        poise=floor(r['strength']/self.policy['poise_strength_divisor'])+training['accuracy']
        stats=dict(physical_accuracy=accuracy,evasive_defense=evasion,poise=poise,
            initiative=r['hardware_evasion']+training['agility'],
            armor=r['armor']+training['armor'],energy_resistance=r['energy_resistance']+training['energy_resistance'],
            max_hp=r['max_hp'],can_shape_personal_mana=False)
        profiles=[]
        if w:
            def contribution(x):return F(10)+marginal(x,(F(1),F(3)/2,F(2)))
            a=contribution(r['strength']) if w['attribute_basis'] in ('str','both') else F(0)
            if w['attribute_basis'] in ('dex','both'):a+=contribution(r['dexterity'])*F(self.policy['dex_damage_ratio'])
            raw=floor((F(w['inherent'])+a+F(training['physical_damage']))*F(self.operation(body)['performance']))
            profiles=[dict(id=w['id'],kind='technological',accuracy_basis='physical_accuracy',accuracy_bonus=0,permission_ids=['hardware'],raw_damage=raw)]
        return dict(id=body,stats=stats,profiles=profiles,configuration=dict(build=dict(permissions=[dict(id='hardware',kind='tool',effects=['damage'])])))

    def resolve(self,event):
        check(event,EVENT,'$.event')
        if event['id'] in self.used or event['round']<self.round or event['actor'] not in self.entities:fail('$.event','unique IDs, monotonic clock and actual actor')
        if event['round']>self.round and self.open:fail('$.event','end open turns before advancing the round')
        self.used.add(event['id']);self.round=event['round'];stage=deepcopy(self)
        out=stage._resolve(deepcopy(event))
        if out['committed']:self.__dict__.update(stage.__dict__)
        return dict(out,engine=ENGINE)

    def _resolve(self,e):
        actor=e['actor'];key=(self.round,actor);kind=e['kind']
        if kind=='turn_start':
            if key in self.started or actor in self.open:fail('$.turn','one actual start per actor turn')
            if not self.alive(actor):return dict(committed=False,reason='actor defeated')
            if actor in self.machines and (self.machine_states[actor]['mode']!='autonomous' or not self.machine_states[actor]['activated']):fail('$.turn','only genuinely activated ordinary autonomous machinery has its own turn')
            self.started.add(key);self.open.add(actor)
            if actor in self.characters:self.turns[actor]+=1
            for mid,s in self.machine_states.items():
                if self.control_actor(mid)==actor and s['turn_round']!=self.round:
                    self.turns[mid]+=1;s['turn_round']=self.round
            return dict(committed=True)
        if actor not in self.open:fail('$.event','actual open actor turn')
        if kind=='turn_end':
            self.open.remove(actor)
            for mid,m in self.machines.items():
                s=self.machine_states[mid]
                if m['operator']==actor and s['occupant'] is None and s['remote_until'] is not None and self.turns[actor]>=s['remote_until']:
                    self.link(mid,False);s['remote_until']=None
            return dict(committed=True)
        if not self.alive(actor):return dict(committed=False,reason='actor defeated')
        if kind=='attack':return self.attack(e)
        mid=e['machine']
        if mid not in self.machines:fail('$.machine','actual machine')
        if kind=='support':return self.support(e)
        if kind=='recharge':return self.recharge(e)
        if self.machines[mid]['operator']!=actor and not (kind=='operate' and actor==mid and self.machine_states[mid]['mode']=='autonomous'):fail('$.machine','actual controller allocation')
        if kind=='control':return self.control(e)
        return self.operate(e)

    def operate(self,e):
        mid=e['machine'];m=self.machines[mid];s=self.machine_states[mid];actor=e['actor'];state=self.budget(actor)
        if not self.alive(mid) or self.disabled(mid):return dict(committed=False,allowed=False,reason='machine destroyed or Stability-disabled')
        if e['kind']=='activate' and s['mode']!='autonomous':
            if s['paid_round']==self.round:fail('$.activate','change mode before paying this round; no discounted/autonomous tariff mixing')
            self.validate_control(mid,'autonomous',s['occupant']);s['mode']='autonomous'
        if s['mode']=='standby':return dict(committed=False,allowed=False,reason='standby')
        if s['mode']=='autonomous' and not s['active'] and e['kind']!='activate':fail('$.operate','one meaningful activation action before autonomous operation')
        if e['kind']=='activate' and (s['active'] or state['actions_remaining']<1):return dict(committed=False,allowed=False,reason='activation already used or no action')
        if s['paid_round']==self.round:return dict(committed=False,allowed=False,reason='actual round operation already paid')
        demand=sum(self.ratings(c).get('bandwidth_demand',0) for c in self.assemblies[m['assembly']]['component_ids'])
        if m['orb'] is not None:
            q=self.components[m['orb']]['quality'];orb=self.ratings(m['orb']).get('bandwidth',-1)
            if q==0 or orb!=2**(q-1):fail('$.machine.orb','sourced actual Orb Bandwidth; Junk qualification unresolved')
            if demand>orb:return dict(committed=False,allowed=False,reason='actual Orb Bandwidth exceeded')
        elif demand:return dict(committed=False,allowed=False,reason='actual computation absent')
        if s['mode'] in ('occupied','remote'):
            used=sum(sum(self.ratings(c).get('bandwidth_demand',0) for c in self.assemblies[x['assembly']]['component_ids'])
                for other,x in self.machines.items() if other!=mid and x['operator']==m['operator'] and
                self.machine_states[other]['mode'] in ('occupied','remote') and self.machine_states[other]['paid_round']==self.round)
            personal=2+floor(self.characters[m['operator']]['attributes']['effective']['int']/10)
            if used+demand>personal:return dict(committed=False,allowed=False,reason='actual shared personal Bandwidth exceeded')
        if s['hardened'] and s['support_round']!=self.round:
            self.lose_hardening(mid)
            return dict(committed=True,allowed=False,reason='Hardening lost without paid lawful support; retry against natural capacity')
        r=self.structural_receipt(mid);checks=[]
        if any(r['weight']>capacity for capacity in r['capacities'].values()):
            return dict(committed=False,allowed=False,reason='static overload resolution is unresolved; operation rejected')
        for kind,roll in [('sustained',e['sustained_roll'])]+([('burst',e['burst_roll'])] if e['burst'] else []):
            result=structure_check(r,kind,roll,e['override'],self.policy['structure_rounding']);checks.append(result)
            if not result['allowed'] and not result.get('checked'):return dict(committed=False,allowed=False,reason='safety limiter',checks=checks)
            if not result['allowed']:break
        failed=next((c for c in checks if not c['allowed']),None)
        operation=self.operation(mid)
        if operation['performance']==0:return dict(committed=False,allowed=False,reason='below minimum meaningful Integration')
        native=sum(w['mp'] for w in self.weapons.values() if w['owner']==mid)
        upkeep=(r['raw_operating_mp']-native)*operation['mana_multiplier']*operation['piloting_multiplier']+operation['computation_mp']
        cost=1 if e['kind']=='activate' or failed else 0
        if state['actions_remaining']<cost:return dict(committed=False,allowed=False,reason='no actual function action available')
        tx=self.pay(mid,upkeep,e['id']+'_operation')
        if not tx['committed']:return dict(committed=False,allowed=False,reason='operating supply unavailable',transaction=tx)
        state=deepcopy(state);state['actions_remaining']-=cost;self.budgets[(self.round,actor)]=state
        s['paid_round']=self.round;s['sustained_round']=self.round;s['active']=not bool(failed)
        if e['kind']=='activate':s['activated']=True
        stability=None
        if failed:
            self.metrics[mid]['structure_failures']+=1;self.lose_hardening(mid)
            stability=self.damage(mid,failed['hp_loss'],False,e['stability_rolls'],structural=True)
        return dict(committed=True,allowed=not bool(failed),transaction=tx,checks=checks,stability=stability,
            operating_mp=upkeep,operation=operation,budget_after=deepcopy(state))

    def command(self,mid):
        s=self.machine_states[mid];owner=self.machines[mid]['operator']
        s['remote_until']=self.turns[owner]+1;self.link(mid,True)

    def attack(self,e):
        actor=e['actor'];body=e['body'];target=e['target'];w=self.weapons.get(e['weapon'])
        if w is None or body not in self.entities or target not in self.entities or w['owner']!=body or self.control_actor(body)!=actor or body==target:
            fail('$.attack','real controlled attack body, distinct target and actual weapon')
        if not self.alive(body) or not self.alive(target):return dict(committed=False,reason='body or target defeated')
        if not e['access_confirmed']:return dict(committed=False,reason='stationary access not confirmed')
        if body in self.machines:
            s=self.machine_states[body];r=self.receipts[body]
            if s['offensive_round']==self.round:return dict(committed=False,reason='one offensive attack per actual machine body round')
            if not s['active'] or s['paid_round']!=self.round or self.disabled(body):return dict(committed=False,reason='machine has no paid functioning operation')
            if r['strength']<w['required_str'] or r['dexterity']<w['required_dex']:return dict(committed=False,reason='actual mechanical handling requirements')
        else:
            attrs=self.characters[body]['attributes']['qualification']
            if attrs['str']<w['required_str'] or attrs['dex']<w['required_dex']:return dict(committed=False,reason='actual personal weapon qualification')
        source=self.interface(body,w);receiver=self.interface(target)
        cover=0
        for mid,s in self.machine_states.items():
            if s['occupant']==target and self.machines[mid]['closed_cockpit']:
                if self.vitals[mid]['hp']>self.vitals[mid]['maximum']/2:return dict(committed=False,reason='pilot has complete cover inside intact shell')
                cover=max(cover,self.policy['improved_cover'])
        receiver['stats']['evasive_defense']+=cover
        profile=w['profile'] if body in self.characters else w['id']
        p=next(p for p in source['profiles'] if p['id']==profile)
        action=dict(id=e['id'],turn=self.round,actor=body,target=target,profile=profile,permission=p['permission_ids'][0],effect='damage',
            actions=e['actions'],geometry_confirmed=True,mana_source='external' if w['mp'] else 'none',mana_investment=w['mp'],full_channel_limit=0,minimum_one_mp_eligible=False,
            roll=e['roll'],confirmation=e['confirmation'])
        legality,after=commit_action(action,source,receiver,self.budget(actor))
        if not legality['commitment_legal']:return dict(committed=False,reason='; '.join(legality['rejected_reasons']))
        if e['anchor'] is not None:
            hard=self.machines[target]['hardening'] if target in self.machines else None
            if hard is None or hard['anchor']!=e['anchor']:fail('$.anchor','actual accessible target Anchor')
        tx=None
        if body in self.machines:
            op=self.operation(body);amount=w['mp']*op['mana_multiplier']*op['piloting_multiplier']
            tx=self.pay(body,amount,e['id']+'_attack')
            if not tx['committed']:return dict(committed=False,reason='weapon supply unavailable',transaction=tx)
        self.budgets[(self.round,actor)]=after;self.metrics[body]['attempts']+=1
        if body in self.machines:self.machine_states[body]['offensive_round']=self.round
        damage=0;applied=0;stability=None;anchor=False
        if legality['hit']:
            self.metrics[body]['hits']+=1;mitigation=max(0,receiver['stats']['armor']-w['ap']) if w['damage_type']=='physical' else receiver['stats']['energy_resistance']
            raw=legality['raw_damage'];damage=max(0,floor(raw-mitigation))*(2 if legality['critical_confirmed'] else 1)
            if e['anchor'] is not None:
                s=self.machine_states[target];before=s['anchor_hp']
                substrate=self.ratings(e['anchor']).get('substrate_armor',0)
                damage=max(0,raw-substrate)*(2 if legality['critical_confirmed'] else 1)
                s['anchor_hp']=max(0,s['anchor_hp']-damage)
                applied=before-s['anchor_hp']
                if not s['anchor_hp']:self.lose_hardening(target)
                anchor=True
            else:
                old_hp=self.vitals[target]['hp'];owner=self.guard_owner(target);g=self.guards.get(owner);old_reserve=F(g['remaining']) if g else F(0);old_guard=g['state'] if g else None
                stability=self.damage(target,damage,legality['critical_confirmed'],e['stability_rolls'])
                lost_reserve=old_reserve-F(g['remaining']) if g else F(0)
                if old_guard=='dormant' and g['state']=='broken':lost_reserve=0
                applied=float(F(old_hp)-F(self.vitals[target]['hp'])+lost_reserve)
            self.metrics[body]['damage']+=applied
        if body in self.machines and self.machine_states[body]['mode']=='remote':self.command(body)
        return dict(committed=True,hit=legality['hit'],critical=legality['critical_confirmed'],raw_damage=legality['raw_damage'],
            damage=damage,damage_applied=applied,anchor=anchor,stability=stability,transaction=tx,check=legality,budget_after=deepcopy(after))

    def control(self,e):
        mid=e['machine'];m=self.machines[mid];s=self.machine_states[mid];mode=e['mode'];actor=e['actor'];state=self.budget(actor)
        if not e['access_confirmed'] or state['actions_remaining']<self.policy['transition_actions']:return dict(committed=False,reason='control access/actions unavailable')
        if mode=='autonomous':fail('$.control.mode','use one actual activate action to enter autonomous operation')
        occupant=actor if e['occupied'] else None;self.validate_control(mid,mode,occupant)
        if occupant and any(other!=mid and x['occupant']==occupant for other,x in self.machine_states.items()):fail('$.control','one physically occupied shell per character')
        if (occupant or mode=='remote') and self.operation(mid,'occupied' if occupant else 'remote')['performance']==0:fail('$.control','meaningful Integration for linked operation')
        if s['paid_round']==self.round:fail('$.control','control mode changes before this round payment; no discounted/autonomous tariff mixing')
        state=deepcopy(state);state['actions_remaining']-=self.policy['transition_actions'];self.budgets[(self.round,actor)]=state
        s.update(mode=mode,occupant=occupant,active=False,activated=False,remote_until=None)
        self.link(mid,occupant is not None)
        if mode=='remote':self.command(mid)
        if self.control_actor(mid)==actor and s['turn_round']!=self.round:
            self.turns[mid]+=1;s['turn_round']=self.round
        return dict(committed=True,mode=mode,budget_after=deepcopy(state))

    def support(self,e):
        mid=e['machine'];h=self.machines[mid]['hardening'];actor=e['actor']
        if not e['qualified']:return dict(committed=False,reason='lawful Hardening support qualification not confirmed')
        if h is None or h['supporter']!=actor:fail('$.support','actual bound supporting caster')
        s=self.machine_states[mid]
        if not s['hardened'] or not s['anchor_hp'] or s['support_round']==self.round:return dict(committed=False,reason='Anchor absent, broken or already sustained')
        c=self.characters[actor];state=self.budget(actor);cap=floor(F(c['attributes']['effective']['int'])*F(self.policy['channel_per_int']))
        if not c['stats']['can_shape_personal_mana'] or F(state['personal_channel_used'])+F(h['upkeep'])>cap:return dict(committed=False,reason='supporting personal channel unavailable')
        tx=self.network.execute(dict(id=e['id']+'_support',step=self.round,actor=actor,reason='declared conditional Hardening upkeep',
            operations=[dict(kind='consume',pool=h['pool'],color=h['color'],amount=h['upkeep'],waste=[])]))
        if not tx['committed']:return dict(committed=False,transaction=tx)
        state=deepcopy(state);state['personal_channel_used']+=h['upkeep'];self.budgets[(self.round,actor)]=state;s['support_round']=self.round
        return dict(committed=True,transaction=tx,budget_after=deepcopy(state))

    def recharge(self,e):
        mid=e['machine'];m=self.machines[mid];actor=e['actor'];state=self.budget(actor);src=e['source'];dst=e['target']
        if not e['access_confirmed']:return dict(committed=False,reason='actual recharge access/compatible connection not confirmed')
        if m['operator']!=actor or dst not in {c['pool'] for c in m['codexes']} or src not in self.pools or src==dst or self.roles[src]=='enchantment_native_only':
            fail('$.recharge','actual operator and distinct eligible source/Codex; no enchantment laundering')
        if self.pools[src]['unit']!='MP' or self.pools[src]['kind']=='capacitor' or state['actions_remaining']<1:return dict(committed=False,reason='actual recharge action/source unavailable')
        if self.roles[src]=='personal' and self.pools[src]['owner']!=actor:fail('$.recharge.source','actual actor personal reservoir')
        tx=self.network.execute(dict(id=e['id']+'_transfer',step=self.round,actor=actor,reason='rapid recharge; transfer is not expenditure',
            operations=[dict(kind='transfer',source=src,target=dst,color=e['color'],amount=e['amount'])]))
        if not tx['committed']:return dict(committed=False,transaction=tx)
        pid=m['waste']['pool'];released=sum(self.network.amounts[pid].values());self.network.amounts[pid]={c:F(0) for c in self.network.amounts[pid]}
        state=deepcopy(state);state['actions_remaining']-=1;self.budgets[(self.round,actor)]=state
        return dict(committed=True,transaction=tx,released_existing_hex=float(released),new_transfer_hex=0,budget_after=deepcopy(state))

    def fresh(self):
        s=object.__new__(Session);s.__dict__=dict(self.__dict__)
        for key,value in self.initial.items():setattr(s,key,deepcopy(value))
        s.network=ResourceNetwork(self.pools,self.entities)
        s.budgets={};s.turns={e:0 for e in self.entities};s.started=set();s.open=set();s.used=set();s.round=0
        return s

    def snapshot(self):
        guards={e:dict(g,remaining=float(g['remaining']),remaining_fraction=[F(g['remaining']).numerator,F(g['remaining']).denominator]) for e,g in self.guards.items()}
        return dict(bodies=deepcopy(self.vitals),machines=deepcopy(self.machine_states),guards=guards,
            guard_links=deepcopy(self.links),resources=self.network.snapshot(),turns=deepcopy(self.turns),
            budgets=[dict(round=r,actor=a,**deepcopy(s)) for (r,a),s in sorted(self.budgets.items())],metrics=deepcopy(self.metrics))

    def receipts_report(self):return dict(construction=deepcopy(self.construction),characters=deepcopy(list(self.characters.values())),machines=deepcopy(self.receipts),canonical_legality_certified=False)


def resolve_script(payload):
    bounded(payload,SCRIPT);s=Session(payload['scene']);trace=[s.resolve(e) for e in payload['events']]
    from .training_batch import source_provenance
    out=dict(engine=ENGINE,milestone=MILESTONE,configuration=deepcopy(payload),configuration_sha256=sha256(canonical(payload).encode()).hexdigest(),
        trace=trace,state=s.snapshot(),receipts=s.receipts_report(),unsupported=UNSUPPORTED,provenance=source_provenance())
    if len(canonical(out).encode())>1048576:fail('$','scripted response <=1 MiB; split machine script')
    return out
