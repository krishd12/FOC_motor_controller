"""v2 planes, power pours, keepouts, silk.  usage: python zones2.py board.kicad_pcb"""
import pcbnew, sys
from pcbnew import VECTOR2I, FromMM as M
b = pcbnew.LoadBoard(sys.argv[1])
KEEP = []
for z in list(b.Zones()):
    if z.GetZoneName().startswith("AI_"): b.Remove(z); KEEP.append(z)
for d in list(b.GetDrawings()):
    if isinstance(d, pcbnew.PCB_TEXT) and d.GetText() in ("LV  (3V3 / GND)", "HV  36V  (GNDPWR)", "ENCODER"):
        b.Remove(d); KEEP.append(d)

P = "/3-Phase Inverter/"
def outline(z, pts):
    o = z.Outline(); o.NewOutline()
    for x, y in pts: o.Append(M(x), M(y))
def zone(name, layer, net, pts, prio=0, clr=0.3, minw=0.25, thermal=True):
    z = pcbnew.ZONE(b); z.SetZoneName(name); z.SetLayer(layer); z.SetNet(b.FindNet(net))
    outline(z, pts); z.SetLocalClearance(M(clr)); z.SetMinThickness(M(minw))
    z.SetPadConnection(pcbnew.ZONE_CONNECTION_THERMAL if thermal else pcbnew.ZONE_CONNECTION_FULL)
    z.SetAssignedPriority(prio); b.Add(z); return z
def rule_area(name, layers, pts, tracks=False, vias=False, fills=False):
    k = pcbnew.ZONE(b); k.SetIsRuleArea(True); k.SetZoneName(name)
    k.SetDoNotAllowTracks(tracks); k.SetDoNotAllowVias(vias); k.SetDoNotAllowZoneFills(fills)
    k.SetDoNotAllowPads(False); k.SetDoNotAllowFootprints(False)
    k.SetLayerSet(layers); outline(k, pts); b.Add(k); return k

E = 0.3
X0, Y0, X1, Y1 = 119.0, 69.0, 181.0, 131.0
LV = [(X0 + E, Y0 + E), (153.0, Y0 + E), (153.0, 113.5), (X0 + E, 113.5)]
HV = [(156.0, Y0 + E), (X1 - E, Y0 + E), (X1 - E, Y1 - E), (X0 + E, Y1 - E), (X0 + E, 116.5), (156.0, 116.5)]
GAP = [(153.0, Y0), (156.0, Y0), (156.0, 116.5), (X0, 116.5), (X0, 113.5), (153.0, 113.5)]
# In2 VM plane only under the power stage (+ U2 input pad, bulk cap); quiet HV areas keep GNDPWR on In2
VMI = [(158.4, Y0 + E), (X1 - E, Y0 + E), (X1 - E, Y1 - E), (157.5, Y1 - E), (157.5, 116.6), (159.8, 116.6),
       (159.8, 74.6), (158.4, 74.6)]

zone("AI_GND_LV", pcbnew.In1_Cu, "GND", LV)
zone("AI_GNDPWR_HV", pcbnew.In1_Cu, "GNDPWR", HV)
zone("AI_3V3_LV", pcbnew.In2_Cu, "+3V3", LV)
zone("AI_GNDPWR_HV_IN2", pcbnew.In2_Cu, "GNDPWR", HV, prio=0)
zone("AI_VM_IN2", pcbnew.In2_Cu, "+36V_FUSED", VMI, prio=1)

Bc, Fc = pcbnew.B_Cu, pcbnew.F_Cu
# ---- bottom power stage pours (solid connection to pads)
pw = dict(prio=5, thermal=False)
zone("AI_B_VM_QB", Bc, "+36V_FUSED", [(157.2, 85.6), (160.3, 85.6), (160.3, 82.4), (165.25, 82.4), (165.25, 87.5), (157.2, 87.5)], **pw)
zone("AI_B_VM_QA", Bc, "+36V_FUSED", [(157.2, 95.1), (160.3, 95.1), (160.3, 94.5), (165.25, 94.5), (165.25, 99.5),
                                       (160.3, 99.5), (160.3, 97.2), (157.2, 97.2)], **pw)
zone("AI_B_VM_QC", Bc, "+36V_FUSED", [(160.3, 106.5), (165.25, 106.5), (165.25, 111.55), (160.4, 111.55), (160.4, 112.5),
                                       (157.2, 112.5), (157.2, 111.0), (160.3, 111.0)], **pw)
