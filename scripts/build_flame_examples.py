"""Explicit effective-sheet experiments, not verified equal-SP/wealth builds."""
from copy import deepcopy
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT),str(ROOT/"tests")]
from scripts.build_precision_examples import base
from combat_lab.pyromancy_schema import MODES

STRATEGIES = (*MODES, "adaptive_flame")
ARMORS = ((None,None),("boughsteel","heavy"),*( (m,c) for m in ("glassweave","nullporcelain") for c in ("light","medium","heavy")))


def policy(strategy="adaptive_flame", blue=.25, white=.5):
    return dict(version=1,strategy=strategy,mr_scope="armor_only_test",
        evaluation="expected_injury_discounted_burning_test",knowledge="public_effective_sheet_test",
        blue_mr_bypass=blue,white_mr_bypass=white,blue_burning_multiplier=.5,white_burning_multiplier=0)


def matchup(material="glassweave",kind="heavy",strategy="adaptive_flame",weight=.65,
            level=25,quality=2,precision=False,blue=.25,white=.5,build="str",resistance=1,extra_mr=0):
    m = base(level,quality,material or "boughsteel")["matchups"][0]
    a,b = m["combatants"]
    if material:
        b["armor"]["class"] = kind
    else:
        b["armor"] = None
        b["targeting"]["locations"] = []
    a["pyromancy"] = policy(strategy,blue,white)
    a["targeting"]["strategy"] = "precision" if precision else "ordinary"
    m["magic"]["typed_sr"]["mr_weight"] = weight
    b["magic_defense"]["fixture_element_resistance"]["fire"] = resistance
    b["magic_defense"]["fixture_extra_mr"] = extra_mr
    points = 2*(level-1)
    allocation = b["progression"]["allocated"]
    if build != "str":
        for k in allocation: allocation[k]=0
        if build == "end":
            allocation["str"]=points//3;allocation["end"]=points-points//3
        elif build == "balanced":
            for k in ("str","end","dex"): allocation[k]=points//3
            allocation["str"]+=points-sum(allocation.values())
        elif build == "mobile":
            for k in ("str","end","spd"): allocation[k]=points//3
            allocation["str"]+=points-sum(allocation.values())
            b["strategy"]="mobile"
        else: raise ValueError(build)
    m["name"] = f"L{level}_{material or 'bare'}_{kind or 'none'}_{strategy}_sr{weight:g}"+ ("_precision" if precision else "")
    return m


def spec(matchups, trials=5000):
    names={m["name"] for m in matchups}
    for m in matchups:
        mode=m["combatants"][0]["pyromancy"]["strategy"]
        control=m["name"].replace("_"+mode+"_","_ordinary_fire_")
        if control in names and control!=m["name"]:m["control"]=control
    return dict(experiment_type="caster_vs_warrior_v1",schema_version=2,seed=42,trials=trials,
                trace_trials=1,matchups=matchups)


def batches():
    groups = {}
    for weight in (.65,.10,.05,.025,0):
        ms=[matchup(mat,kind,s,weight) for mat,kind in ARMORS for s in STRATEGIES]
        for i in range(0,len(ms),16): groups[f"primary-sr{weight:g}-{i//16}"]=spec(ms[i:i+16])
    # Screen calibration using the same seed and ordinary/Blue Burning tradeoff.
    ms=[]
    for mat in ("glassweave","nullporcelain"):
        for weight in (0,.05,.65):
            for mode,values in (("blue_flame",(.15,.20,.25,.30,.35)),("white_flame",(.35,.40,.45,.50,.55,.60))):
                for v in values:
                    m=matchup(mat,"heavy",mode,weight,blue=v if mode=="blue_flame" else .25,white=v if mode=="white_flame" else .5)
                    m["name"]+=f"_p{v:g}";ms.append(m)
    for i in range(0,len(ms),16): groups[f"calibration-{i//16}"]=spec(ms[i:i+16],1000)
    ms=[]
    for mat in ("glassweave","nullporcelain"):
        for weight in (0,.025,.05,.10,.65):
            for s in STRATEGIES:
                ms.append(matchup(mat,"heavy",s,weight,precision=True))
    for i in range(0,len(ms),16):groups[f"precision-{i//16}"]=spec(ms[i:i+16],1000)
    ms=[]
    for level,q in ((10,1),(25,2),(50,3),(75,4),(100,5)):
        for mat in ("boughsteel","glassweave","nullporcelain"):
            for s in STRATEGIES:
                ms.append(matchup(mat,"heavy",s,.025,level,q))
    for i in range(0,len(ms),16):groups[f"progression-{i//16}"]=spec(ms[i:i+16],1000)
    ms=[]
    for build in ("str","end","balanced","mobile"):
        for mat in ("glassweave","nullporcelain"):
            for s in STRATEGIES:
                m=matchup(mat,"heavy",s,.025,build=build)
                m["name"]+="_"+build;ms.append(m)
    for r,mr in ((.5,0),(2,0),(3,0),(1,30)):
        for s in STRATEGIES:
            m=matchup("glassweave","heavy",s,.025,resistance=r,extra_mr=mr)
            m["name"]+=f"_r{r:g}_extra{mr}";ms.append(m)
    for i in range(0,len(ms),16):groups[f"diversity-{i//16}"]=spec(ms[i:i+16],1000)
    # Joint choice calibration: retain Burning as an alternative to a weaker
    # White bypass, rather than equating fixed-White failure with adaptive play.
    blocks=[]
    for mat in ("glassweave","nullporcelain"):
        for weight in (0,.025,.05,.10):
            control=matchup(mat,"heavy","ordinary_fire",weight)
            block=[control]
            for white in (.40,.45,.50,.55):
                m=matchup(mat,"heavy","adaptive_flame",weight,white=white)
                m["name"]+=f"_w{white:g}";m["control"]=control["name"];block.append(m)
            blocks.append(block)
    for i in range(0,len(blocks),3):
        groups[f"adaptive-calibration-{i//3}"]=spec([m for block in blocks[i:i+3] for m in block],1000)
    return groups


if __name__ == "__main__":
    import argparse
    parser=argparse.ArgumentParser()
    parser.add_argument("--output",type=Path,default=ROOT/"validation-output/flame-fixtures")
    parser.add_argument("--published-example",action="store_true")
    args=parser.parse_args();dest=args.output;dest.mkdir(exist_ok=True,parents=True)
    from combat_lab.magic_schema import validate
    for name,s in batches().items():
        validate(s)
        (dest/(name+".json")).write_text(json.dumps(s,indent=2)+"\n",encoding="utf-8")
    print("Validated and wrote flame-1 experimental batches")
    if args.published_example:
        ms=[matchup(strategy=s) for s in STRATEGIES]
        ms += [matchup("nullporcelain","heavy",s,0,precision=True) for s in STRATEGIES]
        example=spec(ms,20);validate(example)
        target=ROOT/"examples/flame-1/smoke.json";target.parent.mkdir(exist_ok=True)
        target.write_text(json.dumps(example,indent=2)+"\n",encoding="utf-8")
