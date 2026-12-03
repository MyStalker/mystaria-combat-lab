"""Opt-in body interface: real implants, paid native utilities and occupied Sleep.

The structural engine remains a separate version. Every new event commits on a
copy, including control changes, late resource failures and status propagation.
"""
from copy import deepcopy
from fractions import Fraction
from hashlib import sha256
from math import floor
from .engine import canonical
from .expressions import fail
from .engineering import named
from .character_rules import construct,commit_action
from .machine_combat import Session as MachineSession,bounded,UNSUPPORTED as MACHINE_GAPS
from .machine_construction import integration
from .hp_status import threshold
from .implants import compile_rig,biological_maximum,UNSUPPORTED as IMPLANT_GAPS
from .implant_schema import ENGINE,MILESTONE,LIMITS,SCENE,SCRIPT,EVENT
from .spatial_schema import check

F=lambda x:Fraction(str(x))
UNSUPPORTED=list(IMPLANT_GAPS)+[
    'Sleep only: other shared status families, emergency status Break, full medical Hex and mechanical-only status susceptibility remain unsupported.',
    'Sleep spells require actual learned/innate permissions and personal MP; empowerment and final spell tariffs are not inferred.',
    'Native implant use verifies paid perception/hacking availability only; it never grants a successful hack, extra attack or physical acceleration.',
    'Pre-damage thresholds, ten-round minute, linked clear-on-wake, physical implant burden and additive biological HP fractions are explicit tests.',
    'Paired worker studies execute existing physical strategies with actual implants; status casting and utility policies are scripted, not tactical AI.'
]+[s for s in MACHINE_GAPS if not s.startswith('Occupied-shell')]


