"""Mission sequences: ordered hp-team-1 encounters with explicit travel, rest and service.

The party's actual state crosses steps; nothing refills unless a declared step
applies an approved rule. Each encounter runs the unchanged hp-team-1 trial on a
fresh encounter Session whose party HP, Shimmer, pools, stock and destroyed
hardware are replaced by the carried values before the first event.
"""
from copy import copy,deepcopy
from fractions import Fraction
from math import ceil
from .engine import canonical
from .expressions import fail
from .spatial_schema import check
from .research_jobs import patch
from .powered_jobs import digest
from .hp_defense import spatial
from .hp_team import Session as TeamSession,prepare as team_prepare,trial as team_trial
from .hp_mission_schema import ENGINE,MILESTONE,LIMITS,SCENE,PLAN,CONDITIONS,TRAVEL_MILES_PER_DAY,FUEL_DENSITY

F=lambda x:Fraction(str(x)) if not isinstance(x,Fraction) else x
UNSUPPORTED=[
    'Party HP, Hero Shimmer reserve/state, every party pool (personal MP, Codex, Hex Cells, consumable stock), destroyed machines and the knockout count carry between steps. Positions, statuses, conditions, magical Sleep, fields, barriers, Hardlight forms and round clocks reset for each encounter because steps are hours apart; this reset is a labeled test policy.',
    'Opponent bodies are local to their encounter: the same ID in two encounters is two different opponents. Every party-team body in an encounter must be a declared party member; party-owned grenades and launchers reject until their stock is carried.',
    'Daytime MP recovery (approved 50% per day) accrues only on travel steps, prorated by the fraction of a travel day, and returns each colour toward its mission-start share. Waiting, combat and service time grant no recovery. Drakyn feeding-only reservoirs never recover.',
    'A rest step is one qualifying night of sleep and long rest: personal MP to full (approved 100% per night), Hero HP +50% (+100% with medical attention), ordinary HP +10% (+20%), Shimmer reserve full and the knockout count reset. The 24-hour Break timer route, heal burn, Toxicity and wound healing are not modelled.',
    'A defeated Hero follows the approved knockout rule: 1 hour (first since a long rest) or 8 hours (later), natural awakening at ceil(10%) of maximum HP; the party waits. Defeated non-Heroes stay incapacitated for the rest of the mission because no recovery rule is approved.',
    'Field repair restores machine HP equal to the repairer\'s defensive spell Power per application (approved). The lab maps that Power to an actual magical profile with a utility spell permission; applications, MP tariff, timing and the absence of a maximum-HP change are declared test inputs. Destroyed machines are not repaired.',
    'Service refuels declared party hardware pools toward their mission-start contents from the purchased fuel store (approved daily refuelling stop, approved cargo densities for tonnage) without personal Hex; Hex Cell collection empties declared cells. Refuel prices, decay, recharge time and Hex waste per MP stay open.',
    'Travel uses the approved 24 miles per day on a default road, 12 on difficult and 6 on very difficult ground. Party machines are carried unpowered: routine propulsion cost, vehicle speed and travel hazards are not modelled. Exploration is not modelled.',
    'Mission success needs every encounter won by the party team and every step completed. No new canon, installation, PC resource or saved-record changes.'
]


def bounded(value,shape):
    if len(canonical(value).encode())>LIMITS['payload_bytes']:fail('$','bounded mission request')
    check(value,shape,'$')


def encounter_scenario(team):
    return spatial(team['links']['countersensors']['sensors']['planning']['awareness']['tactics']['scenario']['environment']['defense'])['encounter']


def plain(value):
    if isinstance(value,Fraction):return int(value) if value.denominator==1 else float(value)
    if isinstance(value,dict):return {k:plain(v) for k,v in value.items()}
    if isinstance(value,(list,tuple)):return [plain(v) for v in value]
    if isinstance(value,set):return sorted(plain(v) for v in value)
    return value


def number(value):
    value=F(value);return int(value) if value.denominator==1 else value


