import pcbnew,sys
b=pcbnew.LoadBoard(sys.argv[1]); mm=pcbnew.ToMM
nets=set()
for f in b.GetFootprints():
    for p in f.Pads(): nets.add(p.GetNetname())
print("nets on board:",len(nets), sorted(nets)[:8])
for r in sys.argv[2].split(','):
    f=b.FindFootprintByReference(r)
    f2=pcbnew.FOOTPRINT(f); 
    o=f.GetPosition(); ang=f.GetOrientation()
    print(r, f.GetPath().AsString(), "h=",f.GetCourtyard(pcbnew.F_CrtYd).BBox().GetHeight()/1e6 if not f.IsFlipped() else '')
    for p in f.Pads():
        # local coords
        lp=p.GetFPRelativePosition()
        print(f"   pad {p.GetNumber():3s} local ({mm(lp.x):6.2f},{mm(lp.y):6.2f}) size {mm(p.GetSize(pcbnew.F_Cu).x):.2f}x{mm(p.GetSize(pcbnew.F_Cu).y):.2f} {'THT' if p.GetAttribute()==pcbnew.PAD_ATTRIB_PTH else ''} net {p.GetNetname()}")
