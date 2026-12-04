import sys,sexpdata
d=sexpdata.loads(open(sys.argv[1],encoding='utf8').read())
def S(x): return x.value() if isinstance(x,sexpdata.Symbol) else x
def find(l,k): return [e for e in l if isinstance(e,list) and e and S(e[0])==k]
def val(l,k):
    f=find(l,k); return f[0][1] if f and len(f[0])>1 else ''
comps=find(d,'components')[0]
print("== COMPONENTS")
for c in find(comps,'comp'):
    sheet=find(c,'sheetpath'); sp=val(sheet[0],'names') if sheet else ''
    print(f"{val(c,'ref'):8s} {str(val(c,'value'))[:28]:28s} {val(c,'footprint')}  [{sp}]")
print("== NETS")
for n in find(find(d,'nets')[0],'net'):
    nodes=find(n,'node')
    s=[]
    for nd in nodes:
        pf=val(nd,'pinfunction'); s.append(f"{val(nd,'ref')}.{val(nd,'pin')}"+(f"({pf})" if pf else ""))
    print(f"{val(n,'name')}: "+", ".join(s))
