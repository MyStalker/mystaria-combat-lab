"""Paid omnidirectional self fields; no shield HP or inferred area defenses."""
from copy import copy,deepcopy
from .engine import canonical
from .expressions import fail
from .spatial_schema import check
from .hp_launcher import Session as LauncherSession,prepare as old_prepare,UNSUPPORTED as OLD_GAPS
from .hp_spatial import F
from .character_rules import commit_action
from .encounters import encounter
from .encounter_random import Rolls
from .powered_jobs import digest
from .research_jobs import patch
from .hp_barrier_schema import ENGINE,MILESTONE,LIMITS,SCENE,PLAN,EVENTS

BR=(25,50,80,120,160,200,240)
COST=(.5,.75,1.25,1.75,2,2.5,3)
UNSUPPORTED=[x.replace('projected barriers','ranged/collimated barriers') for x in OLD_GAPS
    if not x.startswith(('Frozen physical grenade','Loaded slots reserve','QI mechanical','No held hand'))]+[
    'Self-anchored handheld fields on independent one-voxel biological bodies only; no ally/hostile anchors, projected walls, size conversion, amplifiers, Field Shaper, Hardlight or physical-shield ordering.',
    'Direct ordinary/mounted weapon HP only. Status, hybrid buildup, grenades, launcher/area attacks, structural anchors, fire ticks and maneuvers do not gain inferred interception.',
    'Exact catalogue module Weight/recipe/anatomy remains conditional. Dedicated real Codex supply avoids unresolved multi-consumer interception payment ordering.',
    'Start-turn mode timing, source-defeat termination and fractional environment-only Hex accounting are explicit tests; no new canon or final balance result.'
]


def bounded(value,shape):
    if len(canonical(value).encode())>LIMITS['payload_bytes']:fail('$','bounded self-barrier request')
    check(value,shape,'$')


