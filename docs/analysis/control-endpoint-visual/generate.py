#!/usr/bin/env python3
"""Reproduce: python3 docs/analysis/control-endpoint-visual/generate.py (needs kicad-cli, rsvg-convert)."""
from pathlib import Path
import hashlib, json, re, subprocess, xml.etree.ElementTree as ET
from html import escape
OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[2]
FLIGHT = ROOT/'tracker/hardware/schematics/flight_board/v11_flight.net'
BASE = ROOT/'tracker/hardware/base_station/base_station_v2.net'
SCH = FLIGHT.with_suffix('.kicad_sch')
def parse(path):
    tokens = re.findall(r'"(?:\\.|[^"\\])*"|[()]|[^\s()]+', path.read_text())
    stack = []; root = []
    for t in tokens:
        if t == '(':
            child=[]
            (stack[-1] if stack else root).append(child); stack.append(child)
        elif t == ')': stack.pop()
        else: stack[-1].append(json.loads(t) if t.startswith('"') else t)
    assert not stack
    return root[0]
def children(x, name): return [v for v in x if isinstance(v,list) and v and v[0]==name]
def value(x, name): return children(x,name)[0][1]
def nets(path):
    return {value(n,'name'):[{v[0]:v[1] for v in node[1:]} for node in children(n,'node')] for n in children(children(parse(path),'nets')[0],'net')}
f, b = nets(FLIGHT), nets(BASE)
rows=[]
for control in ['BUSY','CS_N','IRQ','RESET_N']:
    fn='/U_C_'+control; bn='LR1_'+control
    assert len(f[fn])==1 and f[fn][0]['ref']=='U_C'
    assert len(b[bn])==2 and {n['ref'] for n in b[bn]}=={'U_LR1','U_MCU'}
    rows.append({'control':control,'flight_net':fn,'flight_nodes':f[fn],'reference_net':bn,'reference_nodes':b[bn]})
sha=lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
data={'commit':subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),'sources':{str(p.relative_to(ROOT)):sha(p) for p in (FLIGHT,BASE,SCH)},'rows':rows,'scope':'hardware unchanged; not a PCB routing view','reference_scope':'LR1 only; reference pin numbers are not a proposed flight assignment'}
(OUT/'data.json').write_text(json.dumps(data,indent=2)+'\n')
subprocess.run(['kicad-cli','sch','export','svg','-e','-o',str(OUT/'source-export')+'/',str(SCH)],check=True)
svg=ET.parse(OUT/'source-export/v11_flight.svg').getroot()
svg.set('x','32'); svg.set('y','166'); svg.set('width','660'); svg.set('height','500'); svg.set('viewBox','308 36 78 59.1')
parts=['<svg xmlns="http://www.w3.org/2000/svg" width="1500" height="1040" viewBox="0 0 1500 1040">','<rect width="1500" height="1040" fill="#fafafa"/>']
def text(x,y,s,size=21,color='#19232c'):
    parts.append(f'<text x="{x}" y="{y}" font-family="DejaVu Sans" font-size="{size}" fill="{color}">{escape(s)}</text>')
text(32,42,'Site C control endpoints — validation progress, not hardware progress',30)
text(32,78,'hardware unchanged; not a PCB routing view',24,'#a13e12')
text(32,111,'Actual v11 schematic crop + parsed netlist evidence. No PCB or 3D change is claimed.',20)
text(32,151,'Actual KiCad schematic: U_C / Site C',23)
parts.append(ET.tostring(svg,encoding='unicode'))
text(730,151,'Verified connectivity (all nodes on each net)',23)
for i,r in enumerate(rows):
    y=190+i*142
    text(730,y,r['control'],22)
    n=r['flight_nodes'][0]
    text(730,y+31,f"v11 {r['flight_net']}: {n['ref']}.{n['pin']} ({n.get('pinfunction','')})",20)
    text(730,y+59,'1 node — dangling; no controller endpoint',20,'#a13e12')
    ns=' — '.join(n['ref']+'.'+n['pin'] for n in r['reference_nodes'])
    text(730,y+88,f"Reference {r['reference_net']}: {ns}",19,'#16633e')
    text(730,y+113,'2 nodes — connected in netlist, not proof of routing',18,'#16633e')
text(32,700,'Source schematic has overlapping annotations;',19)
text(32,730,'unchanged here. Read the verified endpoint key at right.',19)
text(32,790,'Reference: base_station_v2.net, LR1 only. Its pin numbers are NOT proposed flight assignments.',20)
text(32,822,'Remaining blocker: all four U_C controls lack a second endpoint in the checked-in v11 netlist.',20)
text(32,854,'Snapshot HEAD: '+data['commit'],18)
y=887
for p,h in data['sources'].items():
    text(32,y,Path(p).name+' SHA256: '+h,16); y+=28
text(32,994,'Reproduce: python3 docs/analysis/control-endpoint-visual/generate.py | Full paths and nodes: data.json',17)
parts.append('</svg>')
(OUT/'control-endpoints.svg').write_text('\n'.join(parts))
subprocess.run(['rsvg-convert',str(OUT/'control-endpoints.svg'),'-o',str(OUT/'control-endpoints.png')],check=True)
print(json.dumps({'artifact':str(OUT/'control-endpoints.png'),'verified_controls':len(rows),'source_sha256':data['sources']},indent=2))
