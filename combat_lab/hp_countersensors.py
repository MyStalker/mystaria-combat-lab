"""Approved countersensor concealment tiers against actual handheld sensor samples."""
from copy import deepcopy
from .engine import canonical
from .expressions import fail
from .spatial_schema import check
from .hp_sensors import Session as SensorSession,prepare as sensors_prepare,trial as sensors_trial
from .hp_sensors_schema import RANGES
from .hp_countersensors_schema import ENGINE,MILESTONE,LIMITS,SCENE,PLAN,SIZES,MODALITIES
from .research_jobs import patch

UNSUPPORTED=[
    'Effective concealment tier max(0, Countersensor Quality + equipment size - target size) and higher-tier defeat of the matching mechanical sensing mode are approved. The equal-tier even contest and the lower-tier check have no approved formula: equal follows the declared policy and lower is always detected.',
    'Coverage is the owner body only, for the declared modality (mana or acoustic); several matching modules do not stack (highest tier applies). Projected concealment fields, holograms, spoofing and Counterwave Stealth bonuses are not modeled.',
    'Target body size categories are explicit declarations; footprint size is never converted to a size category.',
    'Countersensor operating MP, activation, Hex and computation tariffs are open and charged as zero while equipped.',
    'Normal vision, memory, reports and unrelated sensors are unaffected. Previous sensor, planning, memory/report and spatial/defense limits remain. No installation, PC resource, saved-record or canon changes.'
]

def bounded(value,shape):
    if len(canonical(value).encode())>LIMITS['payload_bytes']:fail('$','bounded countersensor request')
    check(value,shape,'$')

