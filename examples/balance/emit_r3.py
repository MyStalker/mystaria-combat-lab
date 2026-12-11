import sys,json,uuid;sys.path.insert(0,'/tmp/bal')
from common import *
from combat_lab.research_jobs import expand_plan, simulate
exec(open('/tmp/bal/emit_r2.py').read().split('def req')[0].split('from combat_lab.research_jobs import expand_plan, simulate')[1])  # SA, C5, C4, scale_pts, K2
C6=dict(C5,hulk_cap_points=[[1,1],[10,2.5],[25,5],[100,14]])
C6b=dict(C6,armor_equip=0.875)
C6c=dict(C6b,hulk_cap_points=[[1,1],[5,1.5],[10,2.5],[25,5],[100,14]])
K3=dict(K2)
K3['hulking-cap']=(dict(hulk_cap_points=scale_pts(C6b['hulk_cap_points'],0.85)),dict(hulk_cap_points=scale_pts(C6b['hulk_cap_points'],1.15)))
K3['armor-equipment']=(dict(armor_equip=0.8),dict(armor_equip=0.95))
def req(label,p):
    return dict(label=label,tool='submit_experiment',arguments=dict(experiment_id=str(uuid.uuid4()),experiment_type='hp_d20_duel_v1',seed=0,trials=1,
        configuration=dict(schema_version=4,ruleset='research-1',request=dict(api_version=1,action='job.submit',payload=dict(plan=p)))))
c5=make(name='candidate-C5',**C5)
val=[dict(label=k,changes=diff(c5,make(name='candidate-C5',**kw))) for k,kw in (('C6',C6),('C6b',C6b))]
reqs=[req('r3-validate',plan(c5,roster(),600,20261215,val))]
c6b=make(name='candidate-C6b',**C6b)
for L in (1,5,50,75):
    vs=[]
    for k,(lo,hi) in K3.items():
        for tag,kw in (('down',lo),('up',hi)):
            vs.append(dict(label=f'{k}-{tag}',changes=diff(c6b,make(name='candidate-C6b',**dict(C6b,**kw)))))
    reqs.append(req(f'r3-sens-L{L}',plan(c6b,roster(),300,20261216,vs,levels=[L])))
tot=0
for r in reqs:
    p=r['arguments']['configuration']['request']['payload']['plan']
    _,_,_,t=expand_plan(p); tot+=t; print(r['label'],t,len(p.get('variants',[])), sum(1 for v in p.get('variants',[]) if not v['changes']),'empty')
    simulate(dict(plan=dict(p,trials=2)),lambda _:True)
print('total',tot)
out='/mnt/project-files/combat-lab/balance/'
json.dump(reqs,open(out+'r3-submit.json','w'))
json.dump({r['label']:r['arguments']['experiment_id'] for r in reqs},open(out+'r3-ids.json','w'),indent=1)
json.dump(dict(C5=C5,C6=C6,C6b=C6b,C6c=C6c),open(out+'r3-candidates.json','w'),indent=1)
