"""Pure contact investigation: identity-free sensor rows can choose one step, never an attack."""
from copy import deepcopy
from hashlib import sha256
import json
from .hp_geometry import voxels
from .hp_tactics_policy import decide as direct_decide
from .hp_tactics_schema import ACTOR
from .hp_sensors_schema import OBSERVATION,POLICY
from .spatial_schema import check

def digest(v):return sha256(json.dumps(v,sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()

def unexplained(observation):
    """Contacts whose footprint anchor matches a currently seen body are already explained."""
    local=observation['planning']['awareness']['local'];seen={tuple(v['position']) for v in local['visible']}
    rows=[c for c in observation['contacts'] if tuple(c['position']) not in seen and c['position']!=local['own']['position']]
    unique={}
    for c in sorted(rows,key=lambda c:(c['position'],c['family'],c['sensor'])):unique.setdefault(tuple(c['position']),c)
    return list(unique.values())

def decide(observation,actor_policy,policy,investigating,phase,base):
    """Return `base` unchanged unless an idle approach actor may step toward an unexplained contact."""
    check(observation,OBSERVATION,'$.observation');check(actor_policy,ACTOR,'$.actor_policy');check(policy,POLICY,'$.policy')
    local=observation['planning']['awareness']['local'];own=local['own']
    if local['actor']!=actor_policy['actor'] or phase not in ('movement','offense'):raise ValueError('matching actor and movement/offense phase')
    if any(c['observed_round']!=local['round'] for c in observation['contacts']):raise ValueError('current own-phase sensor samples only')
    out=deepcopy(base);out.update(contact_target=None,sensor_knowledge_sha256=digest(observation))
    # Contacts never become offense candidates; the prior current-sight offense stands.
    if phase!='movement' or not investigating or out['kind']!='hold' or actor_policy['movement']!='approach_visible':return out
    if out.get('memory_target') is not None or any(v['targetable'] and v['team']!=own['team'] for v in local['visible']):return out
    candidates=unexplained(observation)
    if not candidates:return out
    def distance(c):return min(sum((a[i]-b[i])**2 for i in range(3)) for a in voxels(own['profile'],own['position']) for b in voxels(c['profile'],c['position']))
    target=min(candidates,key=lambda c:(distance(c),c['position'],c['family'],c['sensor']))
    position=own['position'];goal=target['position']
    axes=sorted((i for i in (0,1) if goal[i]!=position[i]),key=lambda i:(-abs(goal[i]-position[i]),i))
    if not axes:return out
    axis=axes[0];destination=list(position);destination[axis]+=1 if goal[axis]>position[axis] else -1
    destination[2]=next((c['floor'] for c in local['world']['columns'] if (c['x'],c['y'])==tuple(destination[:2])),0)
    p=deepcopy(actor_policy);p.update(movement='waypoints',waypoints=[destination]);projected=deepcopy(local);projected['waypoint_index']=0
    step=direct_decide(projected,p,phase)
    if step['kind']!='move':return out
    out=dict(step,contact_target=dict(position=list(goal),family=target['family'],sensor=target['sensor']),sensor_knowledge_sha256=digest(observation),memory_target=None,planned_attack=None,
        candidates=base.get('candidates',0)+step['candidates'],policy_geometry_steps=base.get('policy_geometry_steps',0)+step['policy_geometry_steps'],
        observation_sha256=base['observation_sha256'],sensor_bypass=dict(kind=base['kind'],reason=base['reason']),
        reason='investigate unexplained current sensor contact; no identity, faction, target or attack permission')
    return out
