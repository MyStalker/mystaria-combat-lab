"""Compact report from summarize.py output: python summarize.py r4-out.json > r4-sum.json; python report_r4.py r4-sum.json"""
import json, math, sys
d = json.load(open(sys.argv[1], encoding="utf-8")); N = d["names"]
def rms(names, v, ex=("AR-specialist", "tank")):
    x = [r for n, r in zip(names, v) if n not in ex]; return math.sqrt(sum((a - 50) ** 2 for a in x) / len(x))
for j, e in d["jobs"].items():
    L = e["ladders"]; levels = sorted({int(l) for v in L.values() for l in v})
    base = [n for n in N if n != "tank"]; k = len(next(iter(next(iter(L.values())).values())))
    names = sorted(base + ["tank"]) if k == len(base) + 1 else base
    print("==", j, e["state"], e["done"], "builds", names)
    if len(levels) > 1:
        for v, lv in L.items():
            r = [rms(names, lv[str(l)]) for l in levels]
            print(f"{v:22s} rms " + " ".join(f"{x:5.2f}" for x in r) + f"  mean {sum(r)/len(r):5.2f}")
        for v, lv in L.items():
            print("--", v)
            for i, n in enumerate(names):
                print(f"   {n:14s} " + " ".join(f"{lv[str(l)][i]:5.1f}" for l in levels))
    else:
        l = str(levels[0]); b = rms(names, L["baseline"][l]); print(f"L{l} base rms {b:.2f}")
        for dl, v in sorted((rms(names, lv[l]) - b, v) for v, lv in L.items() if v != "baseline"):
            print(f"   {v:22s} {dl:+.2f}")
        print("   baseline " + " ".join(f"{x:.1f}" for x in L["baseline"][l]))
