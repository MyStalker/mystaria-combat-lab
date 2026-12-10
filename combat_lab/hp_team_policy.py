"""Pure linked target coordination over the frozen planning selector. No Session or RNG input."""
from copy import deepcopy
from .hp_planning_policy import decide as plan_decide,digest
from .hp_planning_schema import PLANNER
from .hp_awareness_schema import POLICY as AWARENESS_POLICY
from .hp_tactics_schema import ACTOR
from .hp_team_schema import OBSERVATION,COORDINATOR
from .spatial_schema import check

def target_position(result,local):
    a=result.get('planned_attack') if result['kind']!='attack' else dict(target=result['target'])
    if not a:return None
    return next((tuple(v['position']) for v in local['visible'] if v['id']==a['target']),None)

def decide(observation,actor_policy,planner,awareness_policy,phase,coordinator):
    check(observation,OBSERVATION,'$.observation');check(coordinator,COORDINATOR,'$.coordinator');check(planner,PLANNER,'$.planner')
    check(actor_policy,ACTOR,'$.actor_policy');check(awareness_policy,AWARENESS_POLICY,'$.awareness_policy')
    knowledge=observation['planning'];local=knowledge['awareness']['local']
    if coordinator['actor']!=local['actor']:raise ValueError('matching actual coordinator')
    marked={tuple(i['position']) for i in observation['intents'] if i['observed_round']==local['round']}
    base=plan_decide(knowledge,actor_policy,planner,awareness_policy,phase)
    focus,spread=coordinator['focus'],coordinator['spread']
    team=dict(intents=len(marked),mode='none',chosen='default',bonus=0,alternative=None,intent_sha256=digest(observation['intents']))
    def bonus(r):return (focus if target_position(r,local) in marked else 0)-(spread if target_position(r,local) in marked else 0)
    def adjusted(r):return (r['score'] or 0)+bonus(r)
    own=local['own']['team']
    hostile=[v for v in local['visible'] if v['targetable'] and v['team']!=own]
    if marked and focus!=spread:
        keep=focus>spread;team['mode']='focus' if keep else 'spread'
        alt=deepcopy(knowledge)
        for v in alt['awareness']['local']['visible']:
            if v['targetable'] and v['team']!=own and (tuple(v['position']) in marked)!=keep:v['targetable']=False
        if any(v['targetable'] and v['team']!=own for v in alt['awareness']['local']['visible']) and len(hostile)>1:
            other=plan_decide(alt,actor_policy,planner,awareness_policy,phase)
            team['alternative']=dict(kind=other['kind'],score=other['score'],adjusted=adjusted(other),target=target_position(other,local) and list(target_position(other,local)))
            if other['score'] is not None and adjusted(other)>adjusted(base):
                other.update(observation_sha256=base['observation_sha256'],knowledge_sha256=base['knowledge_sha256'],
                    candidates=base['candidates']+other['candidates'],policy_geometry_steps=base['policy_geometry_steps']+other['policy_geometry_steps'],
                    reason='linked ally target marks changed the authored utility; native execution still required')
                team.update(chosen='coordinated',bonus=bonus(other));other['team']=team;return other
            base.update(candidates=base['candidates']+other['candidates'],policy_geometry_steps=base['policy_geometry_steps']+other['policy_geometry_steps'])
    team['bonus']=bonus(base);base['team']=team;return base