class Session(LauncherSession):
    def __init__(self,data,budget=None):
        bounded(data,SCENE);super().__init__(data['launcher'],budget)
        self.barrier_scene=deepcopy(data);self.barriers={b['id']:deepcopy(b) for b in data['barriers']}
        if len(self.barriers)!=len(data['barriers']):fail('$.barriers','unique barrier IDs')
        area=data['launcher']['area'];scenario=area['spatial']['encounter']
        if data['launcher']['launchers'] or data['launcher']['orders'] or area['grenades'] or area['orders']:
            fail('$.scope','direct weapon HP only; area/launcher/status interception is not implemented')
        if scenario['utilities'] or any(st['kind'] not in ('hold','physical') for st in scenario['strategies']):
            fail('$.scope','direct physical strategy or hold; utility/status interception remains separate')
        owners=set();hardware=set();supplies=set();self.barrier_states={}
        for b in self.barriers.values():
            owner=b['body'];cid=b['component'];a=self.assemblies.get(b['assembly']);c=self.components.get(cid)
            if owner not in self.characters or owner in owners or any(s['occupant']==owner for s in self.machine_states.values()):
                fail('$.barriers','one self field per independent biological target; occupied shells excluded')
            p=self.profiles[owner]
            if p['width']*p['depth']*p['height']!=1:fail('$.barriers','handheld one-voxel coverage fixture; other sizes not certified')
            if c is None or c['classification']!='barrier_projector' or c['size']!='handheld' or c['finished_weight']<=0:
                fail('$.barriers','actual handheld Barrier Projector with positive declared hardware Weight')
            q=c['quality']
            if self.ratings(cid)!={'br':BR[q],'mp':COST[q]}:fail('$.barriers','exact sourced BR/native cost; no enhancement overrides')
            ids=[cid,b['mount'],b['codex'],b['hex_cell'],b['filter']]
            if len(set(ids))!=5 or hardware&set(ids) or a is None or a['owner']!=owner or set(ids)!=set(a['component_ids']):
                fail('$.barriers','one distinct actual owned projector/mount/Codex/Cell/filter assembly')
            if self.components[b['mount']]['classification']!='gadget_mount' or self.ratings(b['mount'])!={'capacity':1}:
                fail('$.barriers','one real functional Gadget Mount')
            if self.components[b['filter']]['classification']!='filter':fail('$.barriers','actual owned Hex filter')
            def module_for(component):
                modules=[m['id'] for m in a['modules'] if component in m['component_ids']]
                if len(modules)!=1:fail('$.barriers','one real module per projector support component')
                return modules[0]
            emitter,mount,power_module,cell,filter_module=map(module_for,ids)
            links={(x['kind'],x['source'],x['target']) for x in a['connections']}
            required={('structure',mount,emitter),('power',power_module,emitter),('fluid',emitter,filter_module),('fluid',filter_module,cell)}
            if len({emitter,mount,power_module,cell,filter_module})!=5 or not required<=links:
                fail('$.barriers','declared test manifest has actual mount, power and filter/Cell routes')
            if not any(l['actor']==owner and l['equipment']==b['equipment'] and b['assembly'] in l['assemblies'] for l in self.scene['loadouts']):
                fail('$.barriers','actual equipped item charges complete unique hardware burden')
            power=self.pools.get(b['codex']);waste=self.pools.get(b['hex_cell'])
            if power is None or power['owner']!=owner or power['kind']!='codex' or power['unit']!='MP' or self.roles[b['codex']]!='hardware' or b['color'] not in power['colors'] or b['codex'] not in self.entities[owner]['pool_ids']:
                fail('$.barriers','real accessible owned hardware Codex; no personal or enchantment funding')
            if waste is None or waste['owner']!=owner or waste['kind']!='hex_cell' or waste['unit']!='Hex' or 'neutral' not in waste['colors'] or b['hex_cell'] not in self.entities[owner]['pool_ids']:
                fail('$.barriers','real accessible owned neutral Hex-Cell')
            if b['codex'] in supplies or any(any(d['pool']==b['codex'] for d in m['draws']) for m in self.machines.values()) or any(any(d['pool']==b['codex'] for d in f['draws']) for f in self.functions.values()):
                fail('$.barriers','dedicated projector supply; shared weapon/operation ordering deferred')
            owners.add(owner);hardware.update(ids);supplies.add(b['codex'])
            self.requirements[('barrier',b['id'])]=dict(body_parts=['arm'],operator_parts=[],speech=False,sight=False)
            self.barrier_states[b['id']]=dict(active=False,mode=b['mode'],paid_round=None,free_round=None)
        self.barrier_orders={}
        for o in data['orders']:
            key=(o['round'],o['body'])
            if key in self.barrier_orders:fail('$.orders','one barrier control script per actual body turn')
            for action in o['actions']:self.barrier(action['barrier'],o['body'])
            self.barrier_orders[key]=deepcopy(o)
        self.barrier_raw_context=None
        for m in self.metrics.values():m.update(barrier_upkeeps=0,barrier_intercepts=0,barrier_raw_prevented=0,barrier_mp_spent=0)
        self.initial['metrics']=deepcopy(self.metrics)

    def fresh(self):
        s=super().fresh();s.__class__=Session;s.barrier_raw_context=None
        s.barrier_states={b['id']:dict(active=False,mode=b['mode'],paid_round=None,free_round=None) for b in self.barrier_scene['barriers']}
        return s

    def barrier(self,bid,owner=None):
        b=self.barriers.get(bid)
        if b is None or owner is not None and b['body']!=owner:fail('$.barrier','actual owned self projector')
        return b

    def preview_barrier(self,bid):
        b=self.barrier(bid);q=self.components[b['component']]['quality']
        return dict(id=bid,body=b['body'],state=deepcopy(self.barrier_states[bid]),br=BR[q],mp_per_upkeep_and_hit=COST[q],
            stored_mp=float(self.network.amounts[b['codex']].get(b['color'],0)),shield_hp=None,scope='direct weapon HP only')

    def pay_barrier(self,b,identifier):
        amount=F(COST[self.components[b['component']]['quality']]);pid=b['hex_cell'];p=self.pools[pid]
        capture=max(F(0),1-F(max(0,self.components[b['codex']]['quality']-self.components[b['filter']]['quality']))/3)
        used=self.network.recharge_used[pid] if self.network.step==self.round else F(0)
        room=min(F(p['capacity'])-sum(self.network.amounts[pid].values()),F(p['recharge'])-used)
        contained=max(F(0),min(amount*capture,room));escaped=amount-contained
        tx=self.network.execute(dict(id=identifier,step=self.round,actor=b['body'],reason='actual projector MP and Hex',operations=[dict(kind='consume',
            pool=b['codex'],color=b['color'],amount=float(amount),waste=[dict(pool=pid,color='neutral',amount=float(contained))] if contained else [])]))
        if tx['committed']:
            self.metrics[b['body']]['mp_spent']+=float(amount);self.metrics[b['body']]['barrier_mp_spent']+=float(amount)
        return dict(tx,mp=float(amount) if tx['committed'] else 0,escaped_hex=float(escaped) if tx['committed'] else 0)

    def control_barrier(self,e):
        b=self.barrier(e['barrier'],e['actor']);state=self.barrier_states[b['id']];actor=e['actor'];kind=e['kind']
        if actor not in self.open:fail('$.event','actual open projector operator turn')
        effects=self.effects(actor)
        if not self.alive(actor) or effects['stunned'] or effects['incapacitated'] or self.sleep[actor]['severity']==2:return dict(committed=False,reason='operator unable to control projector')
        blocked=self.requirement_block(('barrier',b['id']),actor,actor)
        if blocked:return dict(committed=False,reason=blocked)
        before=self.budget(actor);free=kind=='barrier_mode' and e['free'];cost=0 if free else 1
        if free and (before['actions_remaining']!=2 or before['offensive_used'] or state['free_round']==self.round):
            return dict(committed=False,reason='one free start-turn mode switch before paid actions')
        if before['actions_remaining']<cost:return dict(committed=False,reason='actual shared action budget')
        if (kind=='barrier_activate')==state['active']:return dict(committed=False,reason='field already active' if state['active'] else 'actual active field required')
        if kind=='barrier_mode' and state['mode']==e['mode']:return dict(committed=False,reason='mode already selected')
        tx=None
        if kind=='barrier_activate':
            tx=self.pay_barrier(b,e['id']+'_upkeep')
            if not tx['committed']:return dict(committed=False,reason='full first upkeep unavailable',transaction=tx)
            state.update(active=True,mode=e['mode'],paid_round=self.round);self.metrics[actor]['barrier_upkeeps']+=1
        elif kind=='barrier_deactivate':state['active']=False
        else:
            state['mode']=e['mode']
            if free:state['free_round']=self.round
        after=deepcopy(before);after['actions_remaining']-=cost;self.budgets[(self.round,actor)]=after
        return dict(committed=True,barrier=b['id'],state=deepcopy(state),transaction=tx,budget_after=deepcopy(after))

    def upkeep_barriers(self,actor):
        out=[]
        for b in self.barriers.values():
            state=self.barrier_states[b['id']]
            if b['body']!=actor or not state['active'] or state['paid_round']==self.round:continue
            tx=self.pay_barrier(b,'bu_'+digest([self.round,b['id']]))
            if tx['committed']:state['paid_round']=self.round;self.metrics[actor]['barrier_upkeeps']+=1
            else:state['active']=False
            out.append(dict(barrier=b['id'],transaction=tx,state=deepcopy(state)))
        return out

    def interface(self,body,w=None):
        out=super().interface(body,w);ctx=getattr(self,'barrier_raw_context',None)
        if ctx is not None and body==ctx['body'] and w is not None and w['id']==ctx['weapon']:
            profile=w['profile'] if body in self.characters else w['id']
            next(p for p in out['profiles'] if p['id']==profile)['raw_damage']=ctx['raw_after']
        return out

    def attack(self,e):
        if e['anchor'] is not None:fail('$.scope','structural Anchor/barrier interaction is unsupported')
        b=next((b for b in self.barriers.values() if b['body']==e['target'] and self.barrier_states[b['id']]['active']),None)
        w=self.weapons.get(e['weapon']);receipt=None;context=None
        if b is not None and w is not None and w['owner']==e['body'] and e['body']!=e['target'] and self.alive(e['body']) and self.alive(e['target']):
            mode=self.barrier_states[b['id']]['mode'];eligible=w['damage_type']==('physical' if mode=='kinetic' else 'energy')
            if eligible:
                source=super().interface(e['body'],w);receiver=super().interface(e['target']);pid=w['profile'] if e['body'] in self.characters else w['id']
                p=next(p for p in source['profiles'] if p['id']==pid)
                action=dict(id=e['id'],turn=self.round,actor=e['body'],target=e['target'],profile=pid,permission=p['permission_ids'][0],effect='damage',actions=e['actions'],
                    geometry_confirmed=e['access_confirmed'],mana_source='external' if w['mp'] else 'none',mana_investment=w['mp'],full_channel_limit=0,minimum_one_mp_eligible=False,
                    roll=e['roll'],confirmation=e['confirmation'])
                check_result,_=commit_action(action,source,receiver,self.budget(e['actor']))
                if check_result['commitment_legal'] and check_result['hit']:
                    tx=self.pay_barrier(b,e['id']+'_intercept');raw=F(check_result['raw_damage']);rating=F(BR[self.components[b['component']]['quality']])
                    receipt=dict(barrier=b['id'],eligible=True,paid=tx['committed'],transaction=tx,raw_before=float(raw),raw_after=float(max(F(0),raw-rating)) if tx['committed'] else float(raw))
                    if tx['committed']:
                        context=dict(body=e['body'],weapon=w['id'],raw_after=receipt['raw_after'])
                        self.metrics[b['body']]['barrier_intercepts']+=1;self.metrics[b['body']]['barrier_raw_prevented']+=float(min(raw,rating))
        self.barrier_raw_context=context
        try:result=super().attack(e)
        finally:self.barrier_raw_context=None
        if not result['committed'] and receipt is not None:receipt=dict(eligible=False,paid=False,reason='attack did not commit; candidate interception rolled back')
        result['barrier_interception']=receipt
        for field in self.barriers.values():
            if not self.alive(field['body']):self.barrier_states[field['id']]['active']=False
        return result

    def resolve(self,e):
        if e.get('kind') in ('condition_attack','status_cast','grenade_throw','grenade_draw','launcher_fire','launcher_reload'):
            fail('$.scope','status/area/launcher interception not implemented in self-barrier mode')
        if e.get('kind') not in EVENTS:
            result=super().resolve(e);result['engine']=ENGINE;return result
        check(e,EVENTS[e['kind']],'$.event')
        if e['id'] in self.used or e['round']<self.round or e['actor'] not in self.entities:fail('$.event','unique IDs, monotonic clock and actual actor')
        if e['round']>self.round and self.open:fail('$.event','close real turns before advancing')
        self.used.add(e['id']);self.round=e['round'];stage=deepcopy(self);result=stage.control_barrier(e)
        if result['committed']:self.__dict__.update(stage.__dict__)
        return dict(result,engine=ENGINE)

    def _resolve(self,e):
        result=super()._resolve(e)
        if result['committed'] and e['kind']=='turn_start':
            result['barrier_upkeep']=self.upkeep_barriers(e['actor']);o=self.barrier_orders.get((self.round,e['actor']))
            if o is not None:result['barrier_controls']=[dict(event=a,result=self.resolve(dict(a,kind='barrier_'+a['kind'],id='bc_'+digest([o,i]),actor=e['actor'],round=self.round))) for i,a in enumerate(o['actions'])]
        for field in self.barriers.values():
            if not self.alive(field['body']):self.barrier_states[field['id']]['active']=False
        return result

    def snapshot(self):
        out=super().snapshot()
        if hasattr(self,'barrier_states'):out['barriers']=deepcopy(self.barrier_states)
        return out


