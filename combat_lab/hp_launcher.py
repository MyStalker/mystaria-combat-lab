"""One ready grenade, one shared offensive commitment, one stock debit."""
from copy import copy,deepcopy
from .engine import canonical
from .expressions import fail
from .spatial_schema import check
from .hp_area import Session as AreaSession,prepare as area_prepare,UNSUPPORTED as AREA_GAPS
from .hp_spatial import F
from .encounters import encounter
from .encounter_random import Rolls
from .powered_jobs import digest
from .research_jobs import patch
from .hp_launcher_schema import ENGINE,MILESTONE,LIMITS,SCENE,PLAN,RELOAD,FIRE

MODELS=dict(auxiliary=(1.5,60,1),dedicated=(4,120,1),repeating=(7,90,4))
UNSUPPORTED=[x.replace('No grenade status payloads, launchers, mines','No grenade status payloads, mines')
    .replace('4.2-M2a physical hand-thrown grenade bursts only.','Frozen physical grenade payloads with qualified mechanical launcher delivery.') for x in AREA_GAPS]+[
    'QI mechanical delivery fixtures only: actual burden and auxiliary mount are checked; complete launcher recipes, anatomy/grip certification, powered fuel/Hex, higher Qualities and special-material conversion remain unsupported.',
    'Loaded slots reserve existing stock; reload does not create ammunition. Each fired physical grenade uses the unchanged hp-area-1 blast and printed rating.',
    'No held hand grenade during launcher use is an explicit hand-availability test policy, not a new universal handling rule.'
]


def bounded(value,shape):
    if len(canonical(value).encode())>LIMITS['payload_bytes']:fail('$','bounded launcher request')
    check(value,shape,'$')


