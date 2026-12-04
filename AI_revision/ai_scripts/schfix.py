import re,uuid
U=lambda: str(uuid.uuid4())
def rd(p): return open(p,encoding='utf8').read()
def wr(p,t): open(p,'w',encoding='utf8',newline='\n').write(t)
def sym_block(t,ref):
    # find (symbol ... ) top-level placed symbol containing Reference ref
    i=t.index(f'(property "Reference" "{ref}"')
    s=t.rfind('\n\t(symbol\n',0,i)+1
    if s==0 or t.rfind('\n  (symbol (lib_id',0,i)>s: s=t.rfind('\n  (symbol (lib_id',0,i)+1
    # match parens
    d=0
    for k in range(s,len(t)):
        if t[k]=='(': d+=1
        elif t[k]==')':
            d-=1
            if d==0: return s,k+1
def gnd(x,y,rot,path,ref):
    vy = y+3.81 if rot==0 else y-3.81
    return f'''\t(symbol
\t\t(lib_id "power:GND")
\t\t(at {x} {y} {rot})
\t\t(unit 1)
\t\t(body_style 1)
\t\t(exclude_from_sim no)
\t\t(in_bom yes)
\t\t(on_board yes)
\t\t(in_pos_files yes)
\t\t(dnp no)
\t\t(uuid "{U()}")
\t\t(property "Reference" "{ref}"
\t\t\t(at {x} {y} 0)
\t\t\t(hide yes)
\t\t\t(effects (font (size 1.27 1.27)))
\t\t)
\t\t(property "Value" "GND"
\t\t\t(at {x} {vy} 0)
\t\t\t(effects (font (size 1.27 1.27)))
\t\t)
\t\t(property "Footprint" ""
\t\t\t(at {x} {y} 0)
\t\t\t(hide yes)
\t\t\t(effects (font (size 1.27 1.27)))
\t\t)
\t\t(property "Datasheet" ""
\t\t\t(at {x} {y} 0)
\t\t\t(hide yes)
\t\t\t(effects (font (size 1.27 1.27)))
\t\t)
\t\t(pin "1"
\t\t\t(uuid "{U()}")
\t\t)
\t\t(instances
\t\t\t(project "FOC_controller"
\t\t\t\t(path "{path}"
\t\t\t\t\t(reference "{ref}")
\t\t\t\t\t(unit 1)
\t\t\t\t)
\t\t\t)
\t\t)
\t)
'''
def wire(pts):
    xy=" ".join(f"(xy {x} {y})" for x,y in pts)
    return f'\t(wire\n\t\t(pts\n\t\t\t{xy}\n\t\t)\n\t\t(stroke\n\t\t\t(width 0)\n\t\t\t(type default)\n\t\t)\n\t\t(uuid "{U()}")\n\t)\n'
def insert_end(t,chunk):
    # before (sheet_instances or final ')'
    k=t.rfind('\n\t(sheet_instances')
    if k<0: k=t.rstrip().rfind(')')-1
    return t[:k+1]+chunk+t[k+1:]

# ---------- MCU sheet ----------
p='mcu.kicad_sch'; t=rd(p)
MP="/eb39bb60-e016-4310-b4a2-3b3ed9adc75b/ed42fbd5-8438-4f21-b426-dd63e8ded1d7"
t=t.replace('(path "/5ab39555-18cb-48e3-a92f-b088408ff65e"',f'(path "{MP}"')
# replace MCP-written #PWR0101 block with a clean one
s,e=sym_block(t,'#PWR0101'); t=t[:s]+t[e:].lstrip('\n')
# J5 -> 3 pin
s,e=sym_block(t,'J5'); b=t[s:e]
b=b.replace('(lib_id "Connector:Conn_01x02_Pin")','(lib_id "Connector:Conn_01x03_Pin")',1)
b=b.replace('(at 68.58 88.9 0)','(at 68.58 91.44 0)',1)
b=b.replace('PinHeader_1x02_P2.54mm_Vertical','PinHeader_1x03_P2.54mm_Vertical')
b=b.replace('"Header 2pos"','"Header 3pos"')
b=re.sub(r'(\(pin "2"\s*\(uuid "[^"]+"\)\s*\))', lambda m: m.group(1)+f'\n\t\t(pin "3"\n\t\t\t(uuid "{U()}")\n\t\t)',b,1)
assert '(pin "3"' in b
t=t[:s]+b+t[e:]
chunk=gnd(215.9,115.57,0,MP,'#PWR0101')+gnd(76.2,96.52,0,MP,'#PWR0102')+wire([(73.66,93.98),(76.2,93.98),(76.2,96.52)])
t=insert_end(t,chunk); wr(p,t)

# ---------- CAN sheet ----------
p='CAN_Magentic_Encoder.kicad_sch'; t=rd(p)
CP="/eb39bb60-e016-4310-b4a2-3b3ed9adc75b/3d61785a-2327-4320-be99-c1155766be3c"
L=rd("C:/Program Files/KiCad/10.0/share/kicad/symbols/Connector.kicad_sym")
i=L.index('\t(symbol "Conn_01x03_Socket"'); d=0
for k in range(i,len(L)):
    if L[k]=='(': d+=1
    elif L[k]==')':
        d-=1
        if d==0: break
ls=L[i:k+1].replace('(symbol "Conn_01x03_Socket"','(symbol "Connector:Conn_01x03_Socket"',1)
ls="\n".join("\t"+x for x in ls.split("\n"))
j=t.index('\t\t(symbol "Connector:Conn_01x02_Socket"'); t=t[:j]+ls.lstrip('\t').join(['\t\t',''])+"\n"+t[j:]
s,e=sym_block(t,'J6'); b=t[s:e]
b=b.replace('(lib_id "Connector:Conn_01x02_Socket")','(lib_id "Connector:Conn_01x03_Socket")',1)
b=b.replace('(at 33.02 88.9 180)','(at 33.02 86.36 180)',1)
b=b.replace('PinSocket_1x02_P2.54mm_Vertical','PinSocket_1x03_P2.54mm_Vertical')
b=b.replace('"Conn_01x02_Socket"','"CAN (H/L/GND)"')
b=re.sub(r'(\(pin "2"\s*\(uuid "[^"]+"\)\s*\))', lambda m: m.group(1)+f'\n\t\t(pin "3"\n\t\t\t(uuid "{U()}")\n\t\t)',b,1)
assert '(pin "3"' in b
t=t[:s]+b+t[e:]
chunk=gnd(39.37,78.74,180,CP,'#PWR0103')+wire([(38.1,83.82),(39.37,83.82),(39.37,78.74)])
t=insert_end(t,chunk); wr(p,t)

# ---------- values ----------
for p,ref,old,new in [('Motor_driver.kicad_sch','R24','100K','4.7k'),('Power.kicad_sch','C15','?C','10uF')]:
    t=rd(p); s,e=sym_block(t,ref); b=t[s:e]
    b2=re.sub(r'\(property "Value" "[^"]*"',f'(property "Value" "{new}"',b,1); assert b2!=b
    t=t[:s]+b2+t[e:]; wr(p,t)
print("done")
