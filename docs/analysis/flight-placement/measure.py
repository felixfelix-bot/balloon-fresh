#!/usr/bin/python3
"""Read-only successor to PR815 annotate_keep_optional_remove.py.
Polygon unions replace bbox area; pad/track geometry gives actual-board context.
Run from repository root with /usr/bin/python3.
"""
import hashlib
import json
from pathlib import Path
import pcbnew
from shapely.geometry import Polygon
from shapely.ops import unary_union
from PIL import Image, ImageDraw, ImageFont

OUT = Path(__file__).parent
BOARD = Path('tracker/hardware/hub_board_v10.kicad_pcb')
COLORS = {'keep': '#55ca86', 'optional': '#ffc052', 'remove': '#ff6464'}

def classification(ref):
    if ref in ('U_C', 'U_E28'):
        return 'remove'
    return 'optional' if ref == 'J_PROG' else 'keep'

def polygon_set(ps):
    polys = []
    for i in range(ps.OutlineCount()):
        def ring(chain):
            return [(chain.CPoint(j).x / 1e6, chain.CPoint(j).y / 1e6) for j in range(chain.PointCount())]
        polys.append(Polygon(ring(ps.COutline(i)), [ring(ps.CHole(i, j)) for j in range(ps.HoleCount(i))]))
    return unary_union(polys)

def main():
    b = pcbnew.LoadBoard(str(BOARD))
    ps = pcbnew.SHAPE_POLY_SET()
    assert b.GetBoardPolygonOutlines(ps)
    outline = polygon_set(ps)
    rows, shapes = [], {}
    for f in b.GetFootprints():
        side = 'F' if f.GetLayer() == pcbnew.F_Cu else 'B'
        p = polygon_set(f.GetCourtyard(pcbnew.F_CrtYd if side == 'F' else pcbnew.B_CrtYd))
        ref = f.GetReference()
        shapes[ref] = p
        rows.append(dict(ref=ref, side=side, classification=classification(ref), courtyard_mm2=p.area,
                         bounds_mm=list(p.bounds) if not p.is_empty else None,
                         position_mm=[f.GetPosition().x / 1e6, f.GetPosition().y / 1e6]))
    summary = dict(board=str(BOARD), sha256=hashlib.sha256(BOARD.read_bytes()).hexdigest(),
                   outline_mm2=outline.area, outline_bounds_mm=list(outline.bounds),
                   thickness_mm=b.GetDesignSettings().GetBoardThickness()/1e6, layers=b.GetCopperLayerCount(),
                   rule_areas=sum(z.GetIsRuleArea() for z in b.Zones()), footprints=rows)
    for side in ('F','B'):
        selected = [r for r in rows if r['side']==side]
        union = unary_union([shapes[r['ref']] for r in selected]).intersection(outline)
        summary[side] = dict(count=len(selected), courtyard_union_clipped_mm2=union.area,
                             outline_minus_courtyards_mm2=outline.area-union.area,
                             missing_courtyard=[r['ref'] for r in selected if shapes[r['ref']].is_empty])
    summary['structural_socket_union_mm2'] = unary_union([shapes['J_W'+str(i)] for i in range(1,5)]).area
    summary['electrical_cell_envelopes_mm'] = {}
    for name, refs in {'storage':['C_CAP1','C_CAP2','R_BAL1','R_BAL2'],
                       'harvester':['U_HUB_CVT','D_HUB1','D_HUB2','C_BULK','C_HF'],
                       'release':['U_CUT1','U_CUT2','U_CUT3','U_CUT4'],
                       'regulator':['U7','C4','C10']}.items():
        summary['electrical_cell_envelopes_mm'][name] = dict(refs=refs,bounds=list(unary_union([shapes[r] for r in refs]).bounds))
    (OUT/'measurements.json').write_text(json.dumps(summary,indent=2)+'\n')
    im = Image.new('RGB',(1700,1210),'#10151d'); d=ImageDraw.Draw(im)
    font='/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'
    ft=ImageFont.truetype(font,24); fs=ImageFont.truetype(font,17)
    d.text((25,15),'CURRENT v10 PCB geometry / proposed minimum-flight classification (NOT an edited PCB)',font=ft,fill='white')
    d.text((25,50),'Master 839129f0 | PR819 8db04cac source-only: F33 TX + one LR2021 RX; no placement-fit claim',font=fs,fill='white')
    x0,y0,x1,y1=outline.bounds; scale=9
    for side,offset in [('F',35),('B',880)]:
        def xy(x,y): return (offset+(x-x0)*scale,135+(y-y0)*scale)
        d.text((offset,92),f'{side} side (same XY; bottom NOT mirrored): {summary[side]["count"]} footprints',font=fs,fill='white')
        d.polygon([xy(x,y) for x,y in outline.exterior.coords],outline='#aaaaaa')
        for t in b.GetTracks():
            if t.GetLayer()==(pcbnew.F_Cu if side=='F' else pcbnew.B_Cu):
                d.line([xy(t.GetStart().x/1e6,t.GetStart().y/1e6),xy(t.GetEnd().x/1e6,t.GetEnd().y/1e6)],fill='#364152',width=1)
        for f in b.GetFootprints():
            if ('F' if f.GetLayer()==0 else 'B')!=side: continue
            for pad in f.Pads():
                p=pad.GetPosition(); x,y=xy(p.x/1e6,p.y/1e6)
                d.ellipse((x-2,y-2,x+2,y+2),fill='#b0b0b0')
        for r in rows:
            if r['side']!=side: continue
            p=shapes[r['ref']]; col=COLORS[r['classification']]
            if not p.is_empty:
                for poly in ([p] if p.geom_type=='Polygon' else p.geoms):
                    d.line([xy(x,y) for x,y in poly.exterior.coords],fill=col,width=2)
            if r['ref'].startswith(('U','J','H','C_CAP')):
                x,y=xy(*r['position_mm']); d.text((x+3,y+3),r['ref'],font=fs,fill=col)
        d.text((offset,885),f'Courtyard union clipped: {summary[side]["courtyard_union_clipped_mm2"]:.1f} / {outline.area:.1f} mm2',font=fs,fill='white')
    lines=[('keep','KEEP all support, power, GPS, storage, release, wing sockets and tether holes (holes lack courtyards).'),
           ('optional','OPTIONAL J_PROG connector implementation only; programming/debug function stays.'),
           ('remove','REMOVE proposal only: U_C third radio + U_E28 legacy site; neither removed from this actual board.'),
           ('keep','v10 is NOT the PR819 99-component source variant. Missing/new source parts still require placement.'),
           ('keep','Cell envelopes in JSON are observed extents, NOT qualified keepouts. No 50 x 60 mm fit proven.'),
           ('keep','4-layer / 0.8 mm remains a candidate; support, mating, returns and stored energy remain gated.')]
    for i,(c,text) in enumerate(lines): d.text((25,950+i*36),text,font=fs,fill=COLORS[c])
    im.save(OUT/'keep-optional-remove-current.png')
    print(json.dumps({k:v for k,v in summary.items() if k!='footprints'},indent=2))

if __name__=='__main__': main()
