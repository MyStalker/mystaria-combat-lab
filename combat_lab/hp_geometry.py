"""Bounded 3-D voxel footprints, shortest legal paths and closed supercover rays."""
from fractions import Fraction
from heapq import heappop,heappush
from itertools import combinations,product
from math import sqrt
from .expressions import fail
from .hp_spatial_schema import LIMITS


def voxels(profile,position):
    return {(position[0]+x,position[1]+y,position[2]+z)
        for x in range(profile['width']) for y in range(profile['depth']) for z in range(profile['height'])}


def ray_cells(start,end):
    """All closed voxels touched, including edge/corner contacts and both ends."""
    current=list(start);end=tuple(end);out=[tuple(current)];seen=set(out)
    delta=[end[i]-start[i] for i in range(3)]
    step=[1 if d>0 else -1 if d<0 else 0 for d in delta]
    next_t=[Fraction(1,2*abs(d)) if d else None for d in delta]
    advance=[Fraction(1,abs(d)) if d else None for d in delta]
    while tuple(current)!=end:
        value=min(t for t in next_t if t is not None)
        axes=[i for i,t in enumerate(next_t) if t==value]
        for count in range(1,len(axes)+1):
            for changed in combinations(axes,count):
                p=list(current)
                for i in changed:p[i]+=step[i]
                key=tuple(p)
                if key not in seen:seen.add(key);out.append(key)
        for i in axes:current[i]+=step[i];next_t[i]+=advance[i]
    return out


class Board:
    def __init__(self,world,profiles):
        self.world=world;self.profiles=profiles;self.steps=0
        self.columns={(c['x'],c['y']):c for c in world['columns']}
        if len(self.columns)!=len(world['columns']):fail('$.world.columns','unique actual map columns')
        for c in self.columns.values():
            if not 0<=c['x']<world['width'] or not 0<=c['y']<world['height'] or c['floor']+c['wall']>world['levels']:
                fail('$.world.columns','column inside actual map/elevation bounds')

    def tick(self,n=1):
        self.steps+=n
        if self.steps>LIMITS['geometry_steps']:fail('$.geometry','bounded geometry operation budget exceeded')

    def column(self,x,y):
        return self.columns.get((x,y),dict(x=x,y=y,floor=0,wall=0,opaque=False,smoke=False,cost=1))

    def inside(self,p):
        return 0<=p[0]<self.world['width'] and 0<=p[1]<self.world['height'] and 0<=p[2]<self.world['levels']

    def solid(self,p,sight=False):
        c=self.column(p[0],p[1])
        return p[2]<c['floor'] or c['floor']<=p[2]<c['floor']+c['wall'] and (not sight or c['opaque'])

    def occupied(self,positions,ignore=()):
        out=set()
        for body,p in positions.items():
            if body not in ignore:out|=voxels(self.profiles[body],p)
        self.tick(len(out));return out

    def legal(self,body,p,obstacles,travel=None):
        profile=self.profiles[body];travel=travel or profile['travel'];cells=voxels(profile,p);self.tick(len(cells))
        if any(not self.inside(c) or self.solid(c) or c in obstacles for c in cells):return False
        if travel=='ground' and any(self.column(x,y)['floor']!=p[2] or self.column(x,y)['wall'] for x,y,_ in cells):return False
        return True

    def path(self,body,start,target,positions,ignore,maximum,travel=None):
        start=tuple(start);target=tuple(target);profile=self.profiles[body];travel=travel or profile['travel']
        obstacles=self.occupied(positions,ignore)
        if not self.legal(body,target,obstacles,travel):return dict(allowed=False,reason='destination footprint blocked or unsupported')
        queue=[(Fraction(0),start)];distance={start:Fraction(0)};parent={}
        while queue:
            cost,p=heappop(queue);self.tick()
            if cost!=distance[p]:continue
            if p==target:
                route=[p]
                while p!=start:p=parent[p];route.append(p)
                return dict(allowed=True,distance_feet=float(cost),path=[list(x) for x in route[::-1]])
            neighbors=[]
            for axis,sign in ((0,-1),(0,1),(1,-1),(1,1),(2,-1),(2,1)):
                if travel=='ground' and axis==2:continue
                n=list(p);n[axis]+=sign
                if travel=='ground':
                    n[2]=self.column(n[0],n[1])['floor']
                    if abs(n[2]-p[2])>1:continue
                n=tuple(n)
                if not self.inside(n):continue
                multiplier=1 if travel=='flight' else max(self.column(c[0],c[1])['cost'] for c in voxels(profile,n))
                step=self.world['tile_feet']*(multiplier+(abs(n[2]-p[2]) if travel=='ground' else 0))
                total=cost+step
                if total>maximum or total>=distance.get(n,Fraction(10**12)):continue
                if self.legal(body,n,obstacles,travel):neighbors.append((total,n))
            for total,n in neighbors:distance[n]=total;parent[n]=p;heappush(queue,(total,n))
        return dict(allowed=False,reason='no legal route within actual movement allowance')

    def delivery(self,body,target,profile,positions,ignore,sight_only=False):
        source=voxels(self.profiles[body],positions[body]);dest=voxels(self.profiles[target],positions[target])
        obstacles=self.occupied(positions,ignore)
        pairs=sorted((sum((a[i]-b[i])**2 for i in range(3)),a,b) for a,b in product(source,dest))
        range_squared=Fraction(str(profile['range_feet']))**2;tile=self.world['tile_feet'];reasons=set();visible=False
        for squared,a,b in pairs:
            self.tick()
            if squared*tile*tile>range_squared:reasons.add('range');continue
            cells=ray_cells(a,b);self.tick(len(cells))
            if any(self.solid(c,sight=True) or c in obstacles for c in cells):reasons.add('obstruction');continue
            smoke=[] if profile.get('ignore_smoke') else [c for c in cells if self.column(c[0],c[1])['smoke'] and not (profile['smoke_sense'] and c in (a,b))]
            penalty=-2*len(smoke)
            if penalty<=-10:reasons.add('smoke');continue
            visible=True
            if not sight_only and any(self.solid(c) for c in cells):reasons.add('solid barrier');continue
            return dict(allowed=True,visible=True,distance_feet=sqrt(squared)*tile,source_cell=list(a),target_cell=list(b),
                ray=[list(c) for c in cells],smoke_tiles=len(smoke),accuracy_modifier=penalty)
        return dict(allowed=False,visible=visible,reason='no actual legal sightline: '+','.join(sorted(reasons)))
