"""One paid consumable attack, one application per exposed physical identity."""
from copy import copy,deepcopy
from math import floor
from .engine import canonical
from .expressions import fail
from .spatial_schema import check
from .hp_geometry import Board,voxels,ray_cells
from .hp_spatial import Session as SpatialSession,prepare as spatial_prepare,UNSUPPORTED as OLD_GAPS,F
from .character_rules import commit_action
from .encounters import encounter
from .encounter_random import Rolls
from .powered_jobs import digest
from .research_jobs import patch
from .hp_area_schema import ENGINE,MILESTONE,LIMITS,SCENE,PLAN,QUERY,DRAW,THROW

UNSUPPORTED=[x for x in OLD_GAPS if not x.startswith(('4.2-M1 bounded','Map knowledge','Terrain partial'))]+[
    '4.2-M2a physical hand-thrown grenade bursts only. Item ratings, radius, stock and qualification are conditional inputs, not a canon catalogue or balance result.',
    'No grenade status payloads, launchers, mines, spell areas, Sweep/automatic distribution, Rupture emitters, projected barriers, shield interception, formation, displacement or collision.',
    'Pre-existing supported nonbearing Stonewall cells share one HP pool. Material HP/Armor, rounding and whole-wall removal at zero are explicit tests; partial breaches and load-bearing collapse remain unsupported.',
    'Closed voxel-center spheres and snapshot solid rays are test geometry. Bodies do not shield other bodies from blasts; intact closed cockpits do. Destroying cover does not expose victims during the same blast.',
    'One shared attack and confirmation die use the current HP check kernel with printed item Accuracy and the one-action penalty; confirmation sharing and post-armor half-damage rounding are explicit tests.',
    'Scripted known-map placement after movement, before utilities. No tactical AI, partial-cover geometry or spatial wave placement is inferred.'
]


def bounded(value,shape):
    if len(canonical(value).encode())>LIMITS['payload_bytes']:fail('$','bounded HP area request')
    check(value,shape,'$')


class AreaBoard(Board):
    def __init__(self,world,profiles,walls):
        super().__init__(world,profiles);self.walls=walls
        self.wall_cells={tuple(c):w['id'] for w in walls.values() for c in w['cells']}

    def solid(self,p,sight=False):
        key=self.wall_cells.get(tuple(p))
        return bool(key is not None and self.walls[key]['remaining']>0) or super().solid(p,sight)


