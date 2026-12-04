"""Split planes (LV/HV), isolation keepout, silk cleanup.  usage: python zones_silk.py board.kicad_pcb"""
import pcbnew, sys
from pcbnew import VECTOR2I, FromMM as M
b = pcbnew.LoadBoard(sys.argv[1])

# remove zones from a previous run of this script
for z in list(b.Zones()):
    if z.GetZoneName().startswith("AI_"):
        b.Remove(z)

def outline(z, pts):
    o = z.Outline(); o.NewOutline()
    for x, y in pts: o.Append(M(x), M(y))

E = 0.3  # edge inset
LV = [(115 + E, 65 + E), (154.5, 65 + E), (154.5, 115), (115 + E, 115)]
HV = [(157.5, 65 + E), (185 - E, 65 + E), (185 - E, 135 - E), (115 + E, 135 - E), (115 + E, 118), (157.5, 118)]
GAP = [(154.5, 65), (157.5, 65), (157.5, 118), (115, 118), (115, 115), (154.5, 115)]

def zone(name, layer, net, pts, prio=0):
    z = pcbnew.ZONE(b)
    z.SetZoneName(name); z.SetLayer(layer); z.SetNet(b.FindNet(net))
    outline(z, pts)
    z.SetLocalClearance(M(0.3)); z.SetMinThickness(M(0.25))
    z.SetPadConnection(pcbnew.ZONE_CONNECTION_THERMAL)
    z.SetAssignedPriority(prio)
    b.Add(z); return z

zone("AI_GND_LV", pcbnew.In1_Cu, "GND", LV)
zone("AI_GNDPWR_HV", pcbnew.In1_Cu, "GNDPWR", HV)
zone("AI_3V3_LV", pcbnew.In2_Cu, "+3V3", LV)
zone("AI_VM_HV", pcbnew.In2_Cu, "+36V_FUSED", HV)

# isolation barrier keepout: no tracks / vias / pours on any copper layer (pads of the bridging parts allowed)
k = pcbnew.ZONE(b)
k.SetIsRuleArea(True); k.SetZoneName("AI_ISOLATION_BARRIER")
k.SetDoNotAllowTracks(True); k.SetDoNotAllowVias(True); k.SetDoNotAllowZoneFills(True)
k.SetDoNotAllowPads(False); k.SetDoNotAllowFootprints(False)
ls = pcbnew.LSET.AllCuMask(b.GetCopperLayerCount()); k.SetLayerSet(ls)
outline(k, GAP)
b.Add(k)

# move reference designators of dense passive grids to the fab layer (keeps assembly drawing, cleans silk)
grid = ("C4 C5 C6 C7 C8 C9 C10 C11 C12 C13 C16 C17 C18 C19 C20 C21 C44 C45 FB1 FB2 R1 R2 R3 R5 C25 C26 "
        "C27 C28 C29 C34 C35 C36 C38 C39 C37 C46 R26 R32 R11 R12 R13 R14 R15 R16 R17 R18 R9 C30 C43 "
        "R21 C42 R22 R7 C41 R24 C31 C32 C33 Q7 Q8 Q9 Q10 Q11 Q12 R4 R6 C1 C2 C3").split()
for r in grid:
    f = b.FindFootprintByReference(r)
    t = f.Reference()
    t.SetLayer(pcbnew.B_Fab if f.IsFlipped() else pcbnew.F_Fab)

# domain labels
for txt, x, y, layer in (("LV  (3V3 / GND)", 137.5, 104.5, pcbnew.F_SilkS),
                         ("HV  36V  (GNDPWR)", 165.0, 130.5, pcbnew.F_SilkS),
                         ("ENCODER", 150.0, 106.2, pcbnew.B_SilkS)):
    t = pcbnew.PCB_TEXT(b); t.SetText(txt); t.SetLayer(layer)
    t.SetPosition(VECTOR2I(M(x), M(y)))
    t.SetTextSize(VECTOR2I(M(1.0), M(1.0))); t.SetTextThickness(M(0.15))
    if layer == pcbnew.B_SilkS: t.SetMirrored(True)
    b.Add(t)

pcbnew.ZONE_FILLER(b).Fill(b.Zones())
pcbnew.SaveBoard(sys.argv[1], b)
print("zones + silk done")
