import pcbnew, sys, math
from pcbnew import VECTOR2I, FromMM as M, ToMM as mm

PCB = sys.argv[1]
b = pcbnew.LoadBoard(PCB)
FPLIB = "C:/Program Files/KiCad/10.0/share/kicad/footprints/"

XG, YG = 156.0, 116.5          # isolation barrier centre lines
GAPH = 1.5                     # half gap (3 mm total)

def fp(r):
    f = b.FindFootprintByReference(r)
    assert f, r
    return f

# ---------------------------------------------------------------- sync schematic changes
KEEP = []
def replace_fp(ref, lib, name, value=None):
    old = fp(ref)
    new = pcbnew.FootprintLoad(FPLIB + lib + ".pretty", name)
    new.SetReference(ref)
    new.SetValue(value or old.GetValue())
    new.SetPath(old.GetPath())
    new.SetFPIDAsString(f"{lib}:{name}")
    nets = {p.GetNumber(): p.GetNet() for p in old.Pads()}
    b.Remove(old)
    b.Add(new)
    KEEP.extend([old, new])
    return new, nets

def P(p):
    return p if isinstance(p, pcbnew.PAD) else pcbnew.Cast_to_PAD(p)

def setnets(f, m):
    for num, n in m.items():
        p = P(f.FindPadByNumber(num))
        assert p, (f.GetReference(), num)
        p.SetNet(n if isinstance(n, pcbnew.NETINFO_ITEM) else b.FindNet(n))

gnd = b.FindNet("GND")
j5, n5 = replace_fp("J5", "Connector_PinHeader_2.54mm", "PinHeader_1x03_P2.54mm_Vertical", "Header 3pos")
n5["3"] = gnd; setnets(j5, n5)
j6, n6 = replace_fp("J6", "Connector_PinSocket_2.54mm", "PinSocket_1x03_P2.54mm_Vertical", "CAN (H/L/GND)")
n6["3"] = gnd; setnets(j6, n6)
if not b.FindFootprintByReference("R32"):
    r32 = pcbnew.FootprintLoad(FPLIB + "Resistor_SMD.pretty", "R_0805_2012Metric")
    r32.SetReference("R32"); r32.SetValue("100K")
    r32.SetFPIDAsString("Resistor_SMD:R_0805_2012Metric")
    r32.SetPath(pcbnew.KIID_PATH("/ed42fbd5-8438-4f21-b426-dd63e8ded1d7/7279cd7b-044f-4e94-b9c3-c26fd7dcf47a"))
    b.Add(r32)
    r32 = b.FindFootprintByReference("R32")
    setnets(r32, {"1": "/MCU/BOOT0", "2": "GND"})
fp("R24").SetValue("4.7k")
fp("C15").SetValue("10uF")

# ---------------------------------------------------------------- helpers
def side(f, bottom):
    if f.IsFlipped() != bottom:
        f.Flip(f.GetPosition(), pcbnew.FLIP_DIRECTION_LEFT_RIGHT)

def pad(f, n):
    return P(f.FindPadByNumber(str(n))).GetPosition()

def place(ref, x, y, rot=0, bottom=False):
    f = fp(ref)
    side(f, bottom)
    f.SetOrientationDegrees(rot)
    f.SetPosition(VECTOR2I(M(x), M(y)))
    return f

def place_pad(ref, n, x, y, rot, bottom=False):
    """place so that pad n lands on (x,y)"""
    f = place(ref, 0, 0, rot, bottom)
    p = pad(f, n)
    f.SetPosition(VECTOR2I(M(x) - p.x, M(y) - p.y))
    return f

def orient(ref, x, y, ok, bottom=False, anchor=None):
    """try 0/90/180/270 until predicate ok(f) holds"""
    for rot in (0, 90, 180, 270):
        f = place_pad(ref, anchor[0], anchor[1], anchor[2], rot, bottom) if anchor else place(ref, x, y, rot, bottom)
        if ok(f):
            return f
    raise RuntimeError("no orientation for " + ref)