_CARRIERS={}
def carrier(cls):
    """Subclass whose fresh() replaces party state before the first encounter event."""
    if cls not in _CARRIERS:
        def fresh(self):
            s=super(_CARRIERS[cls],self).fresh()
            state=s.__dict__.pop('_mission_state');sink=s.__dict__.pop('_mission_sink')
            for e,v in state['vitals'].items():s.vitals[e]=deepcopy(v)
            for e,g in state['guards'].items():s.guards[e]=deepcopy(g)
            for m,d in state['destroyed'].items():s.machine_states[m]['destroyed']=d
            for p,a in state['pools'].items():s.network.amounts[p]=dict(a)
            for e in state['guards']:s.rebase(e)
            sink.append(s);return s
        _CARRIERS[cls]=type('Carried'+cls.__name__,(cls,),dict(fresh=fresh))
    return _CARRIERS[cls]


def leg_seed(seed,k):return seed if k==0 else int(digest([seed,k,'hp-mission-leg'])[:8],16)


class Mission:
    def __init__(self,data,budget=None,legs=None):
        bounded(data,SCENE);self.data=deepcopy(data);party=data['party'];self.party=sorted(party)
        if len(set(party))!=len(party):fail('$.party','unique actual party bodies')
        steps=data['steps'];encounters=[s for s in steps if s['kind']=='encounter']
        if len({s['label'] for s in steps})!=len(steps):fail('$.steps','unique step labels')
        if not encounters or len(encounters)>LIMITS['encounter_steps']:fail('$.steps','one to four encounter steps')
        budget=budget if budget is not None else [LIMITS['construction_steps']]
        self.legs=[]
        for i,st in enumerate(encounters):
            d=patch(data['base'],st['changes']);s=legs[i] if legs else TeamSession(d,budget)
            self.legs.append(dict(label=st['label'],data=d,template=s,teams=list(encounter_scenario(d)['teams'])))
        first=self.legs[0]['template']
        if set(party)-set(first.entities):fail('$.party','actual bodies of the first encounter')
        teams={first.entities[e]['team'] for e in party}
        if len(teams)!=1:fail('$.party','one party team')
        self.team=teams.pop();self.identity=self.party_identity(first)
        for leg in self.legs:
            s=leg['template']
            if set(party)-set(s.entities) or self.team not in leg['teams']:fail('$.steps.changes','every encounter contains the whole party on its team')
            if {e for e,v in s.entities.items() if v['team']==self.team}!=set(party):fail('$.party','every party-team body in each encounter is a declared party member')
            if self.party_identity(s)!=self.identity:fail('$.steps.changes','identical party construction, hardware, pools and stock in every encounter')
            owned=[g for g in getattr(s,'grenades',{}).values() if g['body'] in party]+[l for l in getattr(s,'launchers',{}).values() if l['body'] in party]
            if owned:fail('$.party','party grenades and launchers reject until their stock is carried between encounters')
        self.characters=[e for e in self.party if e in first.characters];self.machines=[e for e in self.party if e in first.machines]
        self.heroes={e for e in self.characters if first.characters[e]['hero']}
        self.pools={p:first.pools[p] for p in sorted(first.pools) if first.pools[p]['owner'] in party}
        self.start_contents={p:{c['color']:F(c['amount']) for c in self.pools[p]['contents']} for p in self.pools}
        self.personal={}
        for p,d in self.pools.items():
            if d['kind']!='personal_mana':continue
            if sum(self.start_contents[p].values())!=F(d['capacity']):fail('$.pools','party personal reservoirs start full so maximum MP is unambiguous')
            self.personal[d['owner']]=p
        self.feeding_only={e for e in self.characters if first.characters[e]['stats'].get('mana_recovery')=='feeding_only'}
        self.repair_power={}
        for st in steps:
            if st['kind']!='service':continue
            for p in st['refuel']:
                d=self.pools.get(p)
                if d is None or d['kind'] in ('personal_mana','hex_cell','consumable') or d['unit']!='MP' or first.roles.get(p)!='hardware':fail('$.steps.refuel','actual party hardware MP pools')
            for p in st['hex_collection']:
                if p not in self.pools or self.pools[p]['kind']!='hex_cell':fail('$.steps.hex_collection','actual party Hex Cells')
            if len(set(st['refuel']))!=len(st['refuel']) or len(set(st['hex_collection']))!=len(st['hex_collection']):fail('$.steps','unique serviced pools')
            for r in st['repairs']:
                a=r['repairer']
                if a not in self.characters or r['machine'] not in self.machines:fail('$.steps.repairs','party character repairing a party machine')
                c=first.characters[a];profile=next((x for x in c['profiles'] if x['id']==r['profile']),None)
                spells={x['id'] for x in c['configuration']['build']['permissions'] if x['kind']=='spell' and 'utility' in x['effects']}
                if profile is None or profile['kind']!='magical' or not spells&set(profile['permission_ids']):fail('$.steps.repairs','actual magical profile with a utility spell permission')
                if r['mp_per_application'] and (a not in self.personal or r['color'] not in self.start_contents[self.personal[a]]):fail('$.steps.repairs','actual personal reservoir colour for the declared repair tariff')
                self.repair_power[(a,r['profile'])]=F(profile['raw_damage'])
        colors=[x['color'] for x in data['fuel']['stores']]
        if len(set(colors))!=len(colors):fail('$.fuel.stores','one store per colour')

    def party_identity(self,s):
        rows={}
        for e in self.party:
            rows[e]=dict(entity=s.entities[e],character=s.characters[e]['configuration'] if e in s.characters else None,
                machine=s.machines.get(e),assemblies=[s.assemblies[a] for a in sorted(s.assemblies) if s.assemblies[a]['owner']==e],
                components=[s.components[c] for c in sorted(s.components) if s.owners.get(c)==e],
                pools=[dict(s.pools[p],role=s.roles.get(p)) for p in sorted(s.pools) if s.pools[p]['owner']==e],
                weapons=[s.weapons[w] for w in sorted(s.weapons) if s.weapons[w]['owner']==e],
                vitals=s.vitals.get(e),guard=s.guards.get(e),link=s.links.get(e))
        return digest(plain(rows))

    def start(self):
        s=self.legs[0]['template'].fresh()
        return dict(vitals={e:deepcopy(s.vitals[e]) for e in self.party if e in s.vitals},
            guards={e:deepcopy(s.guards[e]) for e in self.party if e in s.guards},
            destroyed={m:s.machine_states[m]['destroyed'] for m in self.machines},
            pools={p:dict(s.network.amounts[p]) for p in self.pools},knockouts={e:0 for e in self.characters},defeated=[],
            fuel={x['color']:F(x['amount']) for x in self.data['fuel']['stores']},
            clock=dict(miles=Fraction(0),travel_days=Fraction(0),nights=0,waiting_hours=0,returned=False))

    def summary(self,state):
        out={}
        for e in self.party:
            row=dict(hp=plain(state['vitals'][e]['hp']),maximum=plain(state['vitals'][e]['maximum'])) if e in state['vitals'] else {}
            if e in state['guards']:row.update(reserve=plain(state['guards'][e]['remaining']),reserve_maximum=plain(state['guards'][e]['maximum']),guard=state['guards'][e]['state'])
            if e in self.personal:row['mp']=plain(sum(state['pools'][self.personal[e]].values()))
            if e in state['destroyed']:row['destroyed']=state['destroyed'][e]
            if e in state['knockouts']:row['knockouts']=state['knockouts'][e]
            out[e]=row
        return out

    def recover(self,pool,fraction,amounts):
        start=self.start_contents[pool];capacity=sum(start.values());gained=Fraction(0)
        if not capacity:return gained
        for color,full in start.items():
            add=min(max(Fraction(0),full-amounts.get(color,Fraction(0))),fraction*full)
            if add:amounts[color]=amounts.get(color,Fraction(0))+add;gained+=add
        return gained

    def encounter(self,k,state,seed,index,max_rounds,trace,pulse):
        leg=self.legs[k];sink=[]
        bound=copy(leg['template']);bound.__class__=carrier(type(leg['template']))
        bound._mission_state=state;bound._mission_sink=sink
        r=team_trial(bound,leg['data'],leg_seed(seed,k),index,max_rounds,trace,pulse)
        if r is None:return None,None
        if len(sink)!=1:fail('$.mission','exactly one carried encounter Session per encounter step')
        return r,sink[0]

    def after_encounter(self,s,state):
        for e in state['vitals']:state['vitals'][e]=deepcopy(s.vitals[e])
        for e in state['guards']:state['guards'][e]=deepcopy(s.guards[e])
        for m in state['destroyed']:state['destroyed'][m]=s.machine_states[m]['destroyed']
        for p in state['pools']:state['pools'][p]=dict(s.network.amounts[p])
        knocked=[];waits=[]
        for e in self.characters:
            if e in state['defeated'] or s.alive(e) and e not in getattr(s,'knocked_out',set()):continue
            if e not in self.heroes:state['defeated'].append(e);knocked.append(dict(body=e,hero=False,recovered=False));continue
            hours=1 if state['knockouts'][e]==0 else 8;state['knockouts'][e]+=1;waits.append(hours)
            v=state['vitals'][e];floor_hp=ceil(F(v['maximum'])/10)
            if F(v['hp'])<floor_hp:v['hp']=floor_hp
            knocked.append(dict(body=e,hero=True,count=state['knockouts'][e],unconscious_hours=hours,awake_hp=plain(v['hp'])))
        state['defeated'].sort();state['clock']['waiting_hours']+=max(waits,default=0)
        return knocked

    def travel(self,step,state):
        days=F(step['miles'])/(TRAVEL_MILES_PER_DAY*F(CONDITIONS[step['condition']]));recovered={}
        for e,p in sorted(self.personal.items()):
            if e in state['defeated'] or e in self.feeding_only:continue
            recovered[e]=plain(self.recover(p,days/2,state['pools'][p]))
        c=state['clock'];c['miles']+=F(step['miles']);c['travel_days']+=days
        if step['direction']=='return':c['returned']=True
        return dict(days=plain(days),miles_per_day=plain(TRAVEL_MILES_PER_DAY*F(CONDITIONS[step['condition']])),mp_recovered=recovered)

    def rest(self,step,state):
        healed={};mp={}
        for e in self.characters:
            if e in state['defeated']:continue
            if e in self.personal and e not in self.feeding_only:mp[e]=plain(self.recover(self.personal[e],Fraction(1),state['pools'][self.personal[e]]))
            v=state['vitals'][e];rate=(Fraction(1) if step['medical_attention'] else Fraction(1,2)) if e in self.heroes else (Fraction(1,5) if step['medical_attention'] else Fraction(1,10))
            before=F(v['hp']);v['hp']=number(min(F(v['maximum']),before+rate*F(v['maximum'])));healed[e]=plain(F(v['hp'])-before)
            if e in state['guards']:state['guards'][e].update(remaining=F(state['guards'][e]['maximum']),state='dormant')
            state['knockouts'][e]=0
        state['clock']['nights']+=1
        return dict(hp_restored=healed,mp_recovered=mp)

    def service(self,step,state):
        used={};refuelled={};hexes={};repairs=[]
        for p in step['refuel']:
            amounts=state['pools'][p];got=Fraction(0)
            for color,full in self.start_contents[p].items():
                take=min(max(Fraction(0),full-amounts.get(color,Fraction(0))),state['fuel'].get(color,Fraction(0)))
                if take:amounts[color]=amounts.get(color,Fraction(0))+take;state['fuel'][color]-=take;used[color]=used.get(color,Fraction(0))+take;got+=take
            refuelled[p]=plain(got)
        for p in step['hex_collection']:
            hexes[p]=plain(sum(state['pools'][p].values()));state['pools'][p]={c:Fraction(0) for c in state['pools'][p]}
        for r in step['repairs']:
            a=r['repairer'];m=r['machine'];power=self.repair_power[(a,r['profile'])];v=state['vitals'][m];cost=F(r['mp_per_application'])
            done=0;restored=Fraction(0);stop='applications_complete'
            for _ in range(r['applications']):
                if a in state['defeated']:stop='repairer_incapacitated';break
                if state['destroyed'][m]:stop='destroyed_not_repairable';break
                if F(v['hp'])>=F(v['maximum']):stop='machine_at_maximum';break
                if cost:
                    pool=state['pools'][self.personal[a]]
                    if pool.get(r['color'],Fraction(0))<cost:stop='insufficient_mp';break
                    pool[r['color']]-=cost
                before=F(v['hp']);v['hp']=number(min(F(v['maximum']),before+power));restored+=F(v['hp'])-before;done+=1
            repairs.append(dict(repairer=a,machine=m,power=plain(power),applications=done,hp_restored=plain(restored),mp_spent=plain(cost*done),stop=stop))
        return dict(fuel_used={c:plain(x) for c,x in sorted(used.items())},refuelled=refuelled,hex_collected=hexes,repairs=repairs)

    def run(self,seed,index,max_rounds,trace,pulse):
        state=self.start();records=[];encounters=[];traces=[];metrics={};rounds=0;blocked=0;k=0;fuel_start=dict(state['fuel'])
        success=True;reason='mission_complete';knockouts=0;repaired=Fraction(0)
        for i,step in enumerate(self.data['steps']):
            if not pulse():return None
            row=dict(step=i,label=step['label'],kind=step['kind'])
            if step['kind']=='encounter':
                r,s=self.encounter(k,state,seed,index,max_rounds,trace,pulse)
                if r is None:return None
                teams=self.legs[k]['teams'];winner=teams[r['winner']] if r['winner'] is not None else None
                rounds+=r['rounds'];blocked+=r['blocked_actions']
                for e in self.party:
                    for key,value in r['metrics'].get(e,{}).items():
                        m=metrics.setdefault(e,{});m[key]=m.get(key,0)+value
                knocked=self.after_encounter(s,state);knockouts+=sum(1 for x in knocked if x['hero'])
                row.update(winner=winner,reason=r['reason'],rounds=r['rounds'],knockouts=knocked)
                encounters.append(dict(label=step['label'],winner=winner,reason=r['reason'],rounds=r['rounds']))
                if trace:traces.append(dict(label=step['label'],events=r['trace'],truncated=r['trace_truncated'],final_state=r['state']))
                k+=1
                if winner!=self.team:
                    success=False;reason='encounter_lost' if winner is not None else ('encounter_round_limit' if r['reason']=='round_limit' else 'encounter_'+r['reason'])
            elif step['kind']=='travel':row.update(self.travel(step,state))
            elif step['kind']=='rest':row.update(self.rest(step,state))
            else:
                out=self.service(step,state);row.update(out);repaired+=sum(F(x['hp_restored']) for x in out['repairs'])
            row['party']=self.summary(state);records.append(row)
            if not success:break
        used={c:fuel_start[c]-state['fuel'][c] for c in sorted(fuel_start)}
        clock=state['clock']
        return dict(team=self.team,success=success,reason=reason,completed_steps=len(records) if success else len(records)-1,steps=records,encounters=encounters,
            actual_encounters=len(encounters),rounds=rounds,blocked_actions=blocked,metrics=metrics,party=self.summary(state),
            knockouts=knockouts,defeated=list(state['defeated']),repair_hp=plain(repaired),
            clock=dict(miles=plain(clock['miles']),travel_days=plain(clock['travel_days']),nights=clock['nights'],waiting_hours=clock['waiting_hours'],returned=clock['returned']),
            fuel_used={c:plain(x) for c,x in used.items()},fuel_remaining={c:plain(x) for c,x in sorted(state['fuel'].items())},
            fuel_tonnes_used=plain(sum(used.values(),Fraction(0))/FUEL_DENSITY[self.data['fuel']['medium']]),
            traces=traces if trace else None)

    def schedule(self):
        rows=[];k=0;miles=Fraction(0);days=Fraction(0);nights=0
        for i,step in enumerate(self.data['steps']):
            row=dict(step=i,label=step['label'],kind=step['kind'])
            if step['kind']=='encounter':
                leg=self.legs[k];s=leg['template'];k+=1
                row.update(teams=leg['teams'],opponents=sorted(e for e,v in s.entities.items() if v['team']!=self.team),scene_sha256=digest(leg['data']))
            elif step['kind']=='travel':
                d=F(step['miles'])/(TRAVEL_MILES_PER_DAY*F(CONDITIONS[step['condition']]));miles+=F(step['miles']);days+=d
                row.update(miles=step['miles'],condition=step['condition'],direction=step['direction'],days=plain(d),daytime_mp_fraction=plain(d/2))
            elif step['kind']=='rest':nights+=1;row.update(medical_attention=step['medical_attention'])
            else:row.update(refuel=list(step['refuel']),hex_collection=list(step['hex_collection']),
                repairs=[dict(repairer=r['repairer'],machine=r['machine'],power_per_application=plain(self.repair_power[(r['repairer'],r['profile'])]),applications=r['applications']) for r in step['repairs']])
            rows.append(row)
        stores=sum((F(x['amount']) for x in self.data['fuel']['stores']),Fraction(0))
        return dict(engine=ENGINE,milestone=MILESTONE,party=self.party,team=self.team,party_identity_sha256=self.identity,steps=rows,
            totals=dict(miles=plain(miles),travel_days=plain(days),nights=nights,encounters=len(self.legs)),
            fuel=dict(medium=self.data['fuel']['medium'],stored_mp=plain(stores),tonnes=plain(stores/FUEL_DENSITY[self.data['fuel']['medium']])),
            start=self.summary(self.start()))


