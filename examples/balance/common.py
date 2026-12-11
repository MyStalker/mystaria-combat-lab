import json,copy,sys
sys.path.insert(0,'/home/user/mystaria-combat-lab')
BA=json.load(open('/tmp/ba931.json'))
P142=json.load(open('/tmp/142.json'))
def M(bands,ref): return {"op":"marginal","value":{"ref":ref},"bands":bands}
STR_BANDS=[[50,1],[100,1.5],[None,2]]
END_BANDS=[[50,4],[100,3.5],[None,3]]
def baseline():
    r=copy.deepcopy(BA['ruleset']); r['name']='canon-r0'
    # canon rebase: STR-derived = 10 + marginal STR (legacy adds linear STR + base 10)
    r['formulas']['physical_raw']={"op":"floor","args":[{"op":"add","args":[{"ref":"legacy.physical_raw"},
        {"op":"mul","args":[{"ref":"rank.physical_damage"},{"ref":"unit.physical_damage"}]},
        {"op":"sub","args":[M(STR_BANDS,'attr.str'),{"ref":"attr.str"}]}]}]}
    props=copy.deepcopy(P142['ruleset']['properties'])
    # strict Hulking (canon Nov 24/26): doubled marginal STR-derived contribution, +0.7 WR, accuracy cap 8@L25 / 16@L100
    props['hulking']['modifiers']=[
        {"mode":"add","stat":"physical_raw","value":{"op":"add","args":[{"op":"mul","args":[0.7,{"ref":"equipment.weapon_rating"}]},M(STR_BANDS,'attr.str'),10]},"when":True},
        {"mode":"min","stat":"physical_accuracy","value":{"op":"curve","value":{"ref":"level"},"points":[[1,8],[25,8],[100,16]]},"when":True}]
    # Honed handling stand-in: DEX requirement scales 0 -> 18 (L25) -> 60 (L100)
    props['honed']['requirements']={"op":"ge","args":[{"ref":"attr.dex"},{"op":"curve","value":{"ref":"level"},"points":[[1,0],[25,18],[100,60]]}]}
    r['properties'].update(props)
    return r
def build(name,arch,aw,tw,profile='medium',props=(),final=None,**kw):
    b=dict(name=name,archetype=arch,classification='representative',hero=True,attribute_weights=aw,training_weights=tw,
        equipment_profile=profile,properties=list(props),ranks={},min_ranks={},max_ranks={},substitute=[],equipment_budget=1e9,
        final_spending=final or ["accuracy","physical_damage","hp","evasion","armor"],starting_base={k:15 for k in ('str','dex','end','int','skill')})
    b.update(kw); return b
def a(s=0,d=0,e=0,i=0,k=0): return dict(str=s,dex=d,end=e,int=i,skill=k)
def roster():
    T=lambda acc=0,ev=0,hp=0,pd=0,ar=0: {k:v for k,v in dict(accuracy=acc,evasion=ev,hp=hp,physical_damage=pd,armor=ar).items() if v}
    caster=[b for b in BA['builds'] if b['name']=='junk-balanced'][0]
    caster=copy.deepcopy(caster); caster['name']='caster'; caster['archetype']='caster'
    return [
      build('damage','damage',a(.65,.1,.15,0,.1),T(.3,.2,.3,.2)),
      build('accuracy','accuracy',a(.3,.3,.2,0,.2),T(.2,.1778,.2667,.3555)),
      build('evasion','evasion',a(.1,.6,.2,0,.1),T(.3,.2,.2,.3)),
      build('health','health',a(.2,.15,.55,0,.1),T(.3,.1,.2,.4)),
      build('armor','armor',a(.3,.1,.5,0,.1),T(.3,0,.1,.4,.2),'heavy'),
      build('generalist','generalist',a(.35,.15,.35,0,.15),T(.25,.25,.25,.25)),
      build('AR-specialist','AR-specialist',a(.4,.2,.4,0,0),T(.2,0,0,0,.8),final=["armor","accuracy","hp","physical_damage","evasion"]),
      build('skill-50','Skill-50',a(.2,.1,.2,0,.5),T(.25,.25,.25,.25)),
      build('barbarian','barbarian',a(.2,.15,.55,0,.1),T(.3,.1,.2,.4),'light',['hulking']),
      build('hulking-str','damage',a(.65,.1,.15,0,.1),T(.3,.2,.3,.2),'medium',['hulking']),
      build('honed-deflect','evasion',a(.1,.6,.2,0,.1),T(.3,.2,.2,.3),'medium',['honed','deflection-medium']),
      caster]
LEVELS=[1,5,10,25,50,75,100]
def plan(rs,builds,trials,seed,variants=(),levels=LEVELS,kind=None):
    p=dict(kind=kind or ('sweep' if variants else 'tournament'),ruleset=rs,builds=builds,levels=levels,trials=trials,seed=seed,max_rounds=50,
        max_encounters=2000000,max_work=1000000000)
    if variants:p['variants']=list(variants)
    return p