class Session(MachineSession):
    def __init__(self,scene,budget=None):
        bounded(scene,SCENE);self.interface_scene=deepcopy(scene);kernel=deepcopy(scene['kernel']);budget=budget if budget is not None else [LIMITS['construction_steps']]
        self.rigs={r['actor']:deepcopy(r) for r in scene['rigs']}
        if len(self.rigs)!=len(scene['rigs']):fail('$.rigs','one implant rig per actual body')
        self.implant_receipts={};configs={c['build']['id']:c for c in kernel['characters']}
        for actor,rig in self.rigs.items():
            if actor not in configs:fail('$.rigs.actor','actual constructed character')
            report=compile_rig(configs[actor],rig,kernel['engineering'],budget)
            self.implant_receipts[actor]=report;configs[actor]=report['character'];kernel['loadouts']+=report['loadouts']
        if any(e['kind']=='cybernetic' for actor,c in configs.items() if actor not in self.rigs for e in c['build']['enhancements']):fail('$.rigs','all body-interfacing enhancements require physical rigs')
        kernel['characters']=list(configs.values())
        # Integration uses the resulting actual effective controller INT.
        for m in kernel['machines']:
            m['recipe']['control']['capability']=construct(configs[m['operator']],budget)['attributes']['effective']['int']
        super().__init__(kernel,budget)
        for actor,rig in self.rigs.items():
            stats=self.characters[actor]['stats'];before=stats['max_hp'];maximum=biological_maximum(before,rig['biology']);stats['max_hp']=maximum
            stats['max_reserve']=maximum if actor in self.guards else 0
            self.vitals[actor]=dict(hp=maximum,maximum=maximum)
            self.implant_receipts[actor]['constructed']=deepcopy(self.characters[actor])
            if actor in self.guards:
                self.guards[actor].update(maximum=maximum,remaining=maximum)
                self.rebase(actor)
        self.functions=named(deepcopy(scene['functions']),'$.functions');self.spells=named(deepcopy(scene['spells']),'$.spells')
        if len({f['component'] for f in self.functions.values()})!=len(self.functions):fail('$.functions','one paid function binding per actual hardware component; no identity alias bypass')
        for f in self.functions.values():self.bind_function(f)
        for s in self.spells.values():self.bind_spell(s)
        self.sleep={e:dict(buildup=0,severity=0,refreshed=0,until=None) for e in self.entities}
        self.function_paid=set()
        self.initial=deepcopy(dict(vitals=self.vitals,guards=self.guards,machine_states=self.machine_states,links=self.links,metrics=self.metrics))

    def bind_function(self,f):
        actor=f['actor'];rig=self.rigs.get(actor)
        s=next((s for s in rig['systems'] if s['id']==f['system']),None) if rig else None
        if s is None or f['component'] not in self.assemblies[s['assembly']]['composite_component_ids'] or not f['qualification_confirmed']:
            fail('$.functions','actual qualified installed functional component')
        if (f['kind']=='perception' and s['profile']!='wired_reflexes') or (f['kind']=='hacking' and s['profile']!='cerebral_coprocessor'):
            fail('$.functions.kind','actual specialized implant function')
        receipt=next(r for r in self.implant_receipts[actor]['systems'] if r['id']==s['id'])
        if f['kind']=='perception' and receipt['quality']<3:fail('$.functions','QIII+ Between Heartbeats-like perception; no extra movement/actions')
        rates=self.ratings(f['component'])
        if any(F(rates.get(k,-1))!=F(v) for k,v in [('mp',f['mp']),('integration_requirement',f['requirement']),('bandwidth_demand',f['bandwidth'])]):fail('$.functions','actual native MP, Integration and Bandwidth ratings')
        if sum(F(d['share']) for d in f['draws'])!=1:fail('$.functions.draws','complete real supply allocation')
        for d in f['draws']:
            p=self.pools.get(d['pool'])
            if p is None or p['owner']!=actor or d['pool'] not in self.entities[actor]['pool_ids'] or p['unit']!='MP' or self.roles[d['pool']]=='enchantment_native_only' or d['color'] not in p['colors']:
                fail('$.functions.draws','actual accessible owned MP; no enchantment-native funding')
        pid=f['waste']['pool'];p=self.pools.get(pid)
        if p is None or p['kind']!='hex_cell' or p['owner']!=actor or pid not in self.entities[actor]['pool_ids'] or 'neutral' not in p['colors']:fail('$.functions.waste','actual owned accessible neutral-Hex Cell')
        cid=f['waste']['filter']
        if cid is not None and (self.owners.get(cid)!=actor or self.components[cid]['classification']!='filter'):fail('$.functions.filter','actual owned filter')

    def bind_spell(self,s):
        actor=s['actor'];c=self.characters.get(actor);p=self.pools.get(s['pool'])
        profile=next((p for p in c['profiles'] if p['id']==s['profile']),None) if c else None
        permission=next((p for p in c['configuration']['build']['permissions'] if p['id']==s['permission']),None) if c else None
        if profile is None or profile['kind']!='magical' or permission is None or permission['kind']!='spell' or s['permission'] not in profile['permission_ids'] or 'damage' not in permission['effects'] or not s['qualification_confirmed']:
            fail('$.spells','actual qualified spell profile and learned/innate offensive permission')
        if p is None or p['owner']!=actor or self.roles[s['pool']]!='personal' or s['pool'] not in self.entities[actor]['pool_ids'] or s['color'] not in p['colors']:
            fail('$.spells.pool','actual personal spell reserve; no hardware/enchantment empowerment')

    def fresh(self):
        s=super().fresh();s.__class__=Session
        s.sleep={e:dict(buildup=0,severity=0,refreshed=0,until=None) for e in s.entities};s.function_paid=set()
        return s

    def basis(self,body):
        v=self.vitals[body]
        return threshold(v['hp'],v['maximum'],self.guard_owner(body) in self.guards)

    def sleep_effects(self,body):
        severity=self.sleep[body]['severity']
        return dict(severity=severity,d20_penalty=-2 if severity==1 else 0,ac_penalty=-2 if severity==1 else 0,unconscious=severity==2)

    def interface(self,body,w=None):
        out=super().interface(body,w)
        if hasattr(self,'sleep'):
            penalty=self.sleep_effects(body)['d20_penalty']
            controller=self.control_actor(body)
            if controller!=body:penalty=min(penalty,self.sleep_effects(controller)['d20_penalty'])
            for key in ('physical_accuracy','magical_accuracy','initiative','reflex','poise'):
                if key in out['stats']:out['stats'][key]+=penalty
            out['stats']['evasive_defense']+=self.sleep_effects(body)['ac_penalty']
        return out

    def paired_bodies(self,target):
        if target in self.machines:
            occupant=self.machine_states[target]['occupant']
            return [target]+([occupant] if occupant else [])
        return [target]+[mid for mid,s in self.machine_states.items() if s['occupant']==target]

    def clear_sleep(self,target):
        affected=self.paired_bodies(target)
        for body in affected:self.sleep[body]=dict(buildup=0,severity=0,refreshed=self.round,until=None)
        return affected

    def damage(self,target,amount,critical,rolls,structural=False,recheck=True):
        asleep=hasattr(self,'sleep') and self.sleep[target]['severity']==2
        before=self.vitals[target]['hp'];owner=self.guard_owner(target);reserve=self.guards.get(owner,{}).get('remaining',0)
        result=super().damage(target,amount,critical,rolls,structural,recheck)
        if asleep and (self.vitals[target]['hp']<before or self.guards.get(owner,{}).get('remaining',0)<reserve):self.clear_sleep(target)
        return result

    def resolve(self,event):
        check(event,EVENT,'$.event')
        if event['id'] in self.used or event['round']<self.round or event['actor'] not in self.entities:fail('$.event','unique IDs, monotonic clock and actual actor')
        if event['round']>self.round and self.open:fail('$.event','end open turns before advancing the round')
        self.used.add(event['id']);self.round=event['round'];stage=deepcopy(self);out=stage._resolve(deepcopy(event))
        if out['committed']:self.__dict__.update(stage.__dict__)
        return dict(out,engine=ENGINE)

    def _resolve(self,e):
        actor=e['actor'];kind=e['kind']
        if kind=='turn_start':
            for body,entry in self.sleep.items():
                if entry['until'] is not None and self.round>=entry['until'] or not entry['severity'] and self.round-entry['refreshed']>=3:
                    self.sleep[body]=dict(buildup=0,severity=0,refreshed=self.round,until=None)
            return super()._resolve(e)
        if kind=='turn_end':return super()._resolve(e)
        if actor not in self.open:fail('$.event','actual open controller turn')
        if not self.alive(actor):return dict(committed=False,reason='actor defeated')
        if self.sleep_effects(actor)['unconscious']:return dict(committed=False,reason='actual controller unconscious; no command, repair, activation or casting')
        body=e.get('body',e.get('machine',actor))
        if body in self.sleep and self.sleep_effects(body)['unconscious']:return dict(committed=False,reason='occupied body condition prevents operation')
        if kind=='implant_use':return self.use_implant(e)
        if kind=='status_cast':return self.cast(e)
        if kind=='wake':
            target=e['target'];state=self.budget(actor)
            if target not in self.characters or target==actor or self.entities[target]['team']!=self.entities[actor]['team']:fail('$.wake','actual other allied person; conscious self-cure unavailable')
            if not e['access_confirmed'] or self.sleep[target]['severity']!=2 or state['actions_remaining']<1:return dict(committed=False,reason='actual sleeping ally, physical access and rescue action required')
            state=deepcopy(state);state['actions_remaining']-=1;self.budgets[(self.round,actor)]=state
            return dict(committed=True,awakened=self.clear_sleep(target),budget_after=state)
        return super()._resolve(e)

    def use_implant(self,e):
        actor=e['actor'];f=self.functions.get(e['function']);state=self.budget(actor)
        if f is None or f['actor']!=actor:fail('$.implant_use','actual own installed function')
        if not e['access_confirmed'] or state['actions_remaining']<1 or (self.round,f['id']) in self.function_paid:return dict(committed=False,reason='actual access, action and unused paid function required')
        c=self.characters[actor];cap=c['attributes']['effective']['int']
        operation=integration(dict(mode='occupied',capability=cap,requirement=f['requirement'],active_integration=True,active_piloting=False,independent_combat=False,computation_quality=1))
        if not operation['performance']:return dict(committed=False,reason='below meaningful implant Integration')
        demand=sum(x['bandwidth'] for x in self.functions.values() if x['actor']==actor and (self.round,x['id']) in self.function_paid)
        demand+=sum(sum(self.ratings(cid).get('bandwidth_demand',0) for cid in self.assemblies[m['assembly']]['component_ids']) for mid,m in self.machines.items() if m['operator']==actor and self.machine_states[mid]['mode'] in ('occupied','remote') and self.machine_states[mid]['paid_round']==self.round)
        if demand+f['bandwidth']>2+floor(cap/10):return dict(committed=False,reason='actual shared personal Bandwidth exceeded')
        amount=F(f['mp'])*F(operation['mana_multiplier']);pid=f['waste']['pool'];filter_id=f['waste']['filter']
        # Shared filters benchmark the highest connected Codex. Direct feed
        # contributes its powered module Quality instead, never the wearer's INT.
        connected=[x for x in self.functions.values() if x['waste']['filter']==filter_id] if filter_id else [f]
        qualities=[self.components[d['pool']]['quality'] if self.pools[d['pool']]['kind']=='codex' else self.components[x['component']]['quality'] for x in connected for d in x['draws']]
        capture=max(F(0),1-Fraction(max(0,max(qualities)-self.components[filter_id]['quality']),3)) if filter_id else F(0)
        room=max(F(0),F(self.pools[pid]['capacity'])-sum(self.network.amounts[pid].values()));contained=min(amount*capture,room)
        ops=[dict(kind='consume',pool=d['pool'],color=d['color'],amount=float(amount*F(d['share'])),waste=[]) for d in f['draws']]
        if contained:ops[0]['waste']=[dict(pool=pid,color='neutral',amount=float(contained))]
        tx=self.network.execute(dict(id=e['id']+'_native',step=self.round,actor=actor,reason='actual implant MP, without piloting discount',operations=ops))
        if not tx['committed']:return dict(committed=False,reason='actual native supply unavailable',transaction=tx)
        state=deepcopy(state);state['actions_remaining']-=1;self.budgets[(self.round,actor)]=state;self.function_paid.add((self.round,f['id']));self.metrics[actor]['mp_spent']+=float(amount)
        return dict(committed=True,transaction=tx,operation=operation,mp=float(amount),escaped_environmental_hex=float(amount-contained),
            medical_exposure='unresolved_not_simulated',function=f['kind'],outcome='paid availability only; opposed hacking/geometry resolution still required',budget_after=state)

    def operate(self,e):
        mid=e['machine'];actor=e['actor']
        if mid in self.machines and self.machine_states[mid]['mode'] in ('occupied','remote'):
            c=self.characters[actor]['attributes']['effective']['int'];demand=sum(f['bandwidth'] for f in self.functions.values() if f['actor']==actor and (self.round,f['id']) in self.function_paid)
            demand+=sum(sum(self.ratings(cid).get('bandwidth_demand',0) for cid in self.assemblies[m['assembly']]['component_ids']) for other,m in self.machines.items() if m['operator']==actor and self.machine_states[other]['mode'] in ('occupied','remote') and (other==mid or self.machine_states[other]['paid_round']==self.round))
            if demand>2+floor(c/10):return dict(committed=False,allowed=False,reason='shared machine/implant Bandwidth exceeded')
        return super().operate(e)

    def cast(self,e):
        actor=e['actor'];target=e['target'];s=self.spells.get(e['source'])
        if s is None or s['actor']!=actor or target not in self.entities or actor==target:fail('$.status_cast','actual spell source, caster and distinct target')
        if not self.alive(target) or not e['access_confirmed']:return dict(committed=False,reason='live target and lawful contact required')
        if target in self.machines and self.machine_states[target]['occupant'] is None:fail('$.status_cast','unoccupied mechanical Sleep susceptibility unresolved; no biological assumption')
        cover=0
        for mid,state in self.machine_states.items():
            if state['occupant']==target and self.machines[mid]['closed_cockpit']:
                if self.vitals[mid]['hp']>self.vitals[mid]['maximum']/2:return dict(committed=False,reason='pilot has complete cover')
                cover=max(cover,self.policy['improved_cover'])
        source=self.interface(actor);receiver=self.interface(target);receiver['stats']['evasive_defense']+=cover
        channel=floor(F(self.characters[actor]['attributes']['effective']['int'])*F(self.policy['channel_per_int']))
        action=dict(id=e['id'],turn=self.round,actor=actor,target=target,profile=s['profile'],permission=s['permission'],effect='damage',actions=e['actions'],geometry_confirmed=True,
            mana_source='personal',mana_investment=s['mp'],full_channel_limit=channel,minimum_one_mp_eligible=False,roll=e['roll'],confirmation=e['confirmation'])
        check_result,after=commit_action(action,source,receiver,self.budget(actor))
        if not check_result['commitment_legal']:return dict(committed=False,reason='; '.join(check_result['rejected_reasons']))
        basis=self.basis(target)
        tx=self.network.execute(dict(id=e['id']+'_spell',step=self.round,actor=actor,reason='actual personal Sleep spell MP; no empowerment inferred',operations=[dict(kind='consume',pool=s['pool'],color=s['color'],amount=s['mp'],waste=[])]))
        if not tx['committed']:return dict(committed=False,reason='actual spell mana unavailable',transaction=tx)
        self.budgets[(self.round,actor)]=after;self.metrics[actor]['attempts']+=1;self.metrics[actor]['mp_spent']+=s['mp'];applied=0;affected=[]
        if check_result['hit']:
            self.metrics[actor]['hits']+=1;critical=2 if check_result['critical_confirmed'] else 1
            power=F(check_result['raw_damage']);buildup=power*F('.5')*(3 if s['delivery']=='pure' else 1)*critical
            if s['delivery']=='hybrid':
                # Half-power applies to status only. Damage uses the lawful profile.
                packet=max(0,floor(power-receiver['stats']['energy_resistance']))*critical
                before=self.vitals[target]['hp'];owner=self.guard_owner(target);guard_before=deepcopy(self.guards.get(owner,{}));reserve=F(guard_before.get('remaining',0))
                self.damage(target,packet,check_result['critical_confirmed'],e['stability_rolls'])
                lost_reserve=max(F(0),reserve-F(self.guards.get(owner,{}).get('remaining',0)))
                if guard_before.get('state')=='dormant' and self.guards[owner]['state']=='broken':lost_reserve=0
                applied=float(F(before-self.vitals[target]['hp'])+lost_reserve)
                self.metrics[actor]['damage']+=applied
            # Shell contact uses shell status HP for both bodies. Direct pilot contact
            # uses its personal basis and does not add buildup to the shell.
            affected=(self.paired_bodies(target) if target in self.machines else [target]) if buildup>0 else []
            for body in affected:
                entry=self.sleep[body]
                if not entry['severity'] and self.round-entry['refreshed']>=3:entry.update(buildup=0)
                entry['buildup']=float(F(entry['buildup'])+buildup);entry['severity']=max(entry['severity'],min(2,floor(F(entry['buildup'])/basis)));entry['refreshed']=self.round
                if entry['severity']==2 and entry['until'] is None:entry['until']=self.round+10
        return dict(committed=True,hit=check_result['hit'],critical=check_result['critical_confirmed'],check=check_result,transaction=tx,
            damage_applied=applied,status_basis=float(basis),affected=affected,budget_after=deepcopy(after))

    def snapshot(self):
        out=super().snapshot();out.update(sleep=deepcopy(self.sleep),paid_implant_functions=[list(x) for x in sorted(self.function_paid)])
        return out

    def receipts_report(self):
        out=super().receipts_report();out['implants']=deepcopy(self.implant_receipts);out['unsupported']=list(UNSUPPORTED)
        return out


def resolve_script(payload):
    bounded(payload,SCRIPT);s=Session(payload['scene']);trace=[s.resolve(e) for e in payload['events']]
    from .training_batch import source_provenance
    result=dict(engine=ENGINE,milestone=MILESTONE,configuration=deepcopy(payload),configuration_sha256=sha256(canonical(payload).encode()).hexdigest(),trace=trace,state=s.snapshot(),receipts=s.receipts_report(),unsupported=list(UNSUPPORTED),provenance=source_provenance())
    if len(canonical(result).encode())>1048576:fail('$','scripted response <=1 MiB; split script')
    return result
