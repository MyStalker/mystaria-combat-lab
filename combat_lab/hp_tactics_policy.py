"""Pure selector: accepts only validated observation/policy values, never a Session."""
from copy import deepcopy
from .hp_geometry import Board,voxels
from fractions import Fraction
from hashlib import sha256
import json
from .hp_tactics_schema import OBSERVATION,ACTOR
from .spatial_schema import check
F=lambda x:Fraction(str(x))
def digest(value):return sha256(json.dumps(value,sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()

def decide(observation,policy,phase):
    check(observation,OBSERVATION,'$.observation');check(policy,ACTOR,'$.policy')
    if phase not in ('movement','offense') or observation['actor']!=policy['actor']:raise ValueError('matching actor and movement/offense phase')
    o=deepcopy(observation);p=policy;actor=o['actor'];own=o['own'];position=tuple(own['position'])
    ids=[v['id'] for v in o['visible']]
    if actor in ids or len(set(ids))!=len(ids):raise ValueError('unique observed identities distinct from observer')
    profiles={actor:own['profile'],**{v['id']:v['profile'] for v in o['visible']}}
    positions={actor:position,**{v['id']:tuple(v['position']) for v in o['visible']}}
    board=Board(o['world'],profiles)
    def distance(v):
        return min(sum((a[i]-b[i])**2 for i in range(3)) for a in voxels(own['profile'],position) for b in voxels(v['profile'],v['position']))
    hostiles=[v for v in o['visible'] if v['team']!=own['team'] and v['targetable']]
    hostiles.sort(key=(lambda v:(distance(v),v['id'])) if p['target_rule']=='nearest_visible' else lambda v:v['id'])
    out=dict(actor=actor,phase=phase,kind='hold',reason='no perceived legal candidate',observation_sha256=digest(observation),candidates=0,policy_geometry_steps=0)
    if not own['can_act']:out['reason']='own body/controller cannot act';return out
    if phase=='offense':
        if p['weapon'] is None or not own['weapon_available'] or own['offensive_used'] or own['actions_remaining']<p['attack_actions']:return out
        for target in hostiles:
            out['candidates']+=1
            # The native construction permits shared anchors only for a shell
            # and its actual occupant. Ignore only the already observed pair;
            # no unseen occupant identity is provided to this selector.
            group={v['id'] for v in o['visible'] if v['position']==target['position']}
            geometry=board.delivery(actor,target['id'],own['weapon_delivery'],positions,{actor}|group)
            if geometry['allowed']:
                out.update(kind='attack',target=target['id'],weapon=p['weapon'],actions=p['attack_actions'],reason='first eligible observed physical target');break
        out['policy_geometry_steps']=board.steps;return out
    cost=dict(walk=0,dash=1,double_dash=2)[p['movement_mode']]
    if p['movement']=='hold' or own['actions_remaining']<cost:return out
    allowance=F(own['speed_feet'])*(F('.5') if own['half_movement'] else 1)*dict(walk=1,dash=2,double_dash=4)[p['movement_mode']]
    candidates=[];cursor=o['waypoint_index']
    if p['movement']=='waypoints':
        while cursor<len(p['waypoints']) and tuple(p['waypoints'][cursor])==position:cursor+=1
        if cursor<len(p['waypoints']):candidates=[tuple(p['waypoints'][cursor])]
    elif hostiles:
        target=hostiles[0];goal=target['position']
        # One orthogonal reactive step; no lookahead or hidden target memory.
        axes=sorted((i for i in (0,1) if goal[i]!=position[i]),key=lambda i:(-abs(goal[i]-position[i]),i))
        for axis in axes:
            dest=list(position);sign=1 if goal[axis]>position[axis] else -1
            dest[axis]+=sign*(-1 if p['movement']=='retreat_visible' else 1)
            dest[2]=board.column(dest[0],dest[1])['floor'];candidates.append(tuple(dest))
    for dest in candidates:
        out['candidates']+=1
        route=board.path(actor,position,dest,positions,{actor},allowance,'ground')
        if route['allowed'] and route['distance_feet']:
            out.update(kind='move',destination=list(dest),mode=p['movement_mode'],waypoint_index=cursor,
                reason='first eligible observed ground route');break
    out['policy_geometry_steps']=board.steps;return out
