"""Print compact win-rate ladders from a labcall.py `wait` output file.

Usage: python summarize.py <wait-out.json>
Prints one JSON line: {"names": [...], "jobs": {job8: {"state":..., "ladders": {variant: {level: [pct,...]}}}}}
Rates are universal win rates in percent, one decimal, in `names` order.
"""
import json, sys
out = json.load(open(sys.argv[1], encoding="utf-8"))
names, jobs = None, {}
for job, rec in out.items():
    st = rec.get("status", {})
    entry = dict(state=st.get("state"), done=st.get("completed_encounters"), error=st.get("error") or st.get("failure"))
    lad = {}
    for g in (rec.get("summary") or {}).get("ladders", []):
        rows = sorted(g["ladder"], key=lambda b: b["name"])
        names = names or [b["name"] for b in rows]
        lad.setdefault(g["variant"], {})[str(g["level"])] = [round(100 * b["universal_win_rate"], 1) for b in rows]
    entry["ladders"] = lad
    jobs[job[:8]] = entry
print(json.dumps(dict(names=names, jobs=jobs), separators=(",", ":")))
