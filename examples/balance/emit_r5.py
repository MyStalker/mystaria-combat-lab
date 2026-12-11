import sys,json,uuid;sys.path.insert(0,'/tmp/bal');sys.path.insert(0,'/home/user/mystaria-combat-lab')
from common import *
from combat_lab.research_jobs import expand_plan, simulate
SA=[[1,2],[5,3],[10,4],[25,6],[50,8],[100,12]]
sc=lambda pts,f:[[l,round(v*f,3)] for l,v in pts]
C5=dict(hulk_wr=0.0,hulk_base10=False,hulk_cap_points=[[1,1],[10,3],[25,5],[100,14]],defl_ev=1,honed_acc=2,int_bands=[[50,1.25],[100,1.25],[None,1.5]],eva=0.0625,armor_curve=SA,acc_price=1.5,hp_rank=0.85)
C6b=dict(C5,hulk_cap_points=[[1,1],[10,2.5],[25,5],[100,14]],armor_equip=0.875)
TANK=build('tank','armor',a(.4,.15,.45,0,0),dict(accuracy=.25,physical_damage=.25,armor=.5),final=['armor','accuracy','physical_damage','hp','evasion'])
ARM={'AR1.5':dict(armor_curve=sc(SA,1.5)),
     'AR1.5-eq.75':dict(armor_curve=sc(SA,1.5),armor_equip=0.75),
     'AR1.75-eq.625':dict(armor_curve=sc(SA,1.75),armor_equip=0.625),
     'ARmid-eq.625':dict(armor_curve=[[1,3],[5,5],[10,8],[25,12],[50,14],[100,20]],armor_equip=0.625)}
P2=dict(acc_ladder='eva',acc_price=1.0)
PRI={'P1-acc-ladder-x1.5':dict(eva_ladder='acc',eva_price=1.5),
     'P2-eva-ladder':P2,
     'P3-acc-ladder':dict(eva_ladder='acc',acc_price=1.0),
     'P4-eva-ladder-x.75':dict(acc_ladder='eva',acc_price=0.75,eva_price=0.75),
     'P2-eva-coef.05':dict(P2,eva=0.05)}
K4={'evasion-coef':(dict(eva=0.05625),dict(eva=0.06875)),'accuracy-coef':(dict(acc=0.04375),dict(acc=0.05625)),
 'both-prices':(dict(acc_price=0.875,eva_price=0.875),dict(acc_price=1.125,eva_price=1.125)),
 'acc-price':(dict(acc_price=0.875),dict(acc_price=1.125)),'eva-price':(dict(eva_price=0.875),dict(eva_price=1.125)),
 'hp-per-END':(dict(end_bands=[[50,3.5],[100,3.0625],[None,2.625]]),dict(end_bands=[[50,4.5],[100,3.9375],[None,3.375]])),
 'base-HP':(dict(hp_base=100),dict(hp_base=130)),'weapon-mult':(dict(weapon_mult=1.75),dict(weapon_mult=2.25)),
 'armor-training':(dict(armor_curve=sc(SA,0.85)),dict(armor_curve=sc(SA,1.15))),'armor-equipment':(dict(armor_equip=0.8),dict(armor_equip=0.95)),
 'HP-per-rank':(dict(hp_rank=0.75),dict(hp_rank=0.95)),'hulking-cap':(dict(hulk_cap_points=sc(C6b['hulk_cap_points'],0.85)),dict(hulk_cap_points=sc(C6b['hulk_cap_points'],1.15))),
 'deflection-EV':(dict(defl_ev=0),dict(defl_ev=2)),'INT-curve':(dict(int_bands=[[50,1.125],[100,1.125],[None,1.35]]),dict(int_bands=[[50,1.375],[100,1.375],[None,1.65]])),
 'STR-curve':(dict(str_bands=[[50,1],[100,1.375],[None,1.75]]),dict(str_bands=[[50,1],[100,1.625],[None,2.25]]))}
def req(label,p):
    return dict(label=label,tool='submit_experiment',arguments=dict(experiment_id=str(uuid.uuid4()),experiment_type='hp_d20_duel_v1',seed=0,trials=1,
        configuration=dict(schema_version=4,ruleset='research-1',request=dict(api_version=1,action='job.submit',payload=dict(plan=p)))))
AMID=[[1,3],[5,5],[10,8],[25,12],[50,14],[100,20]]
AM17=[[1,3],[5,5],[10,8],[25,12],[50,14],[100,17]]
C7=dict(C6b,armor_curve=AMID,armor_equip=0.625,acc_ladder='eva',acc_price=1.0,acc=0.05625)
V5={'C7':C7,'C7-eq.5':dict(C7,armor_equip=0.5),'C7-AR100-17':dict(C7,armor_curve=AM17),'C7-eq.5-AR100-17':dict(C7,armor_equip=0.5,armor_curve=AM17)}
c6b=make(name='candidate-C6b',**C6b)
reqs=[req('r5-validate',plan(c6b,roster()+[TANK],400,20261221,[dict(label=k,changes=diff(c6b,make(name='candidate-C6b',**kw))) for k,kw in V5.items()]))]
K5=dict(K4); K5['armor-training']=(dict(armor_curve=sc(AMID,0.85)),dict(armor_curve=sc(AMID,1.15)))
K5['armor-equipment']=(dict(armor_equip=0.55),dict(armor_equip=0.7)); K5['accuracy-coef']=(dict(acc=0.05),dict(acc=0.0625))
c7=make(name='candidate-C7',**C7)
for L in (10,100):
    vs=[]
    for k,(lo,hi) in K5.items():
        for tag,kw in (('down',lo),('up',hi)):
            vs.append(dict(label=f'{k}-{tag}',changes=diff(c7,make(name='candidate-C7',**dict(C7,**kw)))))
    reqs.append(req(f'r5-sens-C7-L{L}',plan(c7,roster()+[TANK],300,20261222,vs,levels=[L])))
tot=0
for r in reqs:
    p=r['arguments']['configuration']['request']['payload']['plan']
    _,_,_,t=expand_plan(p); tot+=t; print(r['label'],t,len(p.get('variants',[])),sum(1 for v in p.get('variants',[]) if not v['changes']),'empty')
    simulate(dict(plan=dict(p,trials=2)),lambda _:True)
print('total',tot)
out='/mnt/project-files/combat-lab/balance/'
json.dump(reqs,open(out+'r5-submit.json','w'))
json.dump({r['label']:r['arguments']['experiment_id'] for r in reqs},open(out+'r5-ids.json','w'),indent=1)
json.dump(dict(C7=C7,V5=V5),open(out+'r5-candidates.json','w'),indent=1)
