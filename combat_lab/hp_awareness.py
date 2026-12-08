"""Actual bounded memory/report state over the frozen local-tactics scheduler."""
from copy import deepcopy
from .engine import canonical
from .expressions import fail
from .spatial_schema import check
from .hp_tactics import Session as TacticsSession,prepare as tactics_prepare,trial as tactics_trial
from .hp_awareness_policy import decide
from .hp_awareness_schema import ENGINE,MILESTONE,LIMITS,SCENE,PLAN
from .research_jobs import patch
from .powered_jobs import digest

UNSUPPORTED=[
    'Last-seen TTL, known public map/faction/targetable state, report range/qualification, one-action cost and clear normal-sight route are explicit research inputs; no new universal communication, hearing, knowledge or action canon.',
    'Independent qualified biological ground actors only. Reports copy current direct sightings, never cached/relayed data, exact enemy sheets/resources, hidden positions, intent or future RNG.',
    'Memory investigation is a destination-only movement policy. Physical attacks still require the attacker own current normal vision and actual native delivery; no blind shots or remote targeting permission.',
    'No negative-evidence clearing, moving-target prediction, identity spoofing, encryption/interception, language semantics, machine/remote sensors, relay networks or sensor fusion.',
    'Previous physical-source, native-script and spatial/defense gaps remain. No powered/spell/Hardlight reactive weapons, utility/lookahead/team planning or racial/Prismind intelligence equivalence.',
    'No live deployment, resource-limit, saved-record or canon changes.'
]

def bounded(value,shape):
    if len(canonical(value).encode())>LIMITS['payload_bytes']:fail('$','bounded sight memory/report request')
    check(value,shape,'$')

class Session(TacticsSession):
    def __init__(self,data,budget=None):
        bounded(data,SCENE);super().__init__(data['tactics'],budget)
        self.awareness_policy=deepcopy(data['policy']);self.report_plans={r['sender']:deepcopy(r) for r in data['reports']}
        if len(self.report_plans)!=len(data['reports']):fail('$.reports','one explicit report action per actual sender turn')
        seek=data['policy']['investigate']
        if len(set(seek))!=len(seek) or any(a not in self.reactive or self.reactive[a]['movement']!='approach_visible' for a in seek):fail('$.policy.investigate','unique declared approach-policy actors')
        for sender,r in self.report_plans.items():
            recipients=r['recipients']
            if sender not in self.reactive or not r['qualification_confirmed'] or len(set(recipients))!=len(recipients) or sender in recipients or any(a not in self.reactive or self.entities[a]['team']!=self.entities[sender]['team'] for a in recipients):fail('$.reports','qualified distinct actual same-team biological participants')
        self.awareness_active=bool(seek or self.report_plans)
        self.reset_awareness()
        if self.awareness_active:
            for m in self.metrics.values():m.update(awareness_sightings=0,awareness_expired=0,awareness_memory_moves=0,awareness_report_attempts=0,awareness_report_actions=0,awareness_reports_delivered=0,awareness_reports_received=0)
        self.initial['metrics']=deepcopy(self.metrics)

    def reset_awareness(self):
        self.memories={a:{} for a in self.reactive};self.report_done=set();self.report_log=[];self.reports_truncated=False

    def fresh(self):
        s=super().fresh();s.__class__=Session;s.reset_awareness();return s

    def current_memory(self,actor,local):
        out={i:deepcopy(m) for i,m in self.memories[actor].items() if 0<=self.round-m['observed_round']<=self.awareness_policy['ttl_rounds']}
        for v in local['visible']:out[v['id']]=dict(deepcopy(v),observed_round=self.round,source=actor,source_kind='own_sight')
        return out

    def sample(self,actor,local):
        previous=self.memories[actor];current=self.current_memory(actor,local)
        self.metrics[actor]['awareness_expired']+=sum(self.round-m['observed_round']>self.awareness_policy['ttl_rounds'] for m in previous.values())
        self.metrics[actor]['awareness_sightings']+=sum(v['id'] not in previous or previous[v['id']]['observed_round']!=self.round or previous[v['id']]['source_kind']!='own_sight' for v in local['visible'])
        self.memories[actor]=current

    def awareness_observe(self,actor):
        local=super().observe(actor)
        return dict(local=local,memories=[m for _,m in sorted(self.current_memory(actor,local).items())])

    def decision(self,actor,phase,record=False):
        if not self.awareness_active:return super().decision(actor,phase,record)
        local=super().observe(actor)
        if record:self.sample(actor,local)
        observation=dict(local=local,memories=[m for _,m in sorted(self.current_memory(actor,local).items())])
        result=decide(observation,self.reactive[actor],self.awareness_policy,phase)
        if record:
            m=self.metrics[actor];m['tactic_decisions']+=1
            if result['kind']=='move':
                m['tactic_moves_selected']+=1
                if result['memory_target'] is not None:m['awareness_memory_moves']+=1
            if result['kind']=='attack':m['tactic_attacks_selected']+=1
            if len(self.decision_log)<LIMITS['decision_records']:self.decision_log.append(dict(round=self.round,**deepcopy(result)))
            else:self.decisions_truncated=True
        return result

    def send_report(self,actor):
        plan=self.report_plans.get(actor);key=(self.round,actor)
        if plan is None or key in self.report_done:return None
        self.report_done.add(key);self.metrics[actor]['awareness_report_attempts']+=1
        result=dict(actor=actor,round=self.round,committed=False,delivered=[],reason='own readiness, mouth, eyes and one action required')
        if actor in self.open and self.ready(actor) and self.effects(actor)['binding_part'] not in ('mouth','eyes') and self.budget(actor)['actions_remaining']>=1:
            # Pay the authored action before link checks. Failure is not a refund
            # or a hidden-state branch presented to the decision selector.
            budget=deepcopy(self.budget(actor));budget['actions_remaining']-=1;self.budgets[(self.round,actor)]=budget
            self.metrics[actor]['awareness_report_actions']+=1;result.update(committed=True,reason='paid report; actual qualified recipients rechecked')
            local=super().observe(actor);self.sample(actor,local)
            rows=[dict(deepcopy(v),observed_round=self.round,source=actor,source_kind='ally_report') for v in local['visible']]
            result.update(sightings=len(rows),observations_sha256=digest(rows),budget_after=deepcopy(budget))
            for receiver in sorted(plan['recipients']):
                if not self.conscious(receiver) or self.effects(receiver)['binding_part']=='eyes':continue
                route=self.board.delivery(actor,receiver,dict(range_feet=plan['range_feet'],smoke_sense=False),self.positions,self.group(actor)|self.group(receiver),True)
                if not route['allowed']:continue
                for row in rows:
                    if row['id']==receiver:continue
                    old=self.memories[receiver].get(row['id'])
                    # Newer samples win. Direct sight wins equal-round ties,
                    # then stable sender ID; no initiative-order tie overwrite.
                    rank=lambda m:(-m['observed_round'],m['source_kind']!='own_sight',m['source'])
                    if old is None or rank(row)<rank(old):self.memories[receiver][row['id']]=deepcopy(row)
                self.metrics[actor]['awareness_reports_delivered']+=1;self.metrics[receiver]['awareness_reports_received']+=1;result['delivered'].append(receiver)
        if len(self.report_log)<LIMITS['report_records']:self.report_log.append(deepcopy(result))
        else:self.reports_truncated=True
        return result

    def reactive_strategy(self,actor):
        self.send_report(actor)
        return super().reactive_strategy(actor)

    def snapshot(self):
        out=super().snapshot()
        if getattr(self,'awareness_active',False) and hasattr(self,'memories'):out['awareness']=dict(policy=deepcopy(self.awareness_policy),memories={a:[deepcopy(m) for _,m in sorted(rows.items())] for a,rows in sorted(self.memories.items())},
            report_turns=[dict(round=r,actor=a) for r,a in sorted(self.report_done)],reports=deepcopy(self.report_log),reports_truncated=self.reports_truncated)
        return out

