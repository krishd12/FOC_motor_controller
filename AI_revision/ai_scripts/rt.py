"""tiny routing helpers (tracks, vias, coupled pairs by miter offset)"""
import pcbnew, math
from pcbnew import VECTOR2I, FromMM as M
KEEP = []
class R:
    def __init__(self, b, tag):
        self.b, self.tag = b, tag
    def net(self, n):
        ni = self.b.FindNet(n); assert ni is not None and ni.GetNetCode() > 0, n; return ni
    def trk(self, net, layer, pts, w=0.2):
        ni = self.net(net)
        for (x1, y1), (x2, y2) in zip(pts, pts[1:]):
            if abs(x1 - x2) < 1e-6 and abs(y1 - y2) < 1e-6: continue
            t = pcbnew.PCB_TRACK(self.b); t.SetStart(VECTOR2I(M(x1), M(y1))); t.SetEnd(VECTOR2I(M(x2), M(y2)))
            t.SetWidth(M(w)); t.SetLayer(layer); t.SetNet(ni); t.SetLocked(True); self.b.Add(t); KEEP.append(t)
    def via(self, net, x, y, d=0.5, drill=0.25):
        v = pcbnew.PCB_VIA(self.b); v.SetPosition(VECTOR2I(M(x), M(y))); v.SetDrill(M(drill)); v.SetWidth(M(d))
        v.SetNet(self.net(net)); v.SetLocked(True); self.b.Add(v); KEEP.append(v)

def offset(pts, d):
    """offset polyline by d (positive = left of travel direction, y down screen coords) with miter joins"""
    out = []
    n = len(pts)
    def nrm(a, b):
        dx, dy = b[0] - a[0], b[1] - a[1]; L = math.hypot(dx, dy); return (dy / L, -dx / L)   # left normal (y-down)
    for i in range(n):
        if i == 0: nx, ny = nrm(pts[0], pts[1]); out.append((pts[0][0] + d * nx, pts[0][1] + d * ny)); continue
        if i == n - 1: nx, ny = nrm(pts[-2], pts[-1]); out.append((pts[-1][0] + d * nx, pts[-1][1] + d * ny)); continue
        a = nrm(pts[i - 1], pts[i]); c = nrm(pts[i], pts[i + 1])
        mx_, my_ = a[0] + c[0], a[1] + c[1]; L = math.hypot(mx_, my_); mx_, my_ = mx_ / L, my_ / L
        k = d / (mx_ * a[0] + my_ * a[1])
        out.append((pts[i][0] + k * mx_, pts[i][1] + k * my_))
    return [(round(x, 4), round(y, 4)) for x, y in out]

def clear_tag(b, nets):
    """remove previously generated locked tracks/vias of the given nets"""
    for t in list(b.GetTracks()):
        if t.GetNetname() in nets: b.Remove(t); KEEP.append(t)