zone("AI_B_GND_B", Bc, "GNDPWR", [(157.2, 88.4), (162.25, 88.4), (162.25, 94.1), (157.2, 94.1)], **pw)
zone("AI_B_GND_A", Bc, "GNDPWR", [(157.15, 103.9), (160.3, 103.9), (160.3, 109.7), (157.15, 109.7)], **pw)
zone("AI_B_GND_C", Bc, "GNDPWR", [(157.15, 117.25), (160.2, 117.25), (160.2, 121.8), (157.15, 121.8)], **pw)
zone("AI_B_SLA", Bc, P + "SLA", [(157.15, 99.75), (162.25, 99.75), (162.25, 105.6), (160.5, 105.6), (160.5, 103.5), (157.15, 103.5)], **pw)
zone("AI_B_SLC", Bc, P + "SLC", [(157.15, 112.65), (162.25, 112.65), (162.25, 117.6), (160.45, 117.6), (160.45, 116.7), (157.15, 116.7)], **pw)
zone("AI_B_SHB", Bc, P + "SHB", [(165.55, 82.4), (173.5, 82.4), (180.6, 89.5), (180.6, 96.6), (174.2, 96.6), (171.6, 93.8),
                                  (162.45, 93.8), (162.45, 88.55), (165.55, 88.55)], **pw)
zone("AI_B_SHA", Bc, P + "SHA", [(165.55, 94.2), (171.3, 94.2), (173.7, 97.2), (180.6, 97.2), (180.6, 102.8), (174.0, 102.8),
                                  (171.5, 105.6), (162.45, 105.6), (162.45, 100.55), (165.55, 100.55)], **pw)
zone("AI_B_SHC", Bc, P + "SHC", [(165.55, 106.2), (171.8, 106.2), (174.4, 103.4), (180.6, 103.4), (180.6, 108.6), (174.5, 108.6),
                                  (171.5, 117.6), (162.45, 117.6), (162.45, 112.55), (165.55, 112.55)], **pw)
# ---- top DC-link pours
zone("AI_F_VM_DCLINK", Fc, "+36V_FUSED", [(167.7, 90.6), (170.0, 90.6), (170.0, 108.4), (167.7, 108.4)], **pw)
zone("AI_F_GND_DCLINK", Fc, "GNDPWR", [(170.6, 90.6), (172.6, 90.6), (172.6, 108.4), (170.6, 108.4)], **pw)
zone("AI_F_VM_FUSE", Fc, "+36V_FUSED", [(170.5, 70.6), (173.8, 70.6), (173.8, 75.6), (170.5, 75.6)], **pw)

# ---- keepouts / named areas
allcu = pcbnew.LSET.AllCuMask(b.GetCopperLayerCount())
rule_area("AI_ISOLATION_BARRIER", allcu, GAP, tracks=True, vias=True, fills=True)
bl = pcbnew.LSET(); bl.AddLayer(Bc)
rule_area("AI_POWER_STAGE_B", bl, [(159.2, Y0 + E), (X1 - E, Y0 + E), (X1 - E, Y1 - E), (156.0, Y1 - E), (156.0, 85.4), (159.2, 85.4)])

# inner layers are planes: the autorouter must not route on them
b.SetLayerType(pcbnew.In1_Cu, pcbnew.LT_POWER); b.SetLayerType(pcbnew.In2_Cu, pcbnew.LT_POWER)

# ---- silk: grid refs to Fab, domain labels
grid = ("C4 C5 C6 C7 C8 C9 C10 C11 C12 C13 C16 C17 C18 C19 C20 C21 C44 C45 FB1 FB2 R1 R2 R3 R5 C25 C26 "
        "C27 C28 C29 C34 C35 C36 C38 C39 C37 C46 R26 R32 R11 R12 R13 R14 R15 R16 R17 R18 R9 C30 C43 "
        "R21 C42 R22 R7 C41 R24 R8 R25 C31 C32 C33 Q7 Q8 Q9 Q10 Q11 Q12 R4 R6 C1 C2 C3 TH1 C22 C23 C24 "
        "R30 R31 C48 TP4 TP5 TP6 TP7 TP8 TP9 TP14").split()
for r in grid:
    f = b.FindFootprintByReference(r)
    f.Reference().SetLayer(pcbnew.B_Fab if f.IsFlipped() else pcbnew.F_Fab)
for txt, x, y, layer in (("LV  (3V3 / GND)", 136.5, 77.8, pcbnew.F_SilkS),
                         ("HV  36V  (GNDPWR)", 134.5, 129.8, pcbnew.F_SilkS),
                         ("ENCODER", 150.0, 106.0, pcbnew.B_SilkS)):
    t = pcbnew.PCB_TEXT(b); t.SetText(txt); t.SetLayer(layer); t.SetPosition(VECTOR2I(M(x), M(y)))
    t.SetTextSize(VECTOR2I(M(1.0), M(1.0))); t.SetTextThickness(M(0.15))
    if layer == pcbnew.B_SilkS: t.SetMirrored(True)
    b.Add(t)

pcbnew.ZONE_FILLER(b).Fill(b.Zones())
pcbnew.SaveBoard(sys.argv[1], b)
print("zones v2 done")
