"""Actual Cipherlight data links sharing a sender's current identity-free sensor contacts."""
from copy import deepcopy
from .engine import canonical
from .expressions import fail
from .spatial_schema import check
from .hp_planning import Session as PlanningSession
from .hp_sensors_policy import decide
from .hp_countersensors import Session as CounterSession,prepare as counter_prepare,trial as counter_trial
from .hp_links_schema import ENGINE,MILESTONE,LIMITS,SCENE,PLAN,RANGES,SIZE_FACTORS,CLASSES
from .research_jobs import patch

UNSUPPORTED=[
    'Approved handheld Cipherlight broadcast Range QI-V 100/300/1,000/3,000/10,000 ft (QVI 30,000) with size factors 0.25/1/3/10/30 and an uninterrupted Line of Light are applied. Every wall or body on the closed ray blocks; Line of Light curvature, relays and alternative routes are not modeled.',
    'Clear-air full Range: weather and environmental factors are not modeled and smoke is transparent. Throughput is ignored because contact text is negligible.',
    'Relayed rows are the sender\'s current own contacts (after countersensors), identity-free, usable only in the same round and never stored or forwarded.',
    'Linking costs zero actions and zero in-encounter MP; operating rates and any action cost for deliberate transmission are open.',
    'A relayed contact can select one investigation step for a declared idle approach recipient and never grants attack permission.',
    'No encryption, interception, jamming, magic-resistant insulation, Prismind transit, guided cables, Magic Mirror feeds or relay networks. Previous sensor, countersensor and planning limits remain. No installation, PC resource, saved-record or canon changes.'
]

def bounded(value,shape):
    if len(canonical(value).encode())>LIMITS['payload_bytes']:fail('$','bounded Cipherlight link request')
    check(value,shape,'$')

class Session(CounterSession):
    def __init__(self,data,budget=None):
        bounded(data,SCENE);super().__init__(data['countersensors'],budget)
        self.link_policy=deepcopy(data['policy']);self.link_devices={};self.send_range={};self.receivers=set();used=set()
        operators={d['actor'] for d in self.sensor_devices.values()}
        for d in data['devices']:
            actor=d['actor'];cid=d['component'];part=self.components.get(cid)
            if d['id'] in self.link_devices or not d['qualification_confirmed']:fail('$.devices','unique explicitly qualified Cipherlight devices')
            if actor not in self.reactive or self.group(actor)!={actor}:fail('$.devices.actor','declared independent observer carries the device')
            if part is None or cid in used or part['classification'] not in CLASSES or part['size'] not in SIZE_FACTORS or part['finished_weight']<=0 or part['quality'] not in RANGES:
                fail('$.devices.component','actual unused positive-Weight Transmitter/Receiver/Transceiver of a named size and Quality I-VI; Junk range unsourced')
            roles=CLASSES[part['classification']]
            expected={'range_feet':RANGES[part['quality']]*SIZE_FACTORS[part['size']]} if 'send' in roles else {}
            if self.ratings(cid)!=expected:fail('$.devices.component','exact approved broadcast Range for sending modules; none for receive-only')
            a=self.assemblies.get(d['assembly'])
            if a is None or a['owner']!=actor or a['component_ids']!=[cid]:fail('$.devices.assembly','owned assembly containing exactly the Cipherlight module')
            if any(cid in other['component_ids'] for aid,other in self.assemblies.items() if aid!=d['assembly']):fail('$.devices','Cipherlight hardware cannot be shared with another assembly')
            if not any(x['actor']==actor and x['equipment']==d['equipment'] and d['assembly'] in x['assemblies'] for x in self.scene['loadouts']):fail('$.devices.equipment','actual equipped loadout pays the module burden')
            used.add(cid);self.link_devices[d['id']]=deepcopy(d)
            if 'send' in roles:self.send_range[actor]=max(self.send_range.get(actor,0),expected['range_feet'])
            if 'receive' in roles:self.receivers.add(actor)
        self.shares={}
        for s in data['shares']:
            sender=s['sender'];recipients=s['recipients']
            if sender in self.shares or sender not in self.send_range or sender not in operators:fail('$.shares.sender','one share per sender carrying a sending module and operating an actual sensor')
            if len(set(recipients))!=len(recipients) or sender in recipients or any(r not in self.receivers or self.entities[r]['team']!=self.entities[sender]['team'] for r in recipients):
                fail('$.shares.recipients','unique distinct same-team recipients carrying receiving modules')
            self.shares[sender]=sorted(recipients)
        self.link_investigators=list(data['investigate']);listeners={r for rs in self.shares.values() for r in rs}
        if len(set(self.link_investigators))!=len(self.link_investigators) or any(a not in listeners or a in self.investigators or self.reactive[a]['movement']!='approach_visible' for a in self.link_investigators):
            fail('$.investigate','unique approach recipients not already sensor investigators')
        self.links_active=bool(self.shares)
        for actor in sorted(set(self.shares)|listeners):
            if self.link_ceiling(actor)>LIMITS['policy_geometry_steps']:fail('$.shares','worst-case link and recipient work within existing geometry ceiling')
        self.reset_links()
        if self.links_active:
            for m in self.metrics.values():m.update(link_broadcasts=0,link_deliveries=0,link_contacts_received=0)
        self.initial['metrics']=deepcopy(self.metrics)

    def link_ceiling(self,actor):
        """Worst-case extra geometry for one decision: sender rays, or a recipient's observation and route."""
        world=self.spatial_scene['world'];volumes=[v['width']*v['depth']*v['height'] for v in self.profiles.values()]
        own=self.profiles[actor];volume=own['width']*own['depth']*own['height']
        ray=volume*max(volumes)*(8*(world['width']+world['height']+world['levels'])+1)+sum(volumes)
        path=world['width']*world['height']*world['levels']*8*volume+sum(volumes)+volume
        out=len(self.shares.get(actor,()))*ray
        if self.listener_only(actor):out+=(len(self.entities)-1)*ray+(path if actor in self.link_investigators else 0)
        return out

    def listener_only(self,actor):
        return actor in {r for rs in self.shares.values() for r in rs} and not any(d['actor']==actor for d in self.sensor_devices.values())

    def reset_links(self):
        self.relayed={};self.link_log=[];self.links_truncated=False

    def fresh(self):
        s=super().fresh();s.__class__=Session;s.reset_links();return s

    def broadcast(self,sender,rows):
        delivered=[]
        if self.conscious(sender):
            profile=dict(range_feet=self.send_range[sender],smoke_sense=True,ignore_smoke=True)
            for r in self.shares[sender]:
                if r not in self.positions or not self.conscious(r):continue
                if not self.board.delivery(sender,r,profile,self.positions,self.group(sender)|self.group(r))['allowed']:continue
                self.relayed.setdefault(r,{})[sender]=(self.round,[dict(deepcopy(c),observed_round=self.round) for c in rows])
                self.metrics[r]['link_contacts_received']+=len(rows);delivered.append(r)
        m=self.metrics[sender];m['link_broadcasts']+=1;m['link_deliveries']+=len(delivered)
        if len(self.link_log)<LIMITS['link_records']:self.link_log.append(dict(round=self.round,sender=sender,contacts=len(rows),delivered=delivered))
        else:self.links_truncated=True

    def sense(self,actor,record=False):
        rows=super().sense(actor,record)
        if not getattr(self,'links_active',False):return rows
        if record and actor in self.shares:self.broadcast(actor,rows)
        own=list(self.positions[actor]) if actor in self.positions else None
        relayed=[c for _,(rnd,cs) in sorted(self.relayed.get(actor,{}).items()) if rnd==self.round for c in cs if c['position']!=own]
        if not relayed:return rows
        unique={(tuple(c['position']),c['family'],c['sensor']):c for c in relayed+rows}
        return [unique[k] for k in sorted(unique)][:LIMITS['contacts_per_sample']]

    def investigating(self,actor):
        return super().investigating(actor) or (actor in getattr(self,'link_investigators',()) and not (actor in self.planners and self.planners[actor]['goal_zone'] is not None))

    def decision(self,actor,phase,record=False):
        if not getattr(self,'links_active',False) or actor not in self.reactive or not self.listener_only(actor):return super().decision(actor,phase,record)
        # A receive-only listener uses the same pure sensor selector over relayed rows.
        logged=len(self.decision_log)
        base=PlanningSession.decision(self,actor,phase,record)
        observation=self.sensor_observe(actor,record)
        result=decide(observation,self.reactive[actor],self.sensor_policy,self.investigating(actor),phase,base)
        if record:
            if len(self.contact_log)<LIMITS['contact_records']:self.contact_log.append(dict(round=self.round,actor=actor,phase=phase,contacts=len(observation['contacts']),contact_target=deepcopy(result['contact_target'])))
            else:self.contacts_truncated=True
            if result['contact_target'] is not None:
                m=self.metrics[actor];m['tactic_moves_selected']+=1;m['sensor_contact_moves']+=1
                if actor in self.planners:m['planning_moves']+=1
                if len(self.decision_log)>logged:self.decision_log[-1]=dict(round=self.round,**deepcopy(result))
        return result

    def snapshot(self):
        out=super().snapshot()
        if getattr(self,'links_active',False):out['links']=dict(policy=deepcopy(self.link_policy),devices=[deepcopy(d) for _,d in sorted(self.link_devices.items())],
            shares=[dict(sender=s,recipients=list(r)) for s,r in sorted(self.shares.items())],investigate=list(self.link_investigators),
            broadcasts=deepcopy(self.link_log),broadcasts_truncated=self.links_truncated)
        return out

