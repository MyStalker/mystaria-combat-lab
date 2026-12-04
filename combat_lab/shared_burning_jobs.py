"""Bounded ongoing-body Burning paired studies, separate from historical duels."""
from copy import deepcopy
from math import ceil
import json,time

from . import VERSION,store
from .engine import canonical
from .expressions import fail
from .spatial_schema import check
from .duel_random import EventRolls,SAMPLER
from .research_jobs import patch,uncertainty
from .powered_jobs import digest,node_count,empty as old_empty,add
from .shared_burning_schema import ENGINE,TYPE,MILESTONE,LIMITS,PLAN,BASE
from .shared_burning import Session,bounded,UNSUPPORTED


def prepare(plan):
    bounded(plan,PLAN)
    if plan['trials']%2 or len({c['label'] for c in plan['cases']})!=len(plan['cases']):fail('$.plan','even paired trials and unique case labels')
    if plan['trials']*len(plan['cases'])>LIMITS['encounters']:fail('$.plan','<=4000 total encounters')
    prepared=[];work=0;size=0;budget=[LIMITS['construction_steps']]
    for c in plan['cases']:
        data=patch(plan['base'],c['changes']);check(data,BASE,'$.case');s=Session(data['scene'],budget);ids=data['combatants']
        if len(set(ids))!=2 or set(ids)-set(s.entities) or {st['body'] for st in data['strategies']}!=set(ids):fail('$.plan.base','two real distinct bodies with one strategy each')
        if len({s.entities[e]['team'] for e in ids})!=2:fail('$.plan.combatants','opposing teams')
        for st in data['strategies']:
            if st['actor']!=s.control_actor(st['body']):fail('$.plan.strategies','actual allocated controller')
            if 'source' in st:
                source=s.condition_sources.get(st['source'])
                if source is None or (source['body'] if source['kind']=='mounted' else source['actor'])!=st['body']:fail('$.plan.strategies','actual condition source body')
                if (source['status']=='binding')!=(st['binding_part'] is not None):fail('$.plan.strategies','Binding part only for Binding')
                target=ids[1] if st['body']==ids[0] else ids[0]
                if source['status']=='sonic' and target in s.machines and s.machine_states[target]['occupant'] is None:fail('$.plan','unoccupied Sonic susceptibility unresolved')
                if source['status']=='sonic' and any(e not in s.shared_scene['sonic_qualified'] for e in (s.paired_bodies(target) if target in s.machines else [target])):fail('$.plan','actual qualified Sonic targets')
                if source['status']=='burning' and set(s.paired_bodies(target) if target in s.machines else [target])-set(s.burning_scene['burning_qualified']):fail('$.plan','actual qualified fire receivers')
            elif st['weapon'] not in s.weapons or s.weapons[st['weapon']]['owner']!=st['body']:fail('$.plan.strategies','actual owned weapon')
            if st['body'] in s.machines and s.machines[st['body']]['hardening'] is not None:fail('$.plan','Hardening maintenance is scripted until caster scheduling is implemented')
        if len({st['actor'] for st in data['strategies']})!=2:fail('$.plan','no shared opposing controller')
        participating=set(ids)|{s.machines[e]['operator'] for e in ids if e in s.machines}
        if set(s.entities)!=participating:fail('$.plan','no hidden additional actors; use future group scheduler')
        event_work=512+8*node_count(data['scene'])
        work+=plan['trials']*plan['max_rounds']*16*event_work
        receipts=s.receipts_report();size+=len(canonical(receipts).encode())
        prepared.append(dict(label=c['label'],data=data,template=s,receipts=receipts))
    if work>plan['max_work'] or work>LIMITS['work']:fail('$.plan.max_work',f'worst-case work {work} within declared/global limit; split study')
    size+=len(canonical(plan).encode())+len(prepared)*(plan['trace_trials']*LIMITS['trace_bytes']+plan['trials']*48+32768)
    if size>LIMITS['result_bytes']:fail('$.plan','bounded stored result')
    return prepared,work