def mx(f, ns): return sum(mm(pad(f, n).x) for n in ns) / len(ns)
def my(f, ns): return sum(mm(pad(f, n).y) for n in ns) / len(ns)
cx = lambda f: mm(f.GetPosition().x)
cy = lambda f: mm(f.GetPosition().y)

# ================================================================ BOTTOM  (encoder side)
place("U6", 150.0, 100.0, 90, bottom=True)                      # magnetic encoder, board centre

orient("U1", 134.0, 93.0, lambda f: mx(f, range(33, 49)) > cx(f) + 3 and my(f, range(49, 65)) > cy(f) + 3, bottom=True)
u1 = fp("U1")
p5 = (mm(pad(u1, 5).x) + mm(pad(u1, 6).x)) / 2, (mm(pad(u1, 5).y) + mm(pad(u1, 6).y)) / 2
place("Y1", p5[0] - 3.2, p5[1], 90, bottom=True)                # resonator hugging OSC pins
orient("U7", 122.2, 100.8, lambda f: mx(f, [6, 7]) < cx(f) and abs(mx(f, [1]) - mx(f, [8])) < 1, bottom=True)
place("D1", 121.0, 108.8, 0, bottom=True)                       # 3V3 TVS

# isolators straddling the horizontal barrier (LV pins up, HV pins down)
for ref, x in (("U9", 133.2), ("U8", 144.7)):
    orient(ref, x, YG, lambda f: my(f, range(1, 9)) < YG - 3 and my(f, range(9, 17)) > YG + 3, bottom=True)

# power stage
for ref, y, hi in (("Q7", 85, 1), ("Q8", 91, 0), ("Q9", 97, 1), ("Q10", 103, 0), ("Q11", 109, 1), ("Q12", 115, 0)):
    if hi:
        orient(ref, 165.69, y, lambda f: mx(f, [5, 6, 7, 8]) < cx(f), bottom=True)
    else:
        orient(ref, 165.69, y, lambda f: mx(f, [1, 2, 3]) < cx(f), bottom=True)
for ref, y in (("R4", 92.2), ("R6", 116.2)):
    orient(ref, 159.8, y, lambda f: my(f, [4]) < my(f, [1]) - 2 and abs(mx(f, [4]) - mx(f, [1])) < 0.5, bottom=True)
for ref, y in (("C1", 85.5), ("C2", 99.5), ("C3", 109.5)):
    place(ref, 159.5, y, 90, bottom=True)
place("D3", 168.0, 68.0, 0, bottom=True)                          # VM TVS

# ================================================================ THROUGH-HOLE parts crossing the barrier
orient("U2", 0, 0, lambda f: my(f, [1]) > my(f, [6]) + 5 and abs(mx(f, [1]) - mx(f, [6])) < .1
       and mm(f.GetCourtyard(pcbnew.F_CrtYd).BBox().Centre().x) < 126,
       anchor=(3, 126.0, YG + 2.54))
orient("U5", 0, 0, lambda f: mx(f, [3, 4]) > mx(f, [1, 2]) + 5 and my(f, [2]) > my(f, [1]),
       anchor=(1, XG - 3.81, 79.5))

# ================================================================ TOP
# connectors (pin 1 first)
row = lambda f: mx(f, [2]) > mx(f, [1]) + 1 and abs(my(f, [2]) - my(f, [1])) < .1
col = lambda f: my(f, [2]) > my(f, [1]) + 1 and abs(mx(f, [2]) - mx(f, [1])) < .1
orient("J3", 0, 0, row, anchor=(1, 124.6, 67.6))      # SWD
orient("J5", 0, 0, row, anchor=(1, 136.6, 67.6))      # UART
orient("J2", 0, 0, row, anchor=(1, 145.6, 67.6))      # BOOT0 select
orient("J6", 0, 0, col, anchor=(1, 117.6, 94.0))      # CAN H/L/GND
orient("J4", 0, 0, col, anchor=(1, 117.6, 103.5))     # CAN termination jumper
place("SW1", 117.25, 75.75, 0)