def make(str_bands=None,end_bands=None,hp_base=115,weapon_mult=2,acc=0.05,eva=0.05,armor_unit=None,armor_equip=1.0,
         hp_cap=1.5,hp_rank=1.0,hulk_wr=0.7,hulk_cap=1.0,hulk_cap_points=None,int_bands=None,hulk_base10=True,armor_curve=None,defl_ev=2,honed_acc=2,int_scale=1.0,acc_price=1.0,eva_price=1.0,hp_price=1.0,armor_price=1.0,eva_ladder=None,acc_ladder=None,name='canon-r0'):
    r=baseline(); r['name']=name
    sb=str_bands or STR_BANDS; eb=end_bands or END_BANDS
    r['formulas']['natural_hp']={"op":"add","args":[hp_base,M(eb,'attr.end')]}
    r['formulas']['physical_raw']={"op":"floor","args":[{"op":"add","args":[{"ref":"legacy.physical_raw"},
        {"op":"mul","args":[{"ref":"rank.physical_damage"},{"ref":"unit.physical_damage"}]},
        {"op":"sub","args":[M(sb,'attr.str'),{"ref":"attr.str"}]}]}]}
    r['base_parameters']['damage_identity']['weapon_multiplier']=weapon_mult
    bs=r['base_parameters']['base_stats']
    bs['physical_accuracy_coefficients'].update(str=acc,dex=acc); bs['magical_accuracy_coefficients'].update(int=acc,dex=acc)
    bs['evasion_coefficients'].update(dex=eva,end=eva)
    if armor_unit is not None: r['base_parameters']['training_schedule']['armor']['unit']=armor_unit
    if armor_curve:
        r['formulas']['armor']={"op":"add","args":[{"op":"mul","args":[armor_equip,{"ref":"legacy.armor"}]},{"op":"mul","args":[{"ref":"rank.armor"},{"op":"curve","value":{"ref":"level"},"points":armor_curve}]}]}
    elif armor_equip!=1.0:
        r['formulas']['armor']={"op":"add","args":[{"op":"mul","args":[armor_equip,{"ref":"legacy.armor"}]},{"op":"mul","args":[{"ref":"rank.armor"},{"ref":"unit.armor"}]}]}
    if hp_cap!=1.5:
        r['formulas']['hp_allowance']['args'][0]['args'][0]['args'][0]=hp_cap
    if hp_rank!=1.0:
        for x in r['base_parameters']['hp_training']['benefit']['anchors']: x['value']=round(x['value']*hp_rank,4)
    hk=r['properties']['hulking']['modifiers']
    hk[0]['value']['args'][0]['args'][0]=hulk_wr
    if not hulk_base10: hk[0]['value']['args']=hk[0]['value']['args'][:2]
    hk[1]['value']['points']=hulk_cap_points or [[l,round(v*hulk_cap,3)] for l,v in hk[1]['value']['points']]
    r['properties']['deflection-medium']['modifiers'][1]['value']=defl_ev
    r['properties']['honed']['modifiers'][0]['value']=honed_acc
    if int_bands: r['formulas']['magical_raw']['args'][0]['args'][0]['args'][0]['bands']=int_bands
    if int_scale!=1.0:
        r['formulas']['magical_raw']['args'][0]['args'][0]['args'][0]['bands']=[[50,1*int_scale],[100,1.5*int_scale],[None,2*int_scale]]
    ts=r['base_parameters']['training_schedule']
    if eva_ladder=='acc': ts['evasion']['price_ladder']=copy.deepcopy(ts['accuracy']['price_ladder'])
    if acc_ladder=='eva': ts['accuracy']['price_ladder']=copy.deepcopy(ts['evasion']['price_ladder'])
    for stat,f in (('accuracy',acc_price),('evasion',eva_price),('hp',hp_price),('armor',armor_price)):
        if f!=1.0: r['price_formulas'][stat]={"op":"max","args":[1,{"op":"ceil","args":[{"op":"mul","args":[f,{"ref":"default_price"}]}]}]}
    return r

def diff(base,new,path=(),depth=3):
    out=[]
    if isinstance(base,dict) and isinstance(new,dict) and len(path)<depth:
        for k in new:
            if k not in base: out.append(dict(op='set',path=list(path)+[k],value=new[k]))
            elif base[k]!=new[k]: out+=diff(base[k],new[k],path+(k,),depth)
        for k in base:
            if k not in new: out.append(dict(op='remove',path=list(path)+[k]))
        return out
    return [dict(op='set',path=list(path),value=new)]

KNOBS={
 'hp-per-END':      (dict(end_bands=[[50,3],[100,2.625],[None,2.25]]), dict(end_bands=[[50,5],[100,4.375],[None,3.75]])),
 'base-HP':         (dict(hp_base=85), dict(hp_base=145)),
 'STR-curve':       (dict(str_bands=[[50,1],[100,1.25],[None,1.5]]), dict(str_bands=[[50,1],[100,1.75],[None,2.5]])),
 'weapon-mult':     (dict(weapon_mult=1.5), dict(weapon_mult=2.5)),
 'accuracy-coef':   (dict(acc=0.0375), dict(acc=0.0625)),
 'evasion-coef':    (dict(eva=0.0375), dict(eva=0.0625)),
 'armor-training':  (dict(armor_unit=2), dict(armor_unit=4)),
 'armor-equipment': (dict(armor_equip=0.75), dict(armor_equip=1.25)),
 'HP-cap':          (dict(hp_cap=1.0), dict(hp_cap=2.0)),
 'HP-per-rank':     (dict(hp_rank=0.75), dict(hp_rank=1.25)),
 'hulking-WR':      (dict(hulk_wr=0.35), dict(hulk_wr=1.05)),
 'hulking-cap':     (dict(hulk_cap=0.75), dict(hulk_cap=1.25)),
 'deflection-EV':   (dict(defl_ev=1), dict(defl_ev=3)),
 'honed-acc':       (dict(honed_acc=1), dict(honed_acc=3)),
 'INT-curve':       (dict(int_scale=0.75), dict(int_scale=1.25)),
 'acc-price':       (None, dict(acc_price=1.5)),
}
def variants(knobs=KNOBS):
    b=make(); out=[]
    for k,(lo,hi) in knobs.items():
        for tag,kw in (('down',lo),('up',hi)):
            if kw is None: continue
            out.append(dict(label=f'{k}-{tag}',changes=diff(b,make(**kw))))
    return out