def trial(template,data,seed,index,max_rounds,trace,pulse):return counter_trial(template,data['countersensors'],seed,index,max_rounds,trace,pulse)

def prepare(plan):
    bounded(plan,PLAN);rows=[];work=0;size=len(canonical(plan).encode());budget=[LIMITS['construction_steps']]
    if plan['trials']%2:fail('$.trials','even paired link trials')
    for case in plan['cases']:
        data=patch(plan['base'],case['changes']);s=Session(data,budget)
        old,bw=counter_prepare(dict(plan,base=data['countersensors'],cases=[dict(label=case['label'],changes=[])]))
        actors=sorted(set(s.shares)|{r for rs in s.shares.values() for r in rs})
        ceilings={a:s.link_ceiling(a) for a in actors}
        work+=bw+plan['trials']*plan['max_rounds']*sum(2*c for c in ceilings.values())
        receipts=dict(old[0]['receipts'],links=dict(policy=deepcopy(data['policy']),devices=deepcopy(data['devices']),shares=deepcopy(data['shares']),
            investigate=list(data['investigate']),send_range_feet=dict(sorted(s.send_range.items())),geometry_ceiling=ceilings),unsupported=list(UNSUPPORTED))
        size+=len(canonical(receipts).encode())+131072+plan['trials']*256+plan['trace_trials']*(LIMITS['trace_bytes']+len(canonical(s.snapshot()).encode())+LIMITS['link_records']*1024+LIMITS['contact_records']*1024)
        rows.append(dict(label=case['label'],data=data,template=s,receipts=receipts))
    if len({c['label'] for c in plan['cases']})!=len(rows) or plan['trials']*len(rows)>LIMITS['encounters'] or work>plan['max_work'] or size>LIMITS['result_bytes']:fail('$.plan','bounded unique link cases, work, trials and results')
    return rows,work
