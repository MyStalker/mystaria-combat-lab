"""Actual handheld Mana Sensor/Echosounder sampling over the frozen planning scheduler."""
from copy import deepcopy
from .engine import canonical
from .expressions import fail
from .spatial_schema import check
from .hp_planning import Session as PlanningSession,prepare as planning_prepare,trial as planning_trial
from .hp_sensors_policy import decide
from .hp_sensors_schema import ENGINE,MILESTONE,LIMITS,SCENE,PLAN,RANGES,CLASSES
from .research_jobs import patch

UNSUPPORTED=[
    'Handheld Mana Sensor and Echosounder hardware only. Approved working ranges, Echosounder detail tiers, no Mana Sensor wall penetration and Sonic acoustic disruption are applied; matched hardware Quality, the in-encounter operating MP/action tariff, body obstruction and natural creature mana strength remain unresolved research policies.',
    'Echosounder through-wall mapping and its qualitative material attenuation (wood good, stone moderate, reinforced poor, insulation blocked) are not modeled: every closed wall or body blocks a sample, which can only under-detect.',
    'Contacts carry position and footprint only: no identity, faction, targetable state, sheets, resources, intentions, future RNG or tracking across samples.',
    'A contact can select one investigation step for an idle approach actor. It never grants attack permission; physical offense still requires own current normal vision and actual native delivery.',
    'No countersensors/concealment contests, Counterwave echo suppression, Magic Mirror optics, Physical Sensors, sensor fusion, machine/remote feeds, relays, ping noise revealing the operator, larger equipment or racial/Prismind intelligence equivalence.',
    'Previous planning, memory/report and spatial/defense limits remain. No installation, PC resource, saved-record or canon changes.'
]

def bounded(value,shape):
    if len(canonical(value).encode())>LIMITS['payload_bytes']:fail('$','bounded sensor contact request')
    check(value,shape,'$')

class Session(PlanningSession):
    def __init__(self,data,budget=None):
        bounded(data,SCENE);super().__init__(data['planning'],budget)
        self.sensor_policy=deepcopy(data['policy']);self.sensor_devices={};self.sensor_quality={};used=set()
        for d in data['sensors']:
            actor=d['actor'];sid=d['id'];family=d['family']
            if sid in self.sensor_devices or not d['qualification_confirmed']:fail('$.sensors','unique explicitly qualified sensor devices')
            if actor not in self.reactive or self.group(actor)!={actor}:fail('$.sensors','declared independent observer operates the sensor')
            names=[d['sensor'],d['orb']]+([d['projector']] if family=='echo' else [])
            if (d['projector'] is None)!=(family=='mana'):fail('$.sensors.projector','Echosounder needs an actual Sonic Projector; Mana Sensor has none')
            parts=[self.components.get(c) for c in names]
            if any(p is None for p in parts) or len(set(names))!=len(names) or used&set(names):fail('$.sensors','actual distinct unused sensor hardware')
            wanted=(CLASSES[family][0],'orb')+CLASSES[family][1:]
            if tuple(p['classification'] for p in parts)!=wanted:fail('$.sensors','actual sensor, Orb and Echosounder projector classifications')
            q=parts[0]['quality']
            if any(p['size']!='handheld' or p['quality']!=q or p['finished_weight']<=0 for p in parts) or q not in RANGES[family]:fail('$.sensors','positive-Weight matched handheld Quality I-VI hardware; Junk range unsourced')
            if self.ratings(d['sensor'])!={'range_feet':RANGES[family][q]}:fail('$.sensors','exact approved working sensor range; no arbitrary override')
            a=self.assemblies.get(d['assembly'])
            if a is None or a['owner']!=actor or set(a['component_ids'])!=set(names) or len(a['component_ids'])!=len(names):fail('$.sensors.assembly','owned assembly containing exactly the bound sensor hardware')
            if any(set(names)&set(other['component_ids']) for aid,other in self.assemblies.items() if aid!=d['assembly']):fail('$.sensors','sensor hardware cannot be shared with another assembly')
            if not any(x['actor']==actor and x['equipment']==d['equipment'] and d['assembly'] in x['assemblies'] for x in self.scene['loadouts']):fail('$.sensors.equipment','actual equipped loadout pays the sensor burden')
            used|=set(names);self.sensor_devices[sid]=deepcopy(d);self.sensor_quality[sid]=q
        self.investigators=list(data['investigate'])
        if len(set(self.investigators))!=len(self.investigators) or any(a not in self.reactive or self.reactive[a]['movement']!='approach_visible' or not any(d['actor']==a for d in self.sensor_devices.values()) for a in self.investigators):
            fail('$.investigate','unique approach actors operating actual sensors')
        self.sensors_active=bool(self.sensor_devices)
        for actor in sorted({d['actor'] for d in self.sensor_devices.values()}):
            if self.sensor_ceiling(actor)>LIMITS['policy_geometry_steps']:fail('$.sensors','worst-case sensor sample/investigation work within existing geometry ceiling; reduce devices, map or footprints')
        self.reset_sensors()
        if self.sensors_active:
            for m in self.metrics.values():m.update(sensor_samples=0,sensor_contacts=0,sensor_disrupted=0,sensor_contact_moves=0)
        self.initial['metrics']=deepcopy(self.metrics)

    def sensor_ceiling(self,actor):
        """Worst-case extra geometry for one sensor-operating decision call."""
        world=self.spatial_scene['world'];volumes=[v['width']*v['depth']*v['height'] for v in self.profiles.values()]
        own=self.profiles[actor];volume=own['width']*own['depth']*own['height']
        ray=volume*max(volumes)*(8*(world['width']+world['height']+world['levels'])+1)+sum(volumes)
        path=world['width']*world['height']*world['levels']*8*volume+sum(volumes)+volume
        devices=sum(d['actor']==actor for d in self.sensor_devices.values())
        # One extra restricted normal-sight observation, every device sample,
        # and at most one investigation route for a declared investigator.
        return (1+devices)*(len(self.entities)-1)*ray+(path if actor in getattr(self,'investigators',()) else 0)

    def reset_sensors(self):
        self.contact_log=[];self.contacts_truncated=False

    def fresh(self):
        s=super().fresh();s.__class__=Session;s.reset_sensors();return s

    def sealed(self,body):
        return any(st['occupant']==body and self.machines[mid]['closed_cockpit'] and self.vitals[mid]['hp']>self.vitals[mid]['maximum']/2 for mid,st in self.machine_states.items())

    def has_mana(self,body):
        return any(self.pools[p]['unit']=='MP' and self.pools[p]['owner']==body for p in self.entities[body]['pool_ids'] if p in self.pools)

    def sense(self,actor,record=False):
        rows=[];disrupted=0;samples=0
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
                        rows.append(dict(position=list(self.positions[b]),profile=self.shape_view(b),family=d['family'],sensor=sid,observed_round=self.round))
        rows.sort(key=lambda c:(c['position'],c['family'],c['sensor']));rows=rows[:LIMITS['contacts_per_sample']]
        if record and self.sensors_active:
            m=self.metrics[actor];m['sensor_samples']+=samples;m['sensor_disrupted']+=disrupted;m['sensor_contacts']+=len(rows)
        return rows

    def sensor_observe(self,actor,record=False):
        if actor not in self.reactive:fail('$.actor','actual declared observer')
        planning=dict(awareness=self.awareness_observe(actor),goal_anchors=deepcopy(self.goal_anchors.get(actor,[])))
        return dict(planning=planning,contacts=self.sense(actor,record))

    def investigating(self,actor):
        return actor in self.investigators and not (actor in self.planners and self.planners[actor]['goal_zone'] is not None)

    def decision(self,actor,phase,record=False):
        if not self.sensors_active or actor not in self.reactive or not any(d['actor']==actor for d in self.sensor_devices.values()):return super().decision(actor,phase,record)
        logged=len(self.decision_log)
        base=super().decision(actor,phase,record)
        observation=self.sensor_observe(actor,record)
        result=decide(observation,self.reactive[actor],self.sensor_policy,self.investigating(actor),phase,base)
        if record:
            if len(self.contact_log)<LIMITS['contact_records']:self.contact_log.append(dict(round=self.round,actor=actor,phase=phase,contacts=len(observation['contacts']),contact_target=deepcopy(result['contact_target'])))
            else:self.contacts_truncated=True
            if result['contact_target'] is not None:
                m=self.metrics[actor];m['tactic_moves_selected']+=1;m['sensor_contact_moves']+=1
                if actor in self.planners:m['planning_moves']+=1
                # Replace only this call's held decision record; no duplicate count.
                if len(self.decision_log)>logged:self.decision_log[-1]=dict(round=self.round,**deepcopy(result))
        return result

    def snapshot(self):
        out=super().snapshot()
        if getattr(self,'sensors_active',False):out['sensors']=dict(policy=deepcopy(self.sensor_policy),devices=[deepcopy(d) for _,d in sorted(self.sensor_devices.items())],
            investigate=list(self.investigators),samples=deepcopy(self.contact_log),samples_truncated=self.contacts_truncated)
        return out

