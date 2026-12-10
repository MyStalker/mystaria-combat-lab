"""Pure, bounded own-move/physical-opportunity scoring. No Session or RNG input."""
from copy import deepcopy
from fractions import Fraction
from hashlib import sha256
import json
from .hp_geometry import Board,voxels
from .hp_awareness_policy import decide as awareness_decide
from .hp_awareness_schema import POLICY as AWARENESS_POLICY
from .hp_tactics_schema import ACTOR
from .hp_planning_schema import OBSERVATION,PLANNER,LIMITS
from .spatial_schema import check

F=lambda x:Fraction(str(x))
def digest(v):return sha256(json.dumps(v,sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()

def decide(observation,actor_policy,planner,awareness_policy,phase):
    check(observation,OBSERVATION,'$.observation');check(actor_policy,ACTOR,'$.actor_policy');check(planner,PLANNER,'$.planner');check(awareness_policy,AWARENESS_POLICY,'$.awareness_policy')
    knowledge=observation['awareness'];local=knowledge['local'];actor=local['actor'];own=local['own'];origin=tuple(own['position'])
    if actor!=planner['actor'] or actor!=actor_policy['actor'] or phase not in ('movement','offense'):raise ValueError('matching actual planner and movement/offense phase')
    visible_ids=[v['id'] for v in local['visible']];memory=knowledge['memories'];memory_ids=[m['id'] for m in memory]
    offsets=[tuple(v) for v in planner['offsets']]
    if actor_policy['movement']!='approach_visible' or actor in visible_ids or len(set(visible_ids))!=len(visible_ids) or actor in memory_ids or len(set(memory_ids))!=len(memory_ids):raise ValueError('independent approach planner and unique known identities')
    if len(set(offsets))!=len(offsets) or (0,0) in offsets or len(set(planner['modes']))!=len(planner['modes']):raise ValueError('unique nonzero offsets and modes')
    if any(m['observed_round']>local['round'] or (m['source_kind']=='own_sight')!=(m['source']==actor) for m in memory):raise ValueError('past actual sight provenance')
    if (planner['goal_zone'] is None)!= (not observation['goal_anchors']):raise ValueError('matching public goal anchor contract')
    hostiles=[v for v in local['visible'] if v['targetable'] and v['team']!=own['team']]
    out=dict(actor=actor,phase=phase,kind='hold',reason='no perceived legal geometric plan',observation_sha256=digest(local),knowledge_sha256=digest(observation),
        candidates=0,policy_geometry_steps=0,memory_target=None,planned_attack=None,score=None,top_choices=[])
    if not own['can_act']:out['reason']='own body/controller cannot act';return out
    if phase=='movement' and not hostiles and not observation['goal_anchors']:
        fallback=awareness_decide(knowledge,actor_policy,awareness_policy,phase)
        fallback.update(planning_bypass='prior awareness without current hostile or public goal',planning_sha256=digest(observation),top_choices=[],planned_attack=None,score=None)
        return fallback
    profiles={actor:own['profile'],**{v['id']:v['profile'] for v in local['visible']}}
    positions={actor:origin,**{v['id']:tuple(v['position']) for v in local['visible']}}
    board=Board(local['world'],profiles);weights=planner['weights'];choices=[]
    def squared(target,pos):return min(sum((a[i]-b[i])**2 for i in range(3)) for a in voxels(own['profile'],pos) for b in voxels(target['profile'],target['position']))
    def anchor_distance(a,b):return sum(abs(a[i]-b[i]) for i in range(3))
    def attack(pos,remaining):
        if actor_policy['weapon'] is None or not own['weapon_available'] or own['offensive_used']:return None
        commitment=planner['commitment'];actions=actor_policy['attack_actions'] if commitment=='fixed' else 1 if commitment=='quick' or remaining<2 else 2
        if remaining<actions:return None
        targets=sorted(hostiles,key=(lambda v:(squared(v,pos),v['id'])) if actor_policy['target_rule']=='nearest_visible' else lambda v:v['id'])
        shifted=dict(positions);shifted[actor]=pos
        for target in targets:
            group={v['id'] for v in local['visible'] if v['position']==target['position']}
            sight=board.delivery(actor,target['id'],dict(range_feet=actor_policy['vision_range_feet'],smoke_sense=False),shifted,{actor}|group,True)
            if not sight['allowed']:continue
            ray=board.delivery(actor,target['id'],own['weapon_delivery'],shifted,{actor}|group)
            if ray['allowed']:return dict(target=target['id'],weapon=actor_policy['weapon'],actions=actions,smoke_tiles=ray['smoke_tiles'])
        return None
    def assess(pos,mode,cost,distance):
        opportunity=attack(pos,own['actions_remaining']-cost)
        goal=min((anchor_distance(pos,g) for g in observation['goal_anchors']),default=0)
        closing=min((anchor_distance(pos,v['position']) for v in hostiles),default=0)
        terms=dict(attack=weights['attack'] if opportunity else 0,
            full_bonus=weights['full_bonus'] if opportunity and opportunity['actions']==2 else 0,
            goal=-weights['goal']*goal,closing=-weights['closing']*closing,
            move_actions=-weights['move_actions']*cost,movement=-F(weights['movement'])*F(distance)/local['world']['tile_feet'],
            smoke=-weights['smoke']*opportunity['smoke_tiles'] if opportunity else 0)
        score=sum(F(v) for v in terms.values())
        choices.append(dict(destination=list(pos),mode=mode,move_actions=cost,distance_feet=distance,planned_attack=opportunity,
            score=float(score),terms={k:float(v) for k,v in terms.items()}))
    assess(origin,'walk',0,0)
    if phase=='movement':
        for dx,dy in sorted({tuple(v) for v in planner['offsets']}):
            dest=(origin[0]+dx,origin[1]+dy,board.column(origin[0]+dx,origin[1]+dy)['floor'])
            for mode in sorted(set(planner['modes']),key=lambda m:dict(walk=0,dash=1,double_dash=2)[m]):
                cost=dict(walk=0,dash=1,double_dash=2)[mode]
                if cost>own['actions_remaining']:continue
                allowance=F(own['speed_feet'])*(F('.5') if own['half_movement'] else 1)*dict(walk=1,dash=2,double_dash=4)[mode]
                route=board.path(actor,origin,dest,positions,{actor},allowance,'ground')
                if route['allowed'] and route['distance_feet']:assess(dest,mode,cost,route['distance_feet'])
    def order(c):return (-c['score'],c['move_actions'],c['distance_feet'],tuple(c['destination']),dict(walk=0,dash=1,double_dash=2)[c['mode']],c['planned_attack']['target'] if c['planned_attack'] else '')
    choices.sort(key=order);best=choices[0];out.update(candidates=len(choices),policy_geometry_steps=board.steps,score=best['score'],planned_attack=deepcopy(best['planned_attack']),top_choices=deepcopy(choices[:LIMITS['top_choices']]))
    if phase=='movement' and tuple(best['destination'])!=origin:
        out.update(kind='move',destination=best['destination'],mode=best['mode'],waypoint_index=local['waypoint_index'],reason='highest authored geometric utility; native execution still required')
    elif phase=='offense' and best['planned_attack']:
        a=best['planned_attack'];out.update(kind='attack',target=a['target'],weapon=a['weapon'],actions=a['actions'],reason='current observed physical opportunity after actual movement/preparation')
    else:out['reason']='hold has highest authored geometric utility' if phase=='movement' else 'no current observed physical opportunity'
    return out
