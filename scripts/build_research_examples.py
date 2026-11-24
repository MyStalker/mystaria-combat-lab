"""Reviewed bounded requests for the stable Upgrade 4 research envelope."""
from copy import deepcopy
import json
from pathlib import Path
import sys
from uuid import uuid5,NAMESPACE_URL
ROOT=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(ROOT))
from combat_lab.research_rules import default_ruleset,hp_candidate
from combat_lab.research_builds import standard_build
from combat_lab.expressions import op as O,ref as R


def request(name,action,payload):
    return dict(experiment_id=str(uuid5(NAMESPACE_URL,'mystaria-research-example/'+name)),experiment_type='hp_d20_duel_v1',seed=0,trials=1,
        configuration=dict(schema_version=4,ruleset='research-1',request=dict(api_version=1,action=action,payload=payload)))


def study_plan(trials=200):
    r=hp_candidate('control')
    return dict(kind='sweep',ruleset=r,variants=[dict(label=kind,changes=[dict(op='set',path=['formulas','natural_hp'],value=hp_candidate(kind)['formulas']['natural_hp'])]) for kind in ('flat-3.5','gentle','moderate')],
        levels=[25,100],trials=trials,seed=42,max_rounds=100,max_encounters=100000,max_work=100000000,
        builds=[standard_build(a) for a in ('damage','accuracy','evasion','health','armor','generalist')])


def examples():
    baseline=default_ruleset();study=study_plan(20)
    simple=dict(kind='tournament',ruleset=baseline,levels=[25],trials=20,seed=42,max_rounds=100,max_encounters=10000)
    result=dict(capabilities=request('capabilities','capabilities',{}),specification=request('specification','specification',{}),
        baseline=request('baseline','ruleset.create',{}),tournament=request('tournament','job.submit',dict(plan=simple)),
        hp_study=request('hp-study','job.submit',dict(plan=study)))
    r=default_ruleset()
    for name,bonus in (('light',1),('medium',2),('heavy',3)):
        r['properties']['deflection-'+name]=dict(weight=0,cost=0,requirements=True,excludes=['deflection-'+other for other in ('light','medium','heavy') if other!=name],
            modifiers=[dict(stat='armor',mode='mul',value=.5,when=True),dict(stat='evasion',mode='add',value=bonus,when=True)])
    builds=[]
    for profile in ('light','medium','heavy'):
        for deflect in (False,True):
            b=standard_build('generalist');b.update(name=profile+('-deflection' if deflect else '-conventional'),equipment_profile=profile,
                properties=['deflection-'+profile] if deflect else [])
            builds.append(b)
    p=deepcopy(simple);p.update(ruleset=r,builds=builds)
    p['variants']=[dict(label='retained-'+str(ratio),changes=[dict(op='set',path=['properties','deflection-'+profile,'modifiers',0,'value'],value=ratio) for profile in ('light','medium','heavy')]) for ratio in (.75,.25)]
    result['deflection']=request('deflection','job.submit',dict(plan=p))
    r=default_ruleset();r['formulas']['hp_nominal']=dict(op='marginal',value=R('rank.hp'),bands=[[4,30],[None,15]])
    r['price_formulas']['hp']=O('ceil',O('add',1,O('div',R('rank'),2)))
    r['triggers']=[dict(name='low-hp-armor',event='turn_start',when=O('lt',R('self.hp'),O('mul',.5,R('self.max_hp'))),max_per_combat=100,
        effects=[dict(target='self',field='armor',mode='add',value=2,duration=1)])]
    result['conditional']=request('conditional','ruleset.create',dict(ruleset=r))
    r=default_ruleset();r['properties']['accuracy-four']=dict(weight=0,cost=10,requirements=True,excludes=[],modifiers=[dict(stat='physical_accuracy',mode='add',value=4,when=True)])
    b=standard_build('damage');b.update(properties=['accuracy-four'],ranks={'accuracy':6},training_weights={},substitute=['accuracy'],final_spending=['physical_damage','hp'])
    result['substitution']=request('substitution','build.construct',dict(ruleset=r,build=b,level=25))
    p=deepcopy(simple);p.update(kind='optimize',trials=10,optimization=dict(base=standard_build('damage'),max_candidates=3,
        candidates=[dict(standard_build('damage'),attribute_weights=dict(str=.4,dex=.15,end=.3,int=0,skill=.15)),standard_build('generalist')]),
        objectives=[dict(metric='win_rate',weight=1),dict(metric='robustness',weight=.5)])
    result['optimization']=request('optimization','job.submit',dict(plan=p))
    return result


def main():
    target=ROOT/'examples/research-4';target.mkdir(exist_ok=True)
    for name,value in examples().items():
        text=json.dumps(value,indent=2)+'\n'
        assert len(text.encode())<262144,name
        (target/(name.replace('_','-')+'.json')).write_text(text,encoding='utf-8')

if __name__=='__main__':main()
