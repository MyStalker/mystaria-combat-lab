"""Curate actual MCP outputs into a comparison CSV and compact JSON evidence.

Raw histories remain excluded from Git. This script never simulates encounters.
"""
import argparse
import csv
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parent.parent


def main():
    p=argparse.ArgumentParser();p.add_argument("--input",type=Path,default=ROOT/"validation-output/flame-1")
    p.add_argument("--output",type=Path,default=ROOT/"docs/flame-balance")
    args=p.parse_args();args.output.mkdir(exist_ok=True,parents=True)
    rows=[];batches=[]
    for file in sorted(args.input.glob("*.json")):
        if file.name=="validation.json":continue
        r=json.loads(file.read_text(encoding="utf-8"))
        if "resolved_configuration" not in r:continue
        batches.append(dict(file=file.name,ruleset=r["ruleset"],digest=r["simulation_sha256"],
            encounters=sum(m["encounters"] for m in r["matchups"]),performance=r["performance"]))
        for m,fixture in zip(r["matchups"],r["resolved_configuration"]["matchups"]):
            c,op=m["combatants"];a,b=fixture["combatants"];tot=c["metric_totals"];d=op["metric_totals"]
            armor=b.get("armor") or {};attrs=b["attributes"];fl=a["pyromancy"]
            row=dict(batch=file.stem,name=m["name"],level=a["level"],quality=a["caster"]["implements"][0]["quality"],
                material=armor.get("material","unarmored"),armor_class=armor.get("class","none"),
                warrior_strategy=b["strategy"],str=attrs["str"],end=attrs["end"],dex=attrs["dex"],spd=attrs["spd"],
                armor_str_requirement=armor.get("fixture_str_requirement",0),
                sr_policy=fixture["magic"]["typed_sr"]["policy"],sr_mr_weight=fixture["magic"]["typed_sr"]["mr_weight"],
                fire_resistance=b["magic_defense"]["fixture_element_resistance"]["fire"],
                independent_mr=b["magic_defense"]["fixture_extra_mr"],
                strategy=fl["strategy"],blue_bypass=fl["blue_mr_bypass"],white_bypass=fl["white_mr_bypass"],
                targeting=a.get("targeting",{}).get("strategy","ordinary"),
                encounters=m["encounters"],wins=c["wins"],win_rate=c["win_rate_all_encounters"],
                ci95_low=c["uncertainty"]["ci95"][0],ci95_high=c["uncertainty"]["ci95"][1],
                clusters=c["uncertainty"]["clusters"],draws=m["outcomes"]["draw"],timeouts=m["outcomes"]["timeout"],
                unresolved=m["outcomes"]["unresolved"],mean_rounds=m["rounds"]["mean"],
                direct_wounds=tot.get("spell_wounds",0),burning_wounds=tot.get("burning_wounds",0),
                fire_magnitude=tot.get("fire_magnitude_delivered",0),
                fire_activations=d.get("fire_transition_to_burning",0)+d.get("fire_transition_to_engulfed",0),
                fire_applications=d.get("fire_applications",0),fire_active_turns=d.get("fire_active_turns",0),
                burning_turns=d.get("fire_burning_turns",0),engulfed_turns=d.get("fire_engulfed_turns",0),
                mean_mp=c["resources"]["mp_consumed"]["mean"],mean_medium=c["resources"]["medium_consumed"]["mean"],
                warrior_power_attacks=op["metric_totals"]["power_attack"])
            for mode,f in c.get("flames",{}).items():
                for k,v in f.items():row[mode+"_"+k]=v
            for k,v in c.get("targeting",{}).get("totals",{}).items():row["target_"+k]=v
            rows.append(row)
    if not rows:raise RuntimeError("No completed MCP results")
    fields=list(dict.fromkeys(k for row in rows for k in row))
    with (args.output/"comparison.csv").open("w",encoding="utf-8",newline="") as f:
        w=csv.DictWriter(f,fieldnames=fields);w.writeheader();w.writerows(rows)
    evidence=dict(transport="isolated protected local MCP worker; NOT connected deployment",seed=42,
        encounters=sum(r["encounters"] for r in rows),matchups=len(rows),batches=batches,
        parity="Effective sheets; race/SP/wealth/full progression legality unverified",rows=rows)
    (args.output/"comparison.json").write_text(json.dumps(evidence,indent=2)+"\n",encoding="utf-8")
    print(json.dumps(dict(encounters=evidence["encounters"],matchups=len(rows))))


if __name__=="__main__":main()