class Session(SpatialSession):
    def __init__(self,data,budget=None):
        bounded(data,SCENE);super().__init__(data['spatial'],budget)
        self.area_scene=deepcopy(data);self.grenades={g['id']:deepcopy(g) for g in data['grenades']}
        self.walls={w['id']:dict(deepcopy(w),remaining=w['hp']) for w in data['walls']}
        if len(self.grenades)!=len(data['grenades']) or len(self.walls)!=len(data['walls']):fail('$.area','unique grenade and wall IDs')
        held=set()
        for g in self.grenades.values():
            b=g['body']
            if g['variant']=='anti_infantry' and g['ap']:fail('$.grenades','anti-infantry doubles armor; no unused AP override')
            if b not in self.characters or self.control_actor(b)!=b or any(s['occupant']==b for s in self.machine_states.values()):
                fail('$.grenades','actual independent biological thrower; occupied cockpits and machine hands are not qualified')
            if g['held'] and b in held:fail('$.grenades','at most one initially held grenade per body')
            if g['held']:held.add(b)
            # Explicitly qualified one-arm use is subject to the same Binding
            # gate as every existing capability, without granting weapon stats.
            self.requirements[('grenade',g['id'])]=dict(body_parts=['arm'],operator_parts=[],speech=False,sight=False)
        seen=set();count=0
        occupied=self.board.occupied(self.positions)
        for w in self.walls.values():
            cells={tuple(c) for c in w['cells']};count+=len(cells)
            if len(cells)!=len(w['cells']) or cells&seen:fail('$.walls','unique disjoint wall cells')
            for c in cells:
                if not self.board.inside(c) or self.board.solid(c) or c in occupied:fail('$.walls','empty actual map cells, no overlap with terrain or bodies')
                if c[2]>self.board.column(c[0],c[1])['floor'] and (c[0],c[1],c[2]-1) not in cells:
                    fail('$.walls','each wall column supported from actual ground; no floating/load-bearing structures')
            seen|=cells
        if count>LIMITS['wall_cells']:fail('$.walls','at most 128 total wall cells')
        self.board=AreaBoard(self.spatial_scene['world'],self.profiles,self.walls)
        for mid,state in self.machine_states.items():
            if state['mode']=='remote' and not self.remote_geometry(mid,self.positions)['allowed']:fail('$.walls','walls cannot invalidate an initial required remote link')
        self.grenade_orders={}
        for o in data['orders']:
            g=self.grenades.get(o['grenade']);key=(o['round'],o['body'])
            if g is None or g['body']!=o['body'] or key in self.grenade_orders:fail('$.orders','one owned grenade order per actual controller/round')
            self.grenade_orders[key]=deepcopy(o)
        for m in self.metrics.values():m.update(grenades_drawn=0,grenades_thrown=0,blast_exposures=0,wall_damage=0)
        self.initial['metrics']=deepcopy(self.metrics)

    def fresh(self):
        s=super().fresh();s.__class__=Session
        s.grenades=deepcopy(self.area_scene['grenades']);s.grenades={g['id']:g for g in s.grenades}
        s.walls={w['id']:dict(deepcopy(w),remaining=w['hp']) for w in self.area_scene['walls']}
        s.board=AreaBoard(s.spatial_scene['world'],s.profiles,s.walls)
        return s

    def grenade(self,gid,actor=None):
        g=self.grenades.get(gid)
        if g is None or actor is not None and g['body']!=actor:fail('$.grenade','actual owned inventory item')
        return g

    def access(self,g):
        b=g['body']
        if b not in self.open:fail('$.event','actual open thrower turn')
        e=self.effects(b)
        if not self.alive(b) or e['stunned'] or e['incapacitated'] or self.sleep[b]['severity']==2:return 'thrower defeated, stunned or incapacitated'
        return self.requirement_block(('grenade',g['id']),b,b)

    def delivery_point(self,g,center):
        center=tuple(center);b=g['body']
        if not self.board.inside(center) or self.board.solid(center):return dict(allowed=False,reason='blast center must be a clear actual map cell')
        if self.effects(b)['binding_part']=='eyes':return dict(allowed=False,reason='actual visual placement required')
        occupied=self.board.occupied(self.positions,self.group(b))
        for a in sorted(voxels(self.profiles[b],self.positions[b]),key=lambda a:(sum((a[i]-center[i])**2 for i in range(3)),a)):
            squared=sum((a[i]-center[i])**2 for i in range(3));ray=ray_cells(a,center);self.board.tick(len(ray))
            if squared*25>g['range_feet']**2 or any(self.board.solid(c) or c in occupied and c!=center for c in ray):continue
            smoke=sum(self.board.column(c[0],c[1])['smoke'] for c in ray)
            if smoke>=5:continue
            return dict(allowed=True,accuracy_modifier=-2*smoke,ray=[list(c) for c in ray])
        return dict(allowed=False,reason='no in-range clear sight-dependent hand delivery')

    def area(self,g,center):
        center=tuple(center);world=self.board.world;r=g['radius_cells'];cells=set()
        for x in range(max(0,center[0]-r),min(world['width'],center[0]+r+1)):
            for y in range(max(0,center[1]-r),min(world['height'],center[1]+r+1)):
                for z in range(max(0,center[2]-r),min(world['levels'],center[2]+r+1)):
                    self.board.tick()
                    if sum((v-center[i])**2 for i,v in enumerate((x,y,z)))<=r*r:cells.add((x,y,z))
        return cells

    def reaches(self,center,cells,ignore_wall=None):
        for end in sorted(cells,key=lambda c:(sum((c[i]-center[i])**2 for i in range(3)),c)):
            ray=ray_cells(center,end);self.board.tick(len(ray))
            if all(not self.board.solid(c) or ignore_wall is not None and self.board.wall_cells.get(c)==ignore_wall for c in ray):return True
        return False

    def preview(self,gid,center):
        g=self.grenade(gid);delivery=self.delivery_point(g,center)
        if not delivery['allowed']:return dict(delivery=delivery,entities=[],walls=[])
        cells=self.area(g,center);targets=[];covered=[]
        for b in sorted(self.entities):
            footprint=voxels(self.profiles[b],self.positions[b])&cells
            if not footprint or not self.alive(b) or not self.reaches(center,footprint):continue
            cockpit=next((m for m,s in self.machine_states.items() if s['occupant']==b and self.machines[m]['closed_cockpit']),None)
            if cockpit is not None and self.vitals[cockpit]['hp']>self.vitals[cockpit]['maximum']/2:covered.append(b);continue
            targets.append(dict(body=b,cover=self.policy['improved_cover'] if cockpit is not None else 0))
        walls=[]
        for w in sorted(self.walls.values(),key=lambda w:w['id']):
            footprint={tuple(c) for c in w['cells']}
            if w['remaining']>0 and footprint&cells and self.reaches(center,footprint&cells,w['id']):
                walls.append(dict(id=w['id'],full_coverage=footprint<=cells))
        return dict(delivery=delivery,entities=targets,covered=covered,walls=walls,area_cells=len(cells))

    def draw(self,e):
        g=self.grenade(e['grenade'],e['actor']);reason=self.access(g);b=g['body']
        if reason:return dict(committed=False,reason=reason)
        if not g['quantity'] or any(x['body']==b and x['held'] for x in self.grenades.values()):return dict(committed=False,reason='no stock or a grenade is already held')
        if self.budget(b)['actions_remaining']<1:return dict(committed=False,reason='actual shared action budget')
        after=deepcopy(self.budget(b));after['actions_remaining']-=1;self.budgets[(self.round,b)]=after
        g['held']=True;self.metrics[b]['grenades_drawn']+=1
        return dict(committed=True,budget_after=deepcopy(self.budget(b)))

    def throw(self,e):
        g=self.grenade(e['grenade'],e['actor']);b=g['body'];reason=self.access(g)
        if reason:return dict(committed=False,reason=reason)
        if not g['quantity'] or not g['held']:return dict(committed=False,reason='actual held consumable required')
        target_rolls={r['body']:r['rolls'] for r in e['target_rolls']}
        if len(target_rolls)!=len(e['target_rolls']) or set(target_rolls)!=set(self.entities):fail('$.target_rolls','exact one Stability roll pair per actual entity')
        preview=self.preview(g['id'],e['center'])
        if not preview['delivery']['allowed']:return dict(committed=False,reason=preview['delivery']['reason'],preview=preview)
        # The pure shared kernel checks one commitment and compares that same
        # pre-commit budget/die to each recipient. It never pays per target.
        source=deepcopy(self.interface(b));pid='area_grenade'
        while any(p['id']==pid for p in source['profiles']+source['configuration']['build']['permissions']):pid+='x'
        source['configuration']['build']['permissions'].append(dict(id=pid,kind='weapon',effects=['damage']))
        # Replace the personal rating, not the actual thrower's temporary check
        # modifiers (for example Sleep I). The current body interface owns those
        # modifiers; item independence never cancels an existing d20 penalty.
        situational=source['stats']['physical_accuracy']-self.characters[b]['stats']['physical_accuracy']
        source['stats']['physical_accuracy']=g['printed_accuracy']+situational+preview['delivery']['accuracy_modifier']
        source['profiles'].append(dict(id=pid,kind='physical',permission_ids=[pid],accuracy_basis='physical_accuracy',accuracy_bonus=0,raw_damage=g['power']))
        action=dict(id=e['id'],actor=b,target=b,profile=pid,permission=pid,effect='damage',actions=1,
            geometry_confirmed=True,mana_source='none',mana_investment=0,full_channel_limit=0,minimum_one_mp_eligible=False,roll=e['roll'],confirmation=e['confirmation'])
        before=deepcopy(self.budget(b));legal,after=commit_action(action,source,self.interface(b),before)
        if not legal['commitment_legal']:return dict(committed=False,reason='; '.join(legal['rejected_reasons']))
        recipients=[]
        for target in preview['entities']:
            receiver=self.interface(target['body']);receiver['stats']['evasive_defense']+=target['cover']
            check_result,_=commit_action(dict(action,target=target['body']),source,receiver,before)
            armor=receiver['stats']['armor']*2 if g['variant']=='anti_infantry' else max(0,receiver['stats']['armor']-g['ap'])
            factor=2 if check_result['critical_confirmed'] else 1 if check_result['hit'] else F('.5') if g['variant']=='anti_armor' else 0
            amount=floor(max(0,F(g['power'])-F(armor))*factor)
            recipients.append(dict(body=target['body'],damage=amount,check=check_result))
        self.budgets[(self.round,b)]=after;g['quantity']-=1;g['held']=False
        self.metrics[b]['grenades_thrown']+=1;self.metrics[b]['attempts']+=1
        for r in recipients:
            target=r['body'];old_hp=F(self.vitals[target]['hp']);guard=self.guards.get(self.guard_owner(target));old_g=F(guard['remaining']) if guard else F(0);old_state=guard['state'] if guard else None
            r['stability']=self.damage(target,r['damage'],r['check']['critical_confirmed'],target_rolls[target])
            reserve=old_g-F(guard['remaining']) if guard else F(0)
            if old_state=='dormant' and guard['state']=='broken':reserve=0
            r['damage_applied']=float(old_hp-F(self.vitals[target]['hp'])+reserve)
            self.metrics[b]['damage']+=r['damage_applied'];self.metrics[target]['blast_exposures']+=1
            if r['check']['hit']:self.metrics[b]['hits']+=1
        wall_results=[]
        for target in preview['walls']:
            w=self.walls[target['id']];armor=2*F(w['armor']) if g['variant']=='anti_infantry' else max(0,F(w['armor'])-F(g['ap']))
            amount=floor(max(0,F(g['power'])-armor)*(1 if target['full_coverage'] else F('.5')))
            applied=min(w['remaining'],amount);w['remaining']-=applied;self.metrics[b]['wall_damage']+=applied
            wall_results.append(dict(target,damage=amount,damage_applied=applied,remaining=w['remaining']))
        return dict(committed=True,grenade=g['id'],quantity_remaining=g['quantity'],attack_roll=e['roll'],confirmation=e['confirmation'],
            preview=preview,recipients=recipients,walls=wall_results,budget_after=deepcopy(after),personal_mana_paid=0)

    def resolve(self,e):
        if e.get('kind') not in ('grenade_draw','grenade_throw'):
            result=super().resolve(e);result['engine']=ENGINE;return result
        check(e,DRAW if e['kind']=='grenade_draw' else THROW,'$.event')
        if e['id'] in self.used or e['round']<self.round or e['actor'] not in self.entities:fail('$.event','unique IDs, monotonic clock and actual actor')
        if e['round']>self.round and self.open:fail('$.event','close actual turns before advancing')
        self.used.add(e['id']);self.round=e['round'];stage=deepcopy(self)
        result=stage._resolve(deepcopy(e));self.board.steps=stage.board.steps
        if result['committed']:self.__dict__.update(stage.__dict__)
        return dict(result,engine=ENGINE,body_resolver_engine='shared-burning-1')

    def _resolve(self,e):
        if e['kind']=='grenade_draw':return self.draw(e)
        if e['kind']=='grenade_throw':return self.throw(e)
        result=super()._resolve(e)
        if result['committed'] and e['kind']=='turn_start':
            o=self.grenade_orders.get((self.round,e['actor']))
            if o is not None:
                if self.rolls is None:fail('$.orders','scripted grenade orders require the actual seeded encounter sampler')
                prefix='g_'+digest([self.round,o]);events=[]
                if o['draw']:events.append(dict(kind='grenade_draw',id=prefix+'_draw',actor=e['actor'],round=self.round,grenade=o['grenade']))
                def roll(body,kind,detail=''):return self.rolls.d20(self.round,body,self.entities[body]['team'],kind,detail)
                events.append(dict(kind='grenade_throw',id=prefix+'_throw',actor=e['actor'],round=self.round,grenade=o['grenade'],center=o['center'],
                    roll=roll(e['actor'],'grenade_attack',o['grenade']),confirmation=roll(e['actor'],'grenade_confirmation',o['grenade']),
                    target_rolls=[dict(body=b,rolls=[roll(b,'grenade_stability',o['grenade']+str(i)) for i in (0,1)]) for b in sorted(self.entities)]))
                result['grenade_actions']=[dict(event=x,result=self.resolve(x)) for x in events]
        return result

    def snapshot(self):
        out=super().snapshot()
        if hasattr(self,'grenades'):out['area']=dict(grenades=[deepcopy(self.grenades[k]) for k in sorted(self.grenades)],
            walls=[dict(id=k,remaining=w['remaining'],maximum=w['hp']) for k,w in sorted(self.walls.items())])
        return out