def trial(template,data,seed,index,max_rounds,trace,pulse):return template.run(seed,index,max_rounds,trace,pulse)


def prepare(plan):
    bounded(plan,PLAN);rows=[];work=0;size=len(canonical(plan).encode())+65536;budget=[LIMITS['construction_steps']]
    if plan['trials']%2 or len({c['label'] for c in plan['cases']})!=len(plan['cases']):fail('$.plan','even paired mission trials and unique cases')
    encounters=0
    for case in plan['cases']:
        data=patch(plan['base'],case['changes']);bounded(data,SCENE);legs=[];leg_receipts=[];leg_work=0
        for st in [s for s in data['steps'] if s['kind']=='encounter']:
            d=patch(data['base'],st['changes'])
            old,w=team_prepare(dict(config_version=1,base=d,cases=[dict(label=st['label'],changes=[])],trials=plan['trials'],seed=plan['seed'],
                max_rounds=plan['max_rounds'],trace_trials=plan['trace_trials'],max_work=LIMITS['work']))
            legs.append(old[0]['template']);leg_work+=w
            leg_receipts.append(dict(label=st['label'],receipts_sha256=digest(old[0]['receipts']),conservative_work=w))
        m=Mission(data,budget,legs);encounters+=plan['trials']*len(legs)
        work+=leg_work+plan['trials']*len(data['steps'])*4096
        receipts=dict(mission=m.schedule(),encounters=leg_receipts,policy=deepcopy(data['policy']),fuel=deepcopy(data['fuel']),unsupported=list(UNSUPPORTED))
        snapshot=max(len(canonical(plain(l.snapshot())).encode()) for l in legs)
        size+=len(canonical(receipts).encode())+65536+plan['trials']*(4096+2048*len(data['steps']))+plan['trace_trials']*len(legs)*(LIMITS['trace_bytes']+snapshot+65536)
        rows.append(dict(label=case['label'],data=data,template=m,receipts=receipts))
    if encounters>LIMITS['encounters'] or work>plan['max_work'] or size>LIMITS['result_bytes']:fail('$.plan','bounded mission encounters, work and results')
    return rows,work
