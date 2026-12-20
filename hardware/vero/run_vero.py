import json, sys, os, importlib
sys.path.insert(0, os.path.dirname(__file__))
here = os.path.dirname(__file__)
netlist = json.load(open(os.path.join(here, "sch_netlist.json")))
which = sys.argv[1:] or ["single"]
placed = set()
for w in which:
    mod = importlib.import_module(f"layout_{w}")
    B = mod.build(netlist)
    errs = B.analyse()
    placed |= {p["ref"] for p in B.parts}
    print(f"== {w}: {len(B.parts)} parts, {len(B.cuts)} cuts, {len(B.links)} links")
    for e in errs:
        print("  ", e)
    for side in ("comp", "copper"):
        open(os.path.join(here, f"vero_{w}_{side}.svg"), "w", encoding="utf-8").write(B.svg(copper=(side == "copper")))
    open(os.path.join(here, f"vero_{w}_build.md"), "w", encoding="utf-8").write(B.build_list())
refs = {k.split(".")[0] for k in netlist}
offboard = {"C12", "SW1", "SW2", "SW3", "SW4", "DS1", "J1", "A1"}
print("not placed:", sorted(refs - placed - offboard))