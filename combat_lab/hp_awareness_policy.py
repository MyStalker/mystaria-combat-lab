"""Pure memory-aware movement; physical offense stays current-own-sight only."""
from copy import deepcopy
from hashlib import sha256
import json
from .hp_geometry import voxels
from .hp_tactics_policy import decide as direct_decide
from .hp_tactics_schema import ACTOR
from .hp_awareness_schema import OBSERVATION,POLICY
from .spatial_schema import check

def digest(v):return sha256(json.dumps(v,sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()

def decide(observation,actor_policy,policy,phase):
    check(observation,OBSERVATION,'$.observation');check(actor_policy,ACTOR,'$.actor_policy');check(policy,POLICY,'$.policy')
    local=observation['local'];actor=local['actor'];memory=observation['memories'];ids=[m['id'] for m in memory]
    if actor in ids or len(set(ids))!=len(ids):raise ValueError('unique remembered identities distinct from observer')
    if any(m['observed_round']>local['round'] or (m['source_kind']=='own_sight')!=(m['source']==actor) for m in memory):raise ValueError('past actual sight provenance')
    out=direct_decide(local,actor_policy,phase);out['knowledge_sha256']=digest(observation);out['memory_target']=None
    if phase!='movement' or out['kind']!='hold' or actor not in policy['investigate'] or actor_policy['movement']!='approach_visible':return out
    if any(v['targetable'] and v['team']!=local['own']['team'] for v in local['visible']):return out
    own=local['own'];candidates=[m for m in memory if m['targetable'] and m['team']!=own['team'] and 0<=local['round']-m['observed_round']<=policy['ttl_rounds']]
    def distance(m):return min(sum((a[i]-b[i])**2 for i in range(3)) for a in voxels(own['profile'],own['position']) for b in voxels(m['profile'],m['position']))
    candidates.sort(key=lambda m:(distance(m),m['id']))
    # One remembered destination, never a hidden-state retry or fake visible body.
    if candidates:
        target=candidates[0];position=own['position'];goal=target['position']
        axes=sorted((i for i in (0,1) if goal[i]!=position[i]),key=lambda i:(-abs(goal[i]-position[i]),i))
        if not axes:return out
        axis=axes[0];destination=list(position);destination[axis]+=1 if goal[axis]>position[axis] else -1
        destination[2]=next((c['floor'] for c in local['world']['columns'] if (c['x'],c['y'])==tuple(destination[:2])),0)
        p=deepcopy(actor_policy);p.update(movement='waypoints',waypoints=[destination])
        projected=deepcopy(local);projected['waypoint_index']=0
        out=direct_decide(projected,p,phase);out.update(knowledge_sha256=digest(observation),memory_target=None)
        if out['kind']=='move':out.update(memory_target=target['id'],memory_observed_round=target['observed_round'],memory_source=target['source'],reason='investigate last-observed position; no current target or attack permission')
    return out
