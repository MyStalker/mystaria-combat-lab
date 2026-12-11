import sys,json,uuid,copy;sys.path.insert(0,'/tmp/bal')
from common import *
from combat_lab.research_jobs import expand_plan, simulate
SA=[[1,2],[5,3],[10,4],[25,6],[50,8],[100,12]]
C5=dict(hulk_wr=0.0,hulk_base10=False,hulk_cap_points=[[1,1],[10,3],[25,5],[100,14]],defl_ev=1,honed_acc=2,
        int_bands=[[50,1.25],[100,1.25],[None,1.5]],eva=0.0625,armor_curve=SA,acc_price=1.5,hp_rank=0.85)
C4=dict(C5,hulk_cap_points=[[1,5],[25,5],[100,14]])
def scale_pts(p,f): return [[l,round(v*f,3)] for l,v in p]
K2={
 'hp-per-END':      (dict(end_bands=[[50,3.5],[100,3.0625],[None,2.625]]), dict(end_bands=[[50,4.5],[100,3.9375],[None,3.375]])),
 'base-HP':         (dict(hp_base=100), dict(hp_base=130)),
 'STR-curve':       (dict(str_bands=[[50,1],[100,1.375],[None,1.75]]), dict(str_bands=[[50,1],[100,1.625],[None,2.25]])),
 'weapon-mult':     (dict(weapon_mult=1.75), dict(weapon_mult=2.25)),
 'accuracy-coef':   (dict(acc=0.04375), dict(acc=0.05625)),
 'evasion-coef':    (dict(eva=0.05625), dict(eva=0.06875)),
 'armor-training':  (dict(armor_curve=scale_pts(SA,0.85)), dict(armor_curve=scale_pts(SA,1.15))),
 'armor-equipment': (dict(armor_equip=0.875), dict(armor_equip=1.125)),
 'HP-cap':          (dict(hp_cap=1.25), dict(hp_cap=1.75)),
 'HP-per-rank':     (dict(hp_rank=0.75), dict(hp_rank=0.95)),
 'hulking-cap':     (dict(hulk_cap_points=scale_pts(C5['hulk_cap_points'],0.85)), dict(hulk_cap_points=scale_pts(C5['hulk_cap_points'],1.15))),
 'deflection-EV':   (dict(defl_ev=0), dict(defl_ev=2)),
 'honed-acc':       (dict(honed_acc=1), dict(honed_acc=3)),
 'INT-curve':       (dict(int_bands=[[50,1.125],[100,1.125],[None,1.35]]), dict(int_bands=[[50,1.375],[100,1.375],[None,1.65]])),
 'acc-price':       (dict(acc_price=1.25), dict(acc_price=1.75)),
}
def req(label,p):
    return dict(label=label,tool='submit_experiment',arguments=dict(experiment_id=str(uuid.uuid4()),experiment_type='hp_d20_duel_v1',seed=0,trials=1,
        configuration=dict(schema_version=4,ruleset='research-1',request=dict(api_version=1,action='job.submit',payload=dict(plan=p)))))
b0=make()
val=[dict(label=k,changes=diff(b0,make(**kw))) for k,kw in (('canon-hulk-fixed',dict(hulk_base10=False)),('C5',C5),('C4',C4),('C5-hp.9',dict(C5,hp_rank=0.9)))]
reqs=[req('r2-validate',plan(b0,roster(),400,20261213,val))]
c5=make(name='candidate-C5',**C5)
for L in (10,25,100):
    vs=[]
    for k,(lo,hi) in K2.items():
        for tag,kw in (('down',lo),('up',hi)):
            vs.append(dict(label=f'{k}-{tag}',changes=diff(c5,make(name='candidate-C5',**dict(C5,**kw)))))
    reqs.append(req(f'r2-sens-L{L}',plan(c5,roster(),300,20261214,vs,levels=[L])))
tot=0
for r in reqs:
    p=r['arguments']['configuration']['request']['payload']['plan']
    _,_,_,t=expand_plan(p); tot+=t; print(r['label'],t,len(p.get('variants',[])))
    simulate(dict(plan=dict(p,trials=2)),lambda _:True)
print('total',tot)
json.dump(reqs,open('/mnt/project-files/combat-lab/balance/r2-submit.json','w'))
json.dump({r['label']:r['arguments']['experiment_id'] for r in reqs},open('/mnt/project-files/combat-lab/balance/r2-ids.json','w'),indent=1)
json.dump(dict(C5=C5,C4=C4),open('/mnt/project-files/combat-lab/balance/r2-candidates.json','w'),indent=1)