class Session(AreaSession):
    def __init__(self,data,budget=None):
        bounded(data,SCENE);super().__init__(data['area'],budget)
        self.launcher_scene=deepcopy(data);self.launchers={l['id']:deepcopy(l) for l in data['launchers']}
        if len(self.launchers)!=len(data['launchers']):fail('$.launchers','unique launcher IDs')
        components=set();mounts=set()
        for l in self.launchers.values():
            b=l['body'];cid=l['component'];aid=l['assembly'];a=self.assemblies.get(aid);c=self.components.get(cid)
            if b not in self.characters or self.control_actor(b)!=b or any(s['occupant']==b for s in self.machine_states.values()):
                fail('$.launchers','independent biological operator; machine hands/cockpits not qualified')
            weight,reach,capacity=MODELS[l['model']]
            if cid in components or c is None or a is None or a['owner']!=b or cid not in a['component_ids']:
                fail('$.launchers','one actual uniquely bound owned component and assembly')
            components.add(cid)
            if c['classification']!='grenade_launcher' or c['quality']!=1 or c['material']!='Boughsteel' or F(c['finished_weight'])!=F(weight):
                fail('$.launchers','actual QI Boughsteel model Weight; other conversions remain unsupported')
            ratings=self.ratings(cid)
            if set(ratings)!=set(('range_feet','capacity')) or ratings['range_feet']!=reach or ratings['capacity']!=capacity:
                fail('$.launchers','exact sourced model range/capacity, no output or fuel overrides')
            load=next((x for x in self.scene['loadouts'] if x['actor']==b and x['equipment']==l['equipment'] and aid in x['assemblies']),None)
            if load is None:fail('$.launchers','actual equipped construction charged by the existing loadout validator')
            if len(l['slots'])!=capacity:fail('$.launchers.slots','exact ready capacity for model')
            if l['model']=='auxiliary':
                host=self.weapons.get(l['host_weapon']);mount=self.components.get(l['mount'])
                if host is None or host['owner']!=b or host['component'] not in a['component_ids'] or not l['compatible_host_confirmed']:
                    fail('$.launchers.host','actual compatible host weapon in the same equipped assembly')
                attrs=self.characters[b]['attributes']['qualification']
                if attrs['str']<host['required_str'] or attrs['dex']<host['required_dex']:
                    fail('$.launchers.host','actual host weapon handling qualification')
                if mount is None or l['mount'] in mounts or l['mount'] not in a['component_ids'] or mount['classification']!='gadget_mount' or self.ratings(l['mount'])!={'capacity':1}:
                    fail('$.launchers.mount','one actual unshared functional Gadget Mount')
                def module_for(component):
                    modules=[m['id'] for m in a['modules'] if component in m['component_ids']]
                    if len(modules)!=1:fail('$.launchers.mount','one distinct actual module per host, mount and launcher')
                    return modules[0]
                host_module,mount_module,launcher_module=map(module_for,(host['component'],l['mount'],cid))
                links={(x['source'],x['target']) for x in a['connections'] if x['kind']=='structure'}
                if len({host_module,mount_module,launcher_module})!=3 or (host_module,mount_module) not in links or (mount_module,launcher_module) not in links:
                    fail('$.launchers.mount','actual host-to-mount-to-launcher structural connections')
                mounts.add(l['mount'])
            elif l['host_weapon'] is not None or l['mount'] is not None or l['compatible_host_confirmed'] or a['component_ids']!=[cid]:
                fail('$.launchers','standalone mechanical launcher; no unused host, mount or powered components')
            self.requirements[('launcher',l['id'])]=dict(body_parts=['arm'],operator_parts=[],speech=False,sight=False)
            for gid in l['slots']:
                if gid is not None:self.grenade(gid,b)
        for gid,g in self.grenades.items():
            if self.reserved(gid)+int(g['held'])>g['quantity']:fail('$.slots','ready and held grenades reserve finite existing stock')
        self.launcher_orders={}
        for o in data['orders']:
            key=(o['round'],o['body'])
            if key in self.launcher_orders or key in self.grenade_orders:fail('$.orders','one hand/launcher action script per actual body turn')
            for action in o['actions']:
                self.launcher(action['launcher'],o['body'],action['slot'])
                if action['kind']=='reload':self.grenade(action['grenade'],o['body'])
            self.launcher_orders[key]=deepcopy(o)
        for m in self.metrics.values():m.update(launcher_reloads=0,launcher_shots=0)
        self.initial['metrics']=deepcopy(self.metrics)

    def fresh(self):
        s=super().fresh();s.__class__=Session
        s.launchers={l['id']:deepcopy(l) for l in self.launcher_scene['launchers']}
        return s

    def reserved(self,gid):return sum(l['slots'].count(gid) for l in self.launchers.values())

    def available(self,gid):
        g=self.grenades[gid];return g['quantity']-int(g['held'])-self.reserved(gid)

    def launcher(self,lid,actor=None,slot=None):
        l=self.launchers.get(lid)
        if l is None or actor is not None and l['body']!=actor:fail('$.launcher','actual owned launcher')
        if slot is not None and not 0<=slot<len(l['slots']):fail('$.slot','actual model position')
        return l

    def launcher_access(self,l):
        b=l['body']
        if b not in self.open:fail('$.event','actual open launcher operator turn')
        if not self.alive(b) or self.effects(b)['stunned'] or self.effects(b)['incapacitated'] or self.sleep[b]['severity']==2:
            return 'operator defeated, stunned or incapacitated'
        if any(g['body']==b and g['held'] for g in self.grenades.values()):return 'actual hand grenade already held'
        return self.requirement_block(('launcher',l['id']),b,b)

    def draw(self,e):
        g=self.grenade(e['grenade'],e['actor'])
        if self.available(g['id'])<1:return dict(committed=False,reason='all actual stock is held or reserved in launcher positions')
        return super().draw(e)

    def preview_launcher(self,lid,slot,center):
        l=self.launcher(lid,slot=slot);gid=l['slots'][slot]
        if gid is None:return dict(delivery=dict(allowed=False,reason='actual launcher position is empty'),entities=[],walls=[])
        g=self.grenade(gid,l['body']);original=g['range_feet'];g['range_feet']=MODELS[l['model']][1]
        try:return super().preview(gid,center)
        finally:g['range_feet']=original

    def reload(self,e):
        l=self.launcher(e['launcher'],e['actor'],e['slot']);g=self.grenade(e['grenade'],e['actor']);reason=self.launcher_access(l)
        if reason:return dict(committed=False,reason=reason)
        if l['slots'][e['slot']] is not None:return dict(committed=False,reason='actual position already loaded')
        if self.available(g['id'])<1:return dict(committed=False,reason='no unreserved matching grenade in actual stock')
        before=self.budget(e['actor'])
        if before['actions_remaining']<1:return dict(committed=False,reason='actual shared action budget')
        after=deepcopy(before);after['actions_remaining']-=1;self.budgets[(self.round,e['actor'])]=after
        l['slots'][e['slot']]=g['id'];self.metrics[e['actor']]['launcher_reloads']+=1
        return dict(committed=True,launcher=l['id'],slot=e['slot'],grenade=g['id'],stock_remaining=g['quantity'],budget_after=deepcopy(after))

    def fire(self,e):
        l=self.launcher(e['launcher'],e['actor'],e['slot']);reason=self.launcher_access(l)
        if reason:return dict(committed=False,reason=reason)
        gid=l['slots'][e['slot']]
        if gid is None:return dict(committed=False,reason='actual launcher position is empty')
        g=self.grenade(gid,e['actor']);original=g['range_feet'];g['range_feet']=MODELS[l['model']][1];g['held']=True
        try:
            shot=dict(e,kind='grenade_throw',grenade=gid);shot.pop('launcher');shot.pop('slot')
            result=super().throw(shot)
        finally:g['range_feet']=original;g['held']=False
        if result['committed']:
            l['slots'][e['slot']]=None;self.metrics[e['actor']]['launcher_shots']+=1
            self.metrics[e['actor']]['grenades_thrown']-=1
        return dict(result,launcher=l['id'],slot=e['slot'],delivery_range_feet=MODELS[l['model']][1])

    def resolve(self,e):
        if e.get('kind') not in ('launcher_reload','launcher_fire'):
            result=super().resolve(e);result['engine']=ENGINE;return result
        check(e,RELOAD if e['kind']=='launcher_reload' else FIRE,'$.event')
        if e['id'] in self.used or e['round']<self.round or e['actor'] not in self.entities:fail('$.event','unique IDs, monotonic clock and actual actor')
        if e['round']>self.round and self.open:fail('$.event','close actual turns before advancing')
        self.used.add(e['id']);self.round=e['round'];stage=deepcopy(self)
        result=stage.reload(e) if e['kind']=='launcher_reload' else stage.fire(e)
        self.board.steps=stage.board.steps
        if result['committed']:self.__dict__.update(stage.__dict__)
        return dict(result,engine=ENGINE,body_resolver_engine='shared-burning-1')

    def _resolve(self,e):
        result=super()._resolve(e)
        o=self.launcher_orders.get((self.round,e['actor']))
        if result['committed'] and e['kind']=='turn_start' and o is not None:
            if self.rolls is None:fail('$.orders','actual seeded worker sampler for automatic launcher actions')
            events=[]
            for i,action in enumerate(o['actions']):
                event=dict(action,kind='launcher_'+action['kind'],actor=e['actor'],round=self.round,id='l_'+digest([o,i]))
                if action['kind']=='fire':
                    def roll(b,kind,detail=''):return self.rolls.d20(self.round,b,self.entities[b]['team'],kind,detail)
                    event.update(roll=roll(e['actor'],'launcher_attack',action['launcher']),confirmation=roll(e['actor'],'launcher_confirmation',action['launcher']),
                        target_rolls=[dict(body=b,rolls=[roll(b,'launcher_stability',action['launcher']+str(i)) for i in (0,1)]) for b in sorted(self.entities)])
                events.append(dict(event=event,result=self.resolve(event)))
            result['launcher_actions']=events
        return result

    def snapshot(self):
        out=super().snapshot()
        if hasattr(self,'launchers'):out['launchers']={k:deepcopy(l['slots']) for k,l in sorted(self.launchers.items())}
        return out