def trial(template,data,seed,index,max_rounds,trace,pulse):return planning_trial(template,data['planning'],seed,index,max_rounds,trace,pulse)

def prepare(plan):
    bounded(plan,PLAN);rows=[];work=0;size=len(canonical(plan).encode());budget=[LIMITS['construction_steps']]
    if plan['trials']%2:fail('$.trials','even paired sensor trials')
    for case in plan['cases']:
        data=patch(plan['base'],case['changes']);s=Session(data,budget)
        old,bw=planning_prepare(dict(plan,base=data['planning'],cases=[dict(label=case['label'],changes=[])]))
        # Disabled sensors take the exact planning path and are charged nothing new.
        # Each operator is charged its worst-case extra work for both decision phases.
        extra=sum(2*s.sensor_ceiling(a) for a in sorted({d['actor'] for d in s.sensor_devices.values()}))
        ceilings={a:s.sensor_ceiling(a) for a in sorted({d['actor'] for d in s.sensor_devices.values()})}
        work+=bw+plan['trials']*plan['max_rounds']*extra
        receipts=dict(old[0]['receipts'],sensors=dict(policy=deepcopy(data['policy']),devices=deepcopy(data['sensors']),investigate=list(data['investigate']),
            ranges_feet={sid:RANGES[d['family']][s.sensor_quality[sid]] for sid,d in s.sensor_devices.items()},geometry_ceiling=ceilings),unsupported=list(UNSUPPORTED))
        size+=len(canonical(receipts).encode())+131072+plan['trials']*256+plan['trace_trials']*(LIMITS['trace_bytes']+len(canonical(s.snapshot()).encode())+(LIMITS['contact_records']*1024 if s.sensors_active else 0))
        rows.append(dict(label=case['label'],data=data,template=s,receipts=receipts))
    if len({c['label'] for c in plan['cases']})!=len(rows) or plan['trials']*len(rows)>LIMITS['encounters'] or work>plan['max_work'] or size>LIMITS['result_bytes']:fail('$.plan','bounded unique sensor cases, work, trials and results')
    return rows,work
