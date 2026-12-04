"""Check that every pad lies on its own side (LV/HV) of the isolation gap.
usage: python check_domains.py board.kicad_pcb"""
import pcbnew, sys
from collections import defaultdict
b = pcbnew.LoadBoard(sys.argv[1]); mm = pcbnew.ToMM
XG = float(sys.argv[2]) if len(sys.argv) > 2 else 154.5
YG = float(sys.argv[3]) if len(sys.argv) > 3 else 115.0
ISO = {"U2", "U3", "U5", "U8", "U9"}
adj = defaultdict(set)
for f in b.GetFootprints():
    if f.GetReference() in ISO: continue
    ns = {p.GetNetname() for p in f.Pads() if p.GetNetname()}
    for a in ns: adj[a] |= ns
def comp(start):
    seen, st = {start}, [start]
    while st:
        for n in adj[st.pop()]:
            if n not in seen: seen.add(n); st.append(n)
    return seen
LV, HV = comp("GND"), comp("GNDPWR")
assert not (LV & HV), LV & HV
# isolator pins: explicit
iso_lv = {"U2": {"5", "6"}, "U3": {str(i) for i in range(11, 21)}, "U5": {"1", "2"},
          "U8": {str(i) for i in range(1, 9)}, "U9": {str(i) for i in range(1, 9)}}
inLV = lambda x, y: x < XG - 1.5 and y < YG - 1.5
inHV = lambda x, y: x > XG + 1.5 or y > YG + 1.5
bad = 0
for f in b.GetFootprints():
    r = f.GetReference()
    for p in f.Pads():
        n = p.GetNetname(); bb = p.GetBoundingBox()
        xs, ys = (mm(bb.GetLeft()), mm(bb.GetRight())), (mm(bb.GetTop()), mm(bb.GetBottom()))
        if r in ISO: dom = "LV" if p.GetNumber() in iso_lv[r] else "HV"
        elif n in LV: dom = "LV"
        elif n in HV: dom = "HV"
        else: continue
        corners = [(x, y) for x in xs for y in ys]
        ok = all(inLV(*c) for c in corners) if dom == "LV" else all(inHV(*c) for c in corners)
        if not ok:
            bad += 1; print(f"VIOLATION {r}.{p.GetNumber()} ({n}) {dom} at x{xs} y{ys}")
print("domain violations:", bad)
