import pcbnew,sys
b=pcbnew.LoadBoard(sys.argv[1]); mm=pcbnew.ToMM
for r in sys.argv[2].split(','):
    f=b.FindFootprintByReference(r); p=f.GetPosition()
    lay=pcbnew.B_CrtYd if f.IsFlipped() else pcbnew.F_CrtYd
    cy=f.GetCourtyard(lay).BBox()
    pb=None
    for pd in f.Pads():
        bb=pd.GetBoundingBox(); 
        if pb is None: pb=bb
        else: pb.Merge(bb)
    print(f"{r:5s} pos({mm(p.x):.2f},{mm(p.y):.2f}) rot{f.GetOrientationDegrees():.0f} crt x[{mm(cy.GetLeft()):.2f},{mm(cy.GetRight()):.2f}] y[{mm(cy.GetTop()):.2f},{mm(cy.GetBottom()):.2f}]  pads x[{mm(pb.GetLeft()):.2f},{mm(pb.GetRight()):.2f}] y[{mm(pb.GetTop()):.2f},{mm(pb.GetBottom()):.2f}]")