def trial(template,data,seed,index,max_rounds,trace,pulse):
    bound=copy(template);bound.rolls=Rolls(seed,index,data['spatial']['encounter']['teams'])
    return encounter(bound,data['spatial']['encounter'],seed,index,max_rounds,trace,pulse)


def prepare(plan):
    bounded(plan,PLAN);rows=[];work=0;size=65536+len(canonical(plan).encode())
    if len({c['label'] for c in plan['cases']})!=len(plan['cases']):fail('$.cases','unique case labels')
    construction=[LIMITS['construction_steps']]
    for case in plan['cases']:
        data=patch(plan['base'],case['changes']);s=Session(data,construction)
        spatial_plan=dict(plan,base=data['spatial'],cases=[dict(label=case['label'],changes=[])])
        baseline,basework=spatial_prepare(spatial_plan);world=s.board.world
        rays=sum(p['width']*p['depth']*p['height'] for p in s.profiles.values())+sum(len(w['cells']) for w in s.walls.values())
        extra=len(data['orders'])*(world['width']*world['height']*world['levels']+(rays+16)*8*(world['width']+world['height']+world['levels']))
        # The old bound is conservative on its own; share the same hard ceiling
        # rather than granting a second geometry budget for area work.
        from .hp_spatial import node_count
        base_geometry=basework//plan['trials']-plan['max_rounds']*(2+len(s.entities)+len(data['spatial']['encounter']['utilities'])+2*len(s.machines))*(512+8*node_count(data['spatial']['encounter']['scene']))
        if base_geometry+extra>LIMITS['geometry_steps']:fail('$.plan','combined paths, rays and blast work within one geometry budget')
        work+=basework+plan['trials']*extra
        receipts=dict(baseline[0]['receipts'],area_policy=deepcopy(data['policy']),grenades=deepcopy(data['grenades']),walls=deepcopy(data['walls']),unsupported=list(UNSUPPORTED))
        size+=len(canonical(receipts).encode())+131072+plan['trials']*128+plan['trace_trials']*(LIMITS['trace_bytes']+len(canonical(s.snapshot()).encode())+plan['max_rounds']*len(s.entities)*1024)
        rows.append(dict(label=case['label'],data=data,template=s,receipts=receipts))
    if work>plan['max_work'] or size>LIMITS['result_bytes']:fail('$.plan','bounded combined area work and results')
    return rows,work