# AMC131M03 isolated ADC (top, straddling horizontal barrier)
orient("U3", 137.0, YG, lambda f: my(f, range(11, 21)) < YG - 3 and my(f, range(1, 11)) > YG + 3)

# gate driver directly above the FETs
orient("U4", 164.5, 100.0, lambda f: mx(f, [1, 2, 3, 4]) > cx(f) + 1)

# bulk / input
place_pad("C14", 1, 162.0, 71.7, 0)
place("F1", 174.0, 69.3, 90)

# --- HV top: driver support column (left of U4) and charge-pump caps (right of U4)
place("R7", 159.8, 96.6, 90);  place("C41", 159.8, 100.2, 90); place("R24", 159.8, 103.8, 90)
place("TP12", 159.8, 107.6)
place("C31", 169.6, 94.8, 90); place("C32", 169.6, 99.8, 90);  place("C33", 169.6, 104.8, 90)
# fault LED / HV test points
place("R8", 159.5, 86.5);  place("Q1", 163.5, 86.5, 0); place("R25", 167.6, 86.5)
place("TP8", 159.5, 90.6); place("D4", 163.5, 90.6, 0); place("TP14", 167.4, 90.6)
# opto output divider
place("R30", 163.0, 80.2); place("R31", 167.0, 80.2)
place("C48", 163.0, 83.3); place("TP9", 167.2, 83.4)
# current-sense test points next to shunts
place("TP4", 162.8, 109.0); place("TP5", 166.3, 109.0)
place("TP6", 162.8, 112.6); place("TP7", 166.3, 112.6)

# bulk ceramic DC-link bank (2 x 5)
bank = ["C4", "C5", "C6", "C7", "C8", "C9", "C10", "C11", "C12", "C13"]
for i, r in enumerate(bank):
    place(r, 146.6 + 2.8 * (i % 5), 121.0 + 5.0 * (i // 5), 90)

# AMC HV side grid (below U3): 3 rows x 6 cols, 0805 vertical
amc = [["C16", "C17", "FB1", "FB2", "C18", "C19"],
       ["C20", "C21", "R1", "R2", "C25", "C44"],
       ["R3", "R5", "C26", "C45", None, None]]
for j, rr in enumerate(amc):
    for i, r in enumerate(rr):
        if r: place(r, 131.4 + 2.4 * i, 124.9 + 3.7 * j, 90)

# --- LV top
# MCU passive grid over U1: 4 rows x 6 cols vertical 0805
mcu = [["C27", "C28", "C29", "C34", "C35", "C36"],
       ["C38", "C39", "C37", "C46", "R26", "R32"],
       ["R11", "R12", "R13", "R14", "R15", "R16"],
       ["R17", "R18", "R9", "C30", "C43", None]]
for j, rr in enumerate(mcu):
    for i, r in enumerate(rr):
        if r: place(r, 128.0 + 2.4 * i, 86.6 + 4.0 * j, 90)
# encoder: decoupling + pull-ups right above the chip
place("R21", 147.6, 100.0, 90); place("C42", 150.0, 100.0, 90); place("R22", 152.4, 100.0, 90)
place("TH1", 152.4, 89.5, 90)
# AMC LV caps
place("C22", 132.5, 108.4); place("C23", 136.5, 108.4); place("C24", 140.5, 108.4)
# DRV enable chain (opto LED side) + EN LED
place("R29", 142.0, 74.0); place("Q3", 146.0, 74.0, 0); place("R27", 150.2, 74.0)
place("R10", 142.0, 78.0); place("R20", 146.0, 78.0); place("Q2", 142.6, 82.4, 0)
place("R19", 146.6, 82.4); place("D2", 146.6, 85.4, 0)
# CAN + 3V3 entry column (left)
place("TP2", 121.4, 84.6); place("TP3", 124.8, 84.6)
place("C40", 123.0, 88.6); place("R23", 123.0, 91.6)
place("F3", 123.0, 102.2); place("C15", 123.0, 105.2); place("TP1", 126.4, 102.2)

pcbnew.SaveBoard(PCB, b)
print("placed & saved")