def trial(template,data,seed,index,max_rounds,trace,pulse):
    bound=copy(template);bound.rolls=Rolls(seed,index,data['launcher']['area']['spatial']['encounter']['teams'])
    return encounter(bound,data['launcher']['area']['spatial']['encounter'],seed,index,max_rounds,trace,pulse)


def prepare(plan):
    bounded(plan,PLAN);rows=[];work=0;size=len(canonical(plan).encode())+65536;budget=[LIMITS['construction_steps']]
    if plan['trials']%2 or len({c['label'] for c in plan['cases']})!=len(plan['cases']):fail('$.plan','even paired trials and unique cases')
    if plan['trials']*len(plan['cases'])>LIMITS['encounters']:fail('$.plan','bounded total encounters')
    for case in plan['cases']:
        data=patch(plan['base'],case['changes']);s=Session(data,budget)
        if any(o['round']>plan['max_rounds'] for o in data['orders']):fail('$.orders','control script within declared study')
        baseline,bw=old_prepare(dict(plan,base=data['launcher'],cases=[dict(label=case['label'],changes=[])]))
        extra=512*(len(s.barriers)*plan['max_rounds']+sum(len(o['actions']) for o in data['orders'])+plan['max_rounds']*len(s.entities))
        work+=bw+plan['trials']*extra
        receipts=dict(baseline[0]['receipts'],barriers=deepcopy(data['barriers']),barrier_policy=deepcopy(data['policy']),unsupported=list(UNSUPPORTED))
        size+=len(canonical(receipts).encode())+131072+plan['trials']*128+plan['trace_trials']*(LIMITS['trace_bytes']+len(canonical(s.snapshot()).encode())+plan['max_rounds']*len(s.entities)*1024)
        rows.append(dict(label=case['label'],data=data,template=s,receipts=receipts))
    if work>plan['max_work'] or size>LIMITS['result_bytes']:fail('$.plan','bounded barrier work and stored results')
    return rows,work
