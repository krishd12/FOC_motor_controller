"""Layout v2: 62 x 62 mm board, encoder centred, L-shaped isolation barrier.
usage: python place2.py board.kicad_pcb   (board must already contain the J5/J6/R32 sync from place.py)"""
import pcbnew, sys
from pcbnew import VECTOR2I, FromMM as M, ToMM as mm

PCB = sys.argv[1]
b = pcbnew.LoadBoard(PCB)

X0, Y0, X1, Y1 = 119.0, 69.0, 181.0, 131.0      # 62 x 62 mm, centre (150,100)
XG, YG = 154.5, 115.0                            # barrier centre lines (3 mm gaps)

KEEP = []
# ---------------------------------------------------------------- outline, holes, old AI items
for d in list(b.GetDrawings()):
    if d.GetLayerName() == "Edge.Cuts":
        d.SetStart(VECTOR2I(M(X0), M(Y0))); d.SetEnd(VECTOR2I(M(X1), M(Y1)))
    elif isinstance(d, pcbnew.PCB_TEXT) and d.GetText() in ("LV  (3V3 / GND)", "HV  36V  (GNDPWR)", "ENCODER"):
        b.Remove(d); KEEP.append(d)
for z in list(b.Zones()):
    if z.GetZoneName().startswith("AI_"): b.Remove(z); KEEP.append(z)
for t in list(b.GetTracks()): b.Remove(t); KEEP.append(t)

def fp(r):
    f = b.FindFootprintByReference(r); assert f, r; return f
def P(p): return p if isinstance(p, pcbnew.PAD) else pcbnew.Cast_to_PAD(p)
def pad(f, n): return P(f.FindPadByNumber(str(n))).GetPosition()
def side(f, bottom):
    if f.IsFlipped() != bottom: f.Flip(f.GetPosition(), pcbnew.FLIP_DIRECTION_LEFT_RIGHT)
def place(ref, x, y, rot=0, bottom=False):
    f = fp(ref); side(f, bottom); f.SetOrientationDegrees(rot); f.SetPosition(VECTOR2I(M(x), M(y))); return f
def place_pad(ref, n, x, y, rot, bottom=False):
    f = place(ref, 0, 0, rot, bottom); p = pad(f, n); f.SetPosition(VECTOR2I(M(x) - p.x, M(y) - p.y)); return f
def orient(ref, x, y, ok, bottom=False, anchor=None):
    for rot in (0, 90, 180, 270):
        f = place_pad(ref, anchor[0], anchor[1], anchor[2], rot, bottom) if anchor else place(ref, x, y, rot, bottom)
        if ok(f): return f
    raise RuntimeError("no orientation for " + ref)
def mx(f, ns): return sum(mm(pad(f, n).x) for n in ns) / len(ns)
def my(f, ns): return sum(mm(pad(f, n).y) for n in ns) / len(ns)
cx = lambda f: mm(f.GetPosition().x)
cy = lambda f: mm(f.GetPosition().y)

for r, x, y in (("H1", 122.5, 72.5), ("H2", 177.5, 72.5), ("H3", 177.5, 127.5), ("H4", 122.5, 127.5)):
    place(r, x, y)

# ================================================================ BOTTOM (encoder / motor side)
place("U6", 150.0, 100.0, 90, bottom=True)
orient("U1", 136.1, 94.0, lambda f: my(f, range(33, 49)) > cy(f) + 3 and mx(f, range(17, 33)) > cx(f) + 3, bottom=True)
u1 = fp("U1")
px = (mm(pad(u1, 5).x) + mm(pad(u1, 6).x)) / 2; py = (mm(pad(u1, 5).y) + mm(pad(u1, 6).y)) / 2
place("Y1", px, py - 3.0, 0, bottom=True)
place("U7", 126.25, 100.0, 90, bottom=True)
place("D1", 125.0, 109.5, 0, bottom=True)
place("TP1", 126.4, 106.0, 0, bottom=True)
ISO_X = 152.6     # LV pads end at x<149, HV pads start at x>156.4
orient("U9", ISO_X, 79.6, lambda f: mx(f, range(1, 9)) < ISO_X - 3 and mx(f, range(9, 17)) > ISO_X + 3, bottom=True)