class Session(SensorSession):
    def __init__(self,data,budget=None):
        bounded(data,SCENE);super().__init__(data['sensors'],budget)
        self.counter_policy=deepcopy(data['policy']);self.target_sizes={}
        for t in data['target_sizes']:
            if t['body'] in self.target_sizes or t['body'] not in self.entities:fail('$.target_sizes','one declared size category per actual body')
            self.target_sizes[t['body']]=t['size']
        self.countermeasures={};self.concealment={};used=set()
        for c in data['countersensors']:
            owner=c['owner'];cid=c['component'];part=self.components.get(cid)
            if c['id'] in self.countermeasures or not c['qualification_confirmed']:fail('$.countersensors','unique explicitly qualified countersensors')
            if owner not in self.entities or owner not in self.target_sizes:fail('$.countersensors.owner','actual body with a declared size category')
            if part is None or cid in used or part['classification']!='countersensor' or part['size'] not in SIZES or part['finished_weight']<=0 or not 0<=part['quality']<=6:
                fail('$.countersensors.component','actual unused positive-Weight countersensor module of a named size and Quality Junk-VI')
            a=self.assemblies.get(c['assembly'])
            if a is None or a['owner']!=owner or a['component_ids']!=[cid]:fail('$.countersensors.assembly','owned assembly containing exactly the countersensor module')
            if any(cid in other['component_ids'] for aid,other in self.assemblies.items() if aid!=c['assembly']):fail('$.countersensors','countersensor hardware cannot be shared with another assembly')
            if not any(x['actor']==owner and x['equipment']==c['equipment'] and c['assembly'] in x['assemblies'] for x in self.scene['loadouts']):fail('$.countersensors.equipment','actual equipped loadout pays the countersensor burden')
            used.add(cid);self.countermeasures[c['id']]=deepcopy(c)
            tier=max(0,part['quality']+SIZES.index(part['size'])-SIZES.index(self.target_sizes[owner]))
            key=(owner,MODALITIES[c['modality']]);self.concealment[key]=max(tier,self.concealment.get(key,0))
        self.countersensors_active=bool(self.countermeasures)
        if self.countersensors_active and self.sensors_active:
            for m in self.metrics.values():m.update(sensor_concealed=0)
        self.initial['metrics']=deepcopy(self.metrics)

    def concealed(self,body,family,quality):
        tier=self.concealment.get((body,family))
        if tier is None:return False
        if tier!=quality:return tier>quality
        return self.counter_policy['equal']=='equal_tier_even_contest_unresolved_treated_as_concealed_test'

    def sense(self,actor,record=False):
        if not getattr(self,'countersensors_active',False):return super().sense(actor,record)
        rows=[];disrupted=0;samples=0;hidden=0
        if self.sensors_active and self.conscious(actor):
            for sid,d in sorted(self.sensor_devices.items()):
                if d['actor']!=actor:continue
                if d['family']=='echo' and self.effects(actor)['acoustic_scrambled']:disrupted+=1;continue
                samples+=1;q=self.sensor_quality[sid]
                if d['family']=='echo' and q<3:continue
                profile=dict(range_feet=RANGES[d['family']][q],smoke_sense=True,ignore_smoke=True)
                for b in sorted(self.entities):
                    if b in self.group(actor) or b not in self.positions or self.sealed(b):continue
                    if d['family']=='mana' and not self.has_mana(b):continue
                    if self.board.delivery(actor,b,profile,self.positions,self.group(actor)|self.group(b))['allowed']:
                        # The comparison follows the actual sample; no hidden identity reaches the observer.
                        if self.concealed(b,d['family'],q):hidden+=1;continue
                        rows.append(dict(position=list(self.positions[b]),profile=self.shape_view(b),family=d['family'],sensor=sid,observed_round=self.round))
        rows.sort(key=lambda c:(c['position'],c['family'],c['sensor']));rows=rows[:LIMITS['contacts_per_sample']]
        if record and self.sensors_active:
            m=self.metrics[actor];m['sensor_samples']+=samples;m['sensor_disrupted']+=disrupted;m['sensor_contacts']+=len(rows);m['sensor_concealed']+=hidden
        return rows

    def fresh(self):
        s=super().fresh();s.__class__=Session;return s

    def tiers(self):
        return [dict(body=b,family=f,tier=t) for (b,f),t in sorted(self.concealment.items())]

    def snapshot(self):
        out=super().snapshot()
        if getattr(self,'countersensors_active',False):out['countersensors']=dict(policy=deepcopy(self.counter_policy),devices=[deepcopy(c) for _,c in sorted(self.countermeasures.items())],
            target_sizes=dict(sorted(self.target_sizes.items())),tiers=self.tiers())
        return out

def trial(template,data,seed,index,max_rounds,trace,pulse):return sensors_trial(template,data['sensors'],seed,index,max_rounds,trace,pulse)

def prepare(plan):
    bounded(plan,PLAN);rows=[];work=0;size=len(canonical(plan).encode());budget=[LIMITS['construction_steps']]
    if plan['trials']%2:fail('$.trials','even paired countersensor trials')
    for case in plan['cases']:
        data=patch(plan['base'],case['changes']);s=Session(data,budget)
        old,bw=sensors_prepare(dict(plan,base=data['sensors'],cases=[dict(label=case['label'],changes=[])]))
        # The comparison is a constant-time lookup per already charged sensor ray.
        work+=bw
        receipts=dict(old[0]['receipts'],countersensors=dict(policy=deepcopy(data['policy']),devices=deepcopy(data['countersensors']),
            target_sizes=deepcopy(data['target_sizes']),tiers=s.tiers()),unsupported=list(UNSUPPORTED))
        size+=len(canonical(receipts).encode())+131072+plan['trials']*256+plan['trace_trials']*(LIMITS['trace_bytes']+len(canonical(s.snapshot()).encode())+LIMITS['contact_records']*1024)
        rows.append(dict(label=case['label'],data=data,template=s,receipts=receipts))
    if len({c['label'] for c in plan['cases']})!=len(rows) or plan['trials']*len(rows)>LIMITS['encounters'] or work>plan['max_work'] or size>LIMITS['result_bytes']:fail('$.plan','bounded unique countersensor cases, work, trials and results')
    return rows,work
