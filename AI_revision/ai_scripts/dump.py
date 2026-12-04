import pcbnew,sys
b=pcbnew.LoadBoard(sys.argv[1])
bb=b.GetBoardEdgesBoundingBox()
mm=pcbnew.ToMM
print("board",mm(bb.GetX()),mm(bb.GetY()),mm(bb.GetWidth()),mm(bb.GetHeight()),"layers",b.GetCopperLayerCount())
for d in b.GetDrawings():
    if d.GetLayerName()=="Edge.Cuts": print(" edge",d.GetShapeStr(),mm(d.GetStart().x),mm(d.GetStart().y),mm(d.GetEnd().x),mm(d.GetEnd().y))
print("tracks",len(b.GetTracks()),"zones",b.GetAreaCount())
for f in sorted(b.GetFootprints(),key=lambda f:f.GetReference()):
    p=f.GetPosition(); c=f.GetCourtyard(pcbnew.F_CrtYd if not f.IsFlipped() else pcbnew.B_CrtYd)
    cb=f.GetBoundingBox(False)
    print(f"{f.GetReference():6s} {mm(p.x):7.2f} {mm(p.y):7.2f} rot{f.GetOrientationDegrees():6.1f} {'B' if f.IsFlipped() else 'F'} bbox {mm(cb.GetWidth()):5.1f}x{mm(cb.GetHeight()):5.1f} {f.GetFPIDAsString()}")