def trial(template,data,seed,index,max_rounds,trace,pulse):
    return tactics_trial(template,data['tactics'],seed,index,max_rounds,trace,pulse)

def prepare(plan):
    bounded(plan,PLAN);rows=[];work=0;size=len(canonical(plan).encode());budget=[LIMITS['construction_steps']]
    if plan['trials']%2:fail('$.trials','even paired awareness trials')
    for case in plan['cases']:
        data=patch(plan['base'],case['changes']);s=Session(data,budget)
        old,bw=tactics_prepare(dict(plan,base=data['tactics'],cases=[dict(label=case['label'],changes=[])]))
        # Disabled awareness takes the exact frozen path, with no new sampling,
        # memory selector, reports or diagnostics to charge twice.
        extra=len(data['reports'])*LIMITS['policy_geometry_steps']+len(data['tactics']['actors'])*2*LIMITS['policy_geometry_steps'] if s.awareness_active else 0
        work+=bw+plan['trials']*plan['max_rounds']*extra
        receipts=dict(old[0]['receipts'],awareness=dict(policy=deepcopy(data['policy']),reports=deepcopy(data['reports'])),unsupported=list(UNSUPPORTED))
        size+=len(canonical(receipts).encode())+131072+plan['trials']*256+plan['trace_trials']*(LIMITS['trace_bytes']+len(canonical(s.snapshot()).encode())+LIMITS['report_records']*1024+len(data['tactics']['actors'])*LIMITS['memory_per_actor']*1024)
        rows.append(dict(label=case['label'],data=data,template=s,receipts=receipts))
    if len({c['label'] for c in plan['cases']})!=len(rows) or plan['trials']*len(rows)>LIMITS['encounters'] or work>plan['max_work'] or size>LIMITS['result_bytes']:fail('$.plan','bounded unique awareness cases, work, trials and results')
    return rows,work