def trial(template,data,seed,index,max_rounds,trace,pulse):
    bound=copy(template);bound.rolls=Rolls(seed,index,data['area']['spatial']['encounter']['teams'])
    return encounter(bound,data['area']['spatial']['encounter'],seed,index,max_rounds,trace,pulse)


def prepare(plan):
    bounded(plan,PLAN)
    old_plan=dict(plan,base=plan['base']['area'],cases=[])
    # Validate the actual patched area for each case instead of translating its
    # patch paths into a different contract or silently discarding a change.
    rows=[];work=0;size=len(canonical(plan).encode())+65536;construction=[LIMITS['construction_steps']]
    if plan['trials']%2 or len({c['label'] for c in plan['cases']})!=len(plan['cases']):fail('$.plan','even paired trials and unique cases')
    if plan['trials']*len(plan['cases'])>LIMITS['encounters']:fail('$.plan','bounded total encounters')
    for case in plan['cases']:
        data=patch(plan['base'],case['changes']);s=Session(data,construction)
        if any(o['round']>plan['max_rounds'] for o in data['orders']):fail('$.orders','scripted launcher turn inside declared study')
        baseline,bw=area_prepare(dict(old_plan,base=data['area'],cases=[dict(label=case['label'],changes=[])]))
        area=data['area'];spatial=area['spatial'];world=spatial['world'];volumes=[p['width']*p['depth']*p['height'] for p in spatial['bodies']]
        ray_steps=8*(world['width']+world['height']+world['levels']);query_work=max(volumes)**2*(ray_steps+1)+sum(volumes)
        path_work=world['width']*world['height']*world['levels']*8*max(volumes)
        queries=16*len(s.entities)+len(spatial['encounter']['utilities'])+2*len(s.machines)+len(s.entities)*len(s.machines)
        base_geometry=plan['max_rounds']*(queries*query_work+len(s.entities)*path_work)+2*sum(volumes)*len(s.entities)+len(s.machines)*query_work
        rays=sum(volumes)+sum(len(w['cells']) for w in s.walls.values())
        blast_work=world['width']*world['height']*world['levels']+(rays+16)*ray_steps
        fires=sum(a['kind']=='fire' for o in data['orders'] for a in o['actions'])
        extra=fires*blast_work
        if base_geometry+len(area['orders'])*blast_work+extra>LIMITS['geometry_steps']:fail('$.plan','one combined path/delivery/blast geometry budget')
        work+=bw+plan['trials']*(extra+256*sum(len(o['actions']) for o in data['orders']))
        receipts=dict(baseline[0]['receipts'],launchers=deepcopy(data['launchers']),launcher_policy=deepcopy(data['policy']),unsupported=list(UNSUPPORTED))
        size+=len(canonical(receipts).encode())+131072+plan['trials']*128+plan['trace_trials']*(LIMITS['trace_bytes']+len(canonical(s.snapshot()).encode())+plan['max_rounds']*len(s.entities)*1024)
        rows.append(dict(label=case['label'],data=data,template=s,receipts=receipts))
    if work>plan['max_work'] or size>LIMITS['result_bytes']:fail('$.plan','bounded total launcher work and stored results')
    return rows,work
