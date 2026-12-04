import pcbnew, sys
b = pcbnew.LoadBoard(sys.argv[1]); mm = pcbnew.ToMM
for item in sys.argv[2:]:
    r, ns = item.split(":") if ":" in item else (item, None)
    f = b.FindFootprintByReference(r)
    for p in f.Pads():
        if ns and p.GetNumber() not in ns.split(","): continue
        q = p.GetPosition(); s = p.GetBoundingBox()
        print(f"{r}.{p.GetNumber():3s} ({mm(q.x):7.2f},{mm(q.y):7.2f}) bb x[{mm(s.GetLeft()):.2f},{mm(s.GetRight()):.2f}] y[{mm(s.GetTop()):.2f},{mm(s.GetBottom()):.2f}] {'B' if f.IsFlipped() else 'F'} {p.GetNetname()}")
