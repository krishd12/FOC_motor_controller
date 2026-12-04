import pcbnew, sys
from pcbnew import VECTOR2I, FromMM as M, ToMM as mm
b = pcbnew.LoadBoard(sys.argv[1])
for r, x, y in (("U2", 122.0, 121.0), ("U3", 137.0, 116.5), ("Q1", 163.5, 84.0), ("C14", 164.5, 71.7), ("U4", 164.5, 104.4)):
    f = b.FindFootprintByReference(r); t = f.Reference()
    t.SetPosition(VECTOR2I(M(x), M(y))); t.SetTextAngleDegrees(0)
pcbnew.ZONE_FILLER(b).Fill(b.Zones())
for z in b.Zones():
    if z.GetZoneName().startswith("AI_"):
        print(f"{z.GetZoneName():22s} {z.GetLayerName() if not z.GetIsRuleArea() else 'all Cu':8s} net={z.GetNetname():12s} filled_area={z.GetFilledArea()/1e12 if hasattr(z,'GetFilledArea') else 0:.0f} mm2")
pcbnew.SaveBoard(sys.argv[1], b)