# power stage: phases B (top), A (middle), C (bottom) so both shunts sit low, near the ADC
FX = 163.9
for ref, y, hi in (("Q9", 85, 1), ("Q10", 91, 0), ("Q7", 97, 1), ("Q8", 103, 0), ("Q11", 109, 1), ("Q12", 115, 0)):
    if hi: orient(ref, FX, y, lambda f: mx(f, [5, 6, 7, 8]) < cx(f) - 2 and abs(mx(f, [5]) - mx(f, [8])) < .1, bottom=True)
    else:  orient(ref, FX, y, lambda f: mx(f, [1, 2, 3]) < cx(f) - 2 and abs(mx(f, [1]) - mx(f, [3])) < .1, bottom=True)
place("C2", 158.4, 88.0, 90, bottom=True)                   # VM 86.5 (Q9 drain) / GND 89.5 (Q10 source)
place("C1", 158.4, 94.6, 270, bottom=True)                  # GND 93.1 (Q10 source) / VM 96.1 (Q7 drain)
place("C3", 158.4, 110.2, 270, bottom=True)                 # GND 108.9 (R4 GND pad) / VM 111.9 (Q11 drain)
for ref, y in (("R4", 103.5), ("R6", 116.9)):              # shunt pad4 (SLx) beside the low-side sources
    orient(ref, 158.1, y, lambda f: my(f, [4]) < my(f, [1]) - 2 and abs(mx(f, [4]) - mx(f, [1])) < 0.5, bottom=True)
place("D3", 170.0, 72.5, 0, bottom=True)
# test points on the bottom HV band (below the isolators)

# ================================================================ connectors / THT
for r, y in (("J1", 86.0), ("J10", 119.2)):
    place(r, X1 - 11.55, y, -90)
for r, y in (("J8", 94.0), ("J7", 100.0), ("J9", 106.0)):          # SHB / SHA / SHC
    place(r, 177.0, y)
row = lambda f: mx(f, [2]) > mx(f, [1]) + 1 and abs(my(f, [2]) - my(f, [1])) < .1
col = lambda f: my(f, [2]) > my(f, [1]) + 1 and abs(mx(f, [2]) - mx(f, [1])) < .1
orient("J3", 0, 0, row, anchor=(1, 127.8, 71.6))       # SWD
orient("J5", 0, 0, row, anchor=(1, 139.0, 71.6))       # UART
orient("J2", 0, 0, col, anchor=(1, 121.1, 90.0))       # BOOT0 jumper
orient("J6", 0, 0, col, anchor=(1, 121.1, 99.0))       # CAN connector (L/H/GND)
orient("J4", 0, 0, col, anchor=(1, 121.1, 108.0))      # CAN termination jumper
place("SW1", 121.0, 86.0, 90)
# isolated DC/DC across the vertical barrier at the top edge (body hangs down into the board)
orient("U2", 0, 0, lambda f: mx(f, [1]) > mx(f, [6]) + 5 and abs(my(f, [1]) - my(f, [6])) < .1
       and mm(f.GetCourtyard(pcbnew.F_CrtYd).BBox().Centre().y) > 72.3, anchor=(3, XG + 2.54, 72.3))
# enable optocoupler across the horizontal barrier, bottom-left
orient("U5", 0, 0, lambda f: my(f, [3, 4]) > my(f, [1, 2]) + 5 and mx(f, [1]) > mx(f, [2]), anchor=(1, 129.6, YG - 3.81))
place_pad("C14", 1, 158.0, 123.75, 0)

# ================================================================ TOP
orient("U8", ISO_X, 87.0, lambda f: mx(f, range(1, 9)) < ISO_X - 3 and mx(f, range(9, 17)) > ISO_X + 3)
orient("U3", 145.3, YG, lambda f: my(f, range(11, 21)) < YG - 3 and my(f, range(1, 11)) > YG + 3)
orient("U4", 162.0, 100.0, lambda f: mx(f, range(25, 33)) < cx(f) - 2 and my(f, range(17, 25)) < cy(f) - 2)
place("F1", 170.0, 72.5, 0)

# DC-link bank: 6 between the XT30s (next to phase pads), 4 above the driver
for i, r in enumerate(["C4", "C5", "C6", "C7", "C8", "C9"]):
    place(r, 170.3, 92.0 + 3.0 * i, 0)
