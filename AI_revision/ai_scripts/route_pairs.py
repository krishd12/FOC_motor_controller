"""Hand-routed differential pairs: CANH/CANL and both current-sense chains.  usage: python route_pairs.py board"""
import pcbnew, sys
sys.path.insert(0, __file__.rsplit("\\", 1)[0].rsplit("/", 1)[0])
from rt import R, offset, clear_tag
b = pcbnew.LoadBoard(sys.argv[1]); r = R(b, "pairs")
F, B = pcbnew.F_Cu, pcbnew.B_Cu
P = "/3-Phase Inverter/"; C = "/CAN + Magnetic Encoder/"
AH, AL, CH, CL = P + "A_SENSE_H_RAW", P + "A_SENSE_L_RAW", P + "C_SENSE_H_RAW", P + "C_SENSE_L_RAW"
fAH, fAL, fCH, fCL = P + "A_SENSE_H", P + "A_SENSE_L", P + "C_SENSE_H", P + "C_SENSE_L"
clear_tag(b, {AH, AL, CH, CL, fAH, fAL, fCH, fCL, C + "CANH", C + "CANL"})
HP = 0.225   # half pitch: 0.2 mm tracks, 0.25 mm gap

# ---------------- phase A shunt R4 (bottom) -> RC filter under U3 (top). Pair runs on F.Cu over the GNDPWR plane,
# along the HV side of the barrier, then along the bottom edge.
r.trk(AH, B, [(156.64, 101.23), (156.64, 99.05)]); r.via(AH, 156.64, 99.05)
r.trk(AL, B, [(156.85, 107.0), (156.85, 107.95)]); r.via(AL, 156.85, 107.95)
cA = [(156.425, 108.6), (156.425, 117.0), (155.725, 117.7), (155.725, 129.625), (149.5, 129.625)]
hA = offset(cA, -HP)   # H on the west / north side
lA = offset(cA, +HP)
r.trk(AH, F, [(156.64, 99.05), (156.2, 99.49)] + [(156.2, 99.49)] + hA[:-1] + [(148.54, hA[-1][1]), (148.54, 128.6)])
r.trk(AL, F, [(156.85, 107.95), (lA[0][0], 108.15)] + lA[:-1] + [(146.64, lA[-1][1]), (146.64, 128.6)])

# ---------------- phase C shunt R6 (bottom) -> filter: pair on B.Cu, vias up at the RAW resistor pads
cC = [(156.3, 117.075), (154.375, 117.075), (154.375, 124.2)]
hC = offset(cC, +HP)   # heading west: left = south ... H must be the north/west line
lC = offset(cC, -HP)
hC, lC = (hC, lC) if hC[0][1] < lC[0][1] else (lC, hC)
r.trk(CH, B, [(156.64, 115.6), (156.64, hC[0][1]), hC[0]] + hC[1:] + [(hC[-1][0], 126.6)])
r.via(CH, hC[-1][0], 126.6); r.trk(CH, F, [(hC[-1][0], 126.6), (153.11, 126.6)])
r.trk(CL, B, [(156.64, 118.0), (156.1, 118.0), (lC[0][0] - 0.2, lC[0][1])] + lC[1:] + [(lC[-1][0] + 0.15, lC[-1][1] + 0.15), (lC[-1][0] + 0.15, 124.7)])
r.via(CL, lC[-1][0] + 0.15, 124.7); r.trk(CL, F, [(lC[-1][0] + 0.15, 124.7), (153.11, 124.7)])

# ---------------- filtered side (F.Cu) U3 AIN pins -> filter caps -> series resistors, + test point vias
r.trk(fAL, F, [(147.21, 119.85), (147.21, 121.3), (146.89, 121.62), (146.89, 126.0), (146.64, 126.25), (146.64, 126.78)])
r.trk(fAH, F, [(148.47, 119.85), (148.47, 121.3), (148.79, 121.62), (148.79, 126.0), (148.54, 126.25), (148.54, 126.78)])
r.trk(fCH, F, [(149.75, 119.85), (149.75, 126.6), (151.29, 126.6)])
r.trk(fCL, F, [(151.01, 119.85), (151.01, 121.2), (151.63, 121.82), (151.63, 123.9), (151.29, 124.24), (151.29, 124.7)])
for net, (vx, vy), tp in ((fAL, (146.89, 125.95), "TP5"), (fAH, (148.79, 125.95), "TP4"),
                          (fCH, (149.75, 124.5), "TP6"), (fCL, (151.63, 123.75), "TP7")):
    r.via(net, vx, vy)
    p = b.FindFootprintByReference(tp).Pads()[0].GetPosition(); tx, ty = pcbnew.ToMM(p.x), pcbnew.ToMM(p.y)
    r.trk(net, B, [(vx, vy), (vx, ty - abs(tx - vx)), (tx, ty)])

# ---------------- CAN: J6 (CANL pin1 / CANH pin2) -> SN65HVD230 (bottom), coupled on B.Cu
r.trk(C + "CANL", B, [(121.1, 99.0), (125.61, 99.0), (125.61, 97.53)])
r.trk(C + "CANH", B, [(121.1, 101.54), (122.5, 101.54), (124.59, 99.45), (126.89, 99.45), (126.89, 97.53)])
# CANH stubs: termination resistor R23 and test point TP2 (top)
r.trk(C + "CANH", B, [(126.89, 99.45), (127.6, 99.45)]); r.via(C + "CANH", 127.6, 99.45, 0.6, 0.3)
r.trk(C + "CANH", F, [(127.6, 99.45), (127.6, 97.6), (126.9, 96.91), (126.0, 96.91)])
r.trk(C + "CANH", F, [(127.6, 99.45), (128.75, 98.3), (128.75, 89.0), (127.6, 89.0)])
# CANL stubs on F.Cu from the THT connector pin: test point TP3 and termination jumper J4
r.trk(C + "CANL", F, [(121.1, 99.0), (122.6, 97.5), (122.6, 93.4), (124.0, 92.0), (127.6, 92.0)])
r.trk(C + "CANL", F, [(121.1, 99.0), (122.6, 100.5), (122.6, 106.5), (121.1, 108.0)])

pcbnew.ZONE_FILLER(b).Fill(b.Zones())
pcbnew.SaveBoard(sys.argv[1], b)
print("pairs routed")