def encounter(template,data,seed,trial,max_rounds,trace,pulse):
    s=template.fresh();ids=data['combatants'];seats=ids if trial%2==0 else ids[::-1];rolls=EventRolls(seed,trial//2)
    strategies={x['body']:x for x in data['strategies']};events=[];size=2;truncated=False;reason='timeout';winner=None;round_number=0
    def record(r):
        nonlocal size,truncated
        if not trace:return
        amount=len(canonical(r).encode())+1
        if len(events)<LIMITS['trace_events'] and size+amount<=LIMITS['trace_bytes']:events.append(r);size+=amount
        else:truncated=True
    def turn(actor,rnd,end=False,suffix=''):
        e=dict(kind='turn_end' if end else 'turn_start',id=f't_{actor}_{rnd}_{end}{suffix}',actor=actor,round=rnd)
        if end:e['tick_stability']=[dict(body=b,rolls=[rolls.d20(rnd,seats.index(b) if b in seats else 0,30+2*sorted(s.machines).index(b)),rolls.d20(rnd,seats.index(b) if b in seats else 0,31+2*sorted(s.machines).index(b))]) for b in s.tick_roll_bodies(actor)]
        record(s.resolve(e))
    def outcome():
        physical=[s.alive(e) for e in ids];controllers=[s.alive(strategies[e]['actor']) for e in ids]
        live=[a and b for a,b in zip(physical,controllers)]
        capable=[live[i] and not s.persistent_incapacitation(e) for i,e in enumerate(ids)]
        if not all(live):return (capable.index(True) if sum(capable)==1 else None),('defeat' if not all(physical) else 'controller_defeat') if any(capable) else 'mutual_disable'
        if not all(capable):return (capable.index(True) if any(capable) else None),'incapacitation'
        return None,None
    for round_number in range(1,max_rounds+1):
        if not pulse():return None
        # Explicit experimental preparation: no surprise attack is modeled here.
        # The real operator pays an activation action and real operating MP.
        for body in seats:
            st=strategies[body];actor=st['actor'];seat=seats.index(body)
            if body not in s.machines or not s.alive(body):continue
            mode=s.machine_states[body]['mode'];activate=mode=='autonomous' and not s.machine_states[body]['activated']
            payer=s.machines[body]['operator'] if activate else actor
            if not s.alive(payer):continue
            if payer not in s.open:turn(payer,round_number,suffix='_activation' if activate else '')
            event=dict(kind='activate' if activate else 'operate',id=f'op_{round_number}_{seat}',round=round_number,actor=payer,machine=body,
                burst=False,override=st.get('override',False),sustained_roll=rolls.d20(round_number,seat,10),burst_roll=rolls.d20(round_number,seat,11),
                stability_rolls=[rolls.d20(round_number,seat,12),rolls.d20(round_number,seat,13)])
            record(s.resolve(event))
            if activate:turn(payer,round_number,True,suffix='_activation')
        scores=[rolls.d20(round_number,i,5)+s.interface(e)['stats']['initiative'] for i,e in enumerate(seats)]
        order=seats if scores[0]>=scores[1] else seats[::-1];committed=0;temporarily_disabled=False
        for body in order:
            st=strategies[body];actor=st['actor'];seat=seats.index(body);target=ids[1] if body==ids[0] else ids[0]
            if not s.alive(body) or not s.alive(actor):continue
            if actor not in s.open:
                if body in s.machines and not s.machine_states[body]['activated'] and s.machine_states[body]['mode']=='autonomous':continue
                turn(actor,round_number)
            temporarily_disabled|=s.temporary_disable(body)
            event=dict(id=f'attack_{round_number}_{seat}',round=round_number,actor=actor,target=target,
                actions=st['actions'],roll=rolls.d20(round_number,seat,1),confirmation=rolls.d20(round_number,seat,2),
                stability_rolls=[rolls.d20(round_number,seat,3),rolls.d20(round_number,seat,4)],access_confirmed=True)
            if 'source' in st:event.update(kind='condition_attack',source=st['source'],binding_part=st['binding_part'])
            else:event.update(kind='attack',body=body,weapon=st['weapon'],anchor=None)
            result=s.resolve(event)
            record(result);committed+=int(result['committed']);turn(actor,round_number,True)
            winner,terminal_reason=outcome()
            if terminal_reason:reason=terminal_reason;break
        # A defeated actor may still have an opened upkeep turn; close its clock
        # without granting actions, then stop before any next-round preparation.
        for actor in sorted(s.open):turn(actor,round_number,True,suffix='_cleanup')
        winner,terminal_reason=outcome()
        if terminal_reason:reason=terminal_reason;break
        ongoing=any(s.alive(e) and s.conditions[e].severity('burning') for e in s.entities)
        if not committed and not ongoing and not temporarily_disabled and not any(s.disabled(e) for e in ids if e in s.machines):reason='no_legal_attack';break
    return dict(winner=winner,reason=reason,rounds=round_number,metrics=[s.metrics[e] for e in ids],state=s.snapshot() if trace else None,
                trace=events,trace_truncated=truncated)


def empty():
    a=old_empty();a['metrics']=[dict.fromkeys(('attempts','hits','damage','mp_spent','structure_failures','stability_failures','frayed_spent','burning_ticks','burning_packet_total'),0) for _ in range(2)];a['outcome_reasons']={};return a


def validate_snapshot(spec):
    if spec.get('configuration_sha256')!=digest(spec['plan']):fail('$.configuration_sha256','same immutable machine configuration for resume/replay')


def simulate(spec,checkpoint,load=None,save=None):
    if spec.get('experiment_type')==TYPE:validate_snapshot(spec)
    started=time.monotonic();cpu=time.process_time();plan=spec['plan'];prepared,work=prepare(plan);rows=[];completed=0;last=[time.monotonic()]
    def pulse():
        if time.monotonic()-last[0]>=.1:last[0]=time.monotonic();return checkpoint(completed)
        return True
    for index,c in enumerate(prepared):
        a=deepcopy(load(index)) if load else None
        if a is not None and a.get('configuration_sha256')!=digest(plan):fail('$.checkpoint','matching immutable machine configuration')
        a=a or empty();a['configuration_sha256']=digest(plan);count=a['completed']
        if type(count) is not int or not 0<=count<=plan['trials'] or count%16 and count!=plan['trials']:fail('$.checkpoint','complete bounded batch')
        completed+=count
        for trial in range(count,plan['trials']):
            r=encounter(c['template'],c['data'],plan['seed'],trial,plan['max_rounds'],trial<plan['trace_trials'],pulse)
            if r is None:return None
            add(a,r,trial);a['outcome_reasons'][r['reason']]=a['outcome_reasons'].get(r['reason'],0)+1;completed+=1
            if (trial+1)%16==0 or trial+1==plan['trials']:
                if save:save(index,a)
                if not checkpoint(completed):return None
        n=a['completed'];summary=dict(label=c['label'],combatants=c['data']['combatants'],trials=n,wins=a['wins'],draws=a['draws'],
            timeouts=a['timeouts'],blocked=a['blocked'],win_rates=[v/n for v in a['wins']],ci95=[uncertainty(x) for x in a['clusters']],
            average_rounds=a['rounds']/n,metric_totals=a['metrics'],outcome_reasons=dict(a['outcome_reasons']),totals_valid=sum(a['wins'])+a['draws']==n and sum(a['outcome_reasons'].values())==n)
        rows.append(dict(summary=summary,receipts=c['receipts'],aggregate=a))
    from .training_batch import source_provenance
    data=dict(engine=ENGINE,milestone=MILESTONE,output_schema=1,plan=deepcopy(plan),configuration_sha256=digest(plan),cases=rows,completed_encounters=completed,
        sampler=SAMPLER,paired_seeds=True,uncertainty='95% descriptive intervals on independent paired-seat win means; draws are not wins',unsupported=UNSUPPORTED,limits=dict(LIMITS))
    out=dict(data,simulation_sha256=digest(data),provenance=dict(engine_version=VERSION,**source_provenance()),
        performance=dict(cpu_seconds=time.process_time()-cpu,elapsed_seconds=time.monotonic()-started,conservative_work=work))
    if len(canonical(out).encode())>LIMITS['result_bytes']:fail('$','bounded stored result')
    return out


def require_worker(db):
    from .powered_jobs import require_worker as require_powered
    require_powered(db);row=db.execute('SELECT source_json FROM worker_runtime WHERE id=1').fetchone()
    if ENGINE not in json.loads(row[0]).get('extensions',[]):fail('$.worker','installed matching shared-burning-1 worker; publication is not deployment')


def submit(db,p,command_id):
    from .research_rules import shape
    shape(p,('plan',),('plan',));prepare(p['plan']);require_worker(db)
    counts=db.execute("SELECT count(*),sum(state IN ('queued','running')) FROM jobs").fetchone()
    if counts[0]>=store.MAX_RECORDS or (counts[1] or 0)>=store.MAX_PENDING:fail('$.queue','existing bounded queue/storage headroom')
    if db.execute('SELECT id FROM jobs WHERE id=?',(command_id,)).fetchone():fail('$.experiment_id','unused UUID')
    from .training_batch import source_provenance
    total=p['plan']['trials']*len(p['plan']['cases'])
    spec=dict(experiment_type=TYPE,engine_version=VERSION,engine_source_sha256=source_provenance()['engine_source_sha256'],configuration_sha256=digest(p['plan']),plan=deepcopy(p['plan']),seed=p['plan']['seed'],trials=total)
    db.execute("INSERT INTO jobs(id,spec,state) VALUES (?,?,'queued')",(command_id,canonical(spec)))
    return dict(job_id=command_id,state='queued',planned_encounters=total,planned_batches=ceil(p['plan']['trials']/16)*len(p['plan']['cases']))


def results(output,result,p):
    from .powered_jobs import results as pages
    out=pages(output,result,p);out.update(engine=ENGINE,milestone=MILESTONE);return out