# driver support: charge pump + VM caps below U4, logic parts in a column right of the SPI channel
place("C33", 159.9, 104.9); place("C31", 164.6, 104.9)
place("C32", 159.9, 107.5); place("C10", 164.6, 107.5)
place("C11", 159.9, 110.1); place("C12", 164.6, 110.1)
place("C13", 159.9, 112.7)
place("C41", 159.9, 94.7, 90)
place("C44", 159.9, 83.1, 90); place("C45", 159.9, 86.9, 90)      # isolator VCC2 (U8 top, U9 bottom)
for i, r in enumerate(["R7", "R24", "R8", "R25", "D4"]):
    place(r, 165.4, 82.0 + 2.2 * i)
place("Q1", 165.3, 94.0, 0)
place("TP8", 162.2, 82.3, 0); place("TP9", 162.2, 85.1, 0); place("TP14", 162.2, 87.9, 0)

# AMC131M03 supply network (below U3 pins 1-5)
amc = [["C16", "C17", "C18", "C19"],
       ["C20", "C21", "FB1", "FB2"]]
for j, rr in enumerate(amc):
    for i, r in enumerate(rr):
        place(r, 132.2 + 3.9 * i, 122.6 + 2.6 * j, 0)
# current-sense RC filters under U3 AIN pins 7-10 (A: 7 L / 8 H, C: 9 H / 10 L), RAW inputs face the shunts
place("C26", 150.68, 122.7, 0)                   # C: pad1 H left, pad2 L right
place("R5", 152.2, 124.7, 0); place("R3", 152.2, 126.6, 0)
place("C25", 147.84, 125.0, 180)                  # A: pad1 H right, pad2 L left
orient("R1", 148.54, 127.69, lambda f: my(f, [1]) < my(f, [2]))
orient("R2", 146.64, 127.69, lambda f: my(f, [1]) < my(f, [2]))
for i, r in enumerate(["TP4", "TP5", "TP6", "TP7"]):   # sense test points (bottom)
    place(r, (147.4, 144.8, 150.0, 152.6)[i], 129.2, 0, bottom=True)
place("TP12", 158.0, 128.4, 0, bottom=True)

# LV: MCU grid over U1 (6 cols x 4 rows, vertical 0805)
mcu = [["C27", "C28", "C29", "C34", "C35", "C36"],
       ["C38", "C39", "C37", "C46", "R26", "R32"],
       ["R11", "R12", "R13", "R14", "R15", "R16"],
       ["R17", "R18", "R9", None, None, None]]
for j, rr in enumerate(mcu):
    for i, r in enumerate(rr):
        if r: place(r, 130.1 + 2.4 * i, 85.5 + 4.0 * j, 90)
place("C30", 145.6, 95.0, 90); place("C43", 147.6, 95.0, 90)
# encoder
place("R21", 146.8, 100.0, 90); place("C42", 149.2, 100.0, 90); place("R22", 151.6, 100.0, 90)
place("TH1", 151.6, 95.0, 90)
# AMC LV caps
place("C22", 145.0, 106.4, 90); place("C23", 147.4, 106.4, 90); place("C24", 149.8, 106.4, 90)
# DRV enable chain + EN LED (next to the optocoupler LED pins)
place("R29", 129.0, 102.6); place("Q3", 132.9, 102.6, 0); place("R27", 136.8, 102.6); place("R10", 140.7, 102.6)
place("R20", 129.0, 106.2); place("Q2", 132.9, 106.2, 0); place("R19", 136.8, 106.2); place("D2", 140.7, 106.2)
# opto output divider (HV, next to U5 transistor pins)
place("R30", 122.6, 117.8); place("R31", 122.6, 120.2); place("C48", 122.6, 122.6)
# CAN + 3V3 entry
place("TP2", 127.6, 89.0); place("TP3", 127.6, 92.0)
place("R23", 126.0, 96.0, 90); place("C40", 126.0, 100.0, 90)
place("F3", 124.9, 103.4, 90); place("C15", 124.9, 107.3, 90)

pcbnew.SaveBoard(PCB, b)
print("v2 placed")
