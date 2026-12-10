"""4.3 release review: paired cross-policy study over the reasoning engine fixtures.

For each published control of hp-sensors-1, hp-countersensors-1, hp-links-1 and
hp-team-1 this runs the same seeded trial indexes twice: with the layer enabled and
with it emptied (which each engine replays exactly as the layer below). It reports
winners, mean rounds and how many paired trials changed outcome. Disposable,
in-process, no worker, queue, LOCALAPPDATA or installation is touched. Fixture
outcomes describe these small controls only; they are not balance findings or canon.

    python scripts/reasoning_policy_study.py --trials 40 --rounds 20 --processes 4
"""
import argparse
from concurrent.futures import ProcessPoolExecutor
from copy import deepcopy
import json
from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).resolve().parent.parent))
SEED=20261210


def baseline(engine,data):
    data=deepcopy(data)
    if engine=='sensors':data.update(sensors=[],investigate=[])
    elif engine=='countersensors':data['countersensors']=[]
    elif engine=='links':data.update(shares=[],investigate=[])
    elif engine=='team':data.update(coordinators=[],signals=[])
    return data


def modules(engine):
    from importlib import import_module
    return import_module('combat_lab.hp_'+engine),import_module('combat_lab.hp_'+engine+'_fixtures')


CASES=dict(sensors=('mana_contact','mana_wall','echo_contact','echo_low_quality'),
    countersensors=('mana_concealed','mana_outmatched','equal_tier','wrong_modality','echo_concealed'),
    links=('linked_contact','blocked_link','out_of_range','concealed_source'),
    team=('focus','spread','silent','blocked_signal'))


def run(job):
    engine,name,mode,index,rounds=job
    engine_module,fixtures=modules(engine)
    data=fixtures.scene(name)
    if mode=='disabled':data=baseline(engine,data)
    r=engine_module.trial(engine_module.Session(data),data,SEED,index,rounds,False,lambda:True)
    return job,dict(winner=r['winner'],reason=r['reason'],rounds=r['rounds'])


def summarize(rows):
    out={}
    for (engine,name,mode,index,_),r in rows:
        out.setdefault((engine,name),{}).setdefault(mode,{})[index]=r
    report=[]
    for (engine,name),modes in sorted(out.items()):
        on,off=modes['enabled'],modes['disabled']
        def tally(side):
            wins={}
            for r in side.values():wins[str(r['winner'])]=wins.get(str(r['winner']),0)+1
            return dict(winners=dict(sorted(wins.items())),mean_rounds=round(sum(r['rounds'] for r in side.values())/len(side),3))
        changed=sum(on[i]!=off[i] for i in on)
        report.append(dict(engine='hp-'+engine+'-1',control=name,trials=len(on),enabled=tally(on),disabled=tally(off),changed_outcomes=changed))
    return report


def main():
    parser=argparse.ArgumentParser(description=__doc__,formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--trials',type=int,default=40);parser.add_argument('--rounds',type=int,default=20)
    parser.add_argument('--processes',type=int,default=1);parser.add_argument('--engine',choices=sorted(CASES),action='append')
    args=parser.parse_args()
    if args.trials<2 or args.trials%2 or not 1<=args.rounds<=100 or not 1<=args.processes<=64:parser.error('even trials >=2, rounds 1-100, processes 1-64')
    jobs=[(e,n,m,i,args.rounds) for e in (args.engine or sorted(CASES)) for n in CASES[e] for m in ('enabled','disabled') for i in range(args.trials)]
    if args.processes==1:rows=[run(j) for j in jobs]
    else:
        with ProcessPoolExecutor(args.processes) as pool:rows=list(pool.map(run,jobs))
    print(json.dumps(dict(seed=SEED,trials_per_mode=args.trials,max_rounds=args.rounds,cases=summarize(rows)),indent=1))


if __name__=='__main__':main()
