#!/usr/bin/env python3
"""Deterministic, illustrative 3D station scene; no dimensions are engineering claims.

Run from any directory: python3 docs/visuals/render_scene.py
The companion topology, not this perspective illustration, owns wiring detail.
"""
from pathlib import Path
import hashlib
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
from mpl_toolkits.mplot3d import proj3d
from mpl_toolkits.mplot3d.art3d import Poly3DCollection
from matplotlib.patches import FancyBboxPatch

OUT = Path(__file__).resolve().parents[2] / 'figures' / 'station-concept.png'
BG, INK, MUTED = '#101d30', '#edf4fa', '#a8bbce'
fig = plt.figure(figsize=(16, 10), dpi=160, facecolor=BG)
texts = []
def label(x, y, s, size=11, color=INK, **kw):
    t = fig.text(x, y, s, fontsize=size, color=color, fontfamily='DejaVu Sans', **kw)
    texts.append(t)
    return t

# Explicit painter order keeps open enclosure contents above its floor/walls.
ax = fig.add_axes([.015, .105, .69, .79], projection='3d', facecolor=BG,
                  computed_zorder=False)
ax.set_proj_type('persp', focal_length=1.1)
ax.view_init(elev=23, azim=-62)
ax.set(xlim=(-5.6, 5.6), ylim=(-3.6, 4), zlim=(0, 7.7))
ax.set_box_aspect((11.2, 7.6, 7.7))
ax.set_axis_off()

def box(a, origin, size, color, edge=None, alpha=1):
    x,y,z = origin; w,d,h = size
    v = np.array([[x,y,z],[x+w,y,z],[x+w,y+d,z],[x,y+d,z],
                  [x,y,z+h],[x+w,y,z+h],[x+w,y+d,z+h],[x,y+d,z+h]])
    faces = [v[i] for i in ([0,1,2,3],[0,1,5,4],[1,2,6,5],[2,3,7,6],[3,0,4,7],[4,5,6,7])]
    p = Poly3DCollection(faces, facecolors=color, edgecolors=edge or color,
                         linewidths=.5, shade=True, alpha=alpha)
    a.add_collection3d(p)
    # Use the farthest face for collection depth so shallow open-case walls/base
    # cannot paint over the smaller modules sitting above them.
    p.set_zsort('max')

def tube(a, start, end, radius, color, n=18):
    p, q = np.array(start, float), np.array(end, float)
    d = q-p; d /= np.linalg.norm(d)
    u = np.cross(d, [0,0,1] if abs(d[2]) < .9 else [0,1,0]); u /= np.linalg.norm(u)
    v = np.cross(d,u)
    theta = np.linspace(0,2*np.pi,n)
    ring = radius*(np.cos(theta)[:,None]*u + np.sin(theta)[:,None]*v)
    xyz = np.stack((p+ring,q+ring))
    a.plot_surface(xyz[:,:,0],xyz[:,:,1],xyz[:,:,2],color=color,shade=True,linewidth=0)

def ellipsoid(a, center, radii, color):
    u,v = np.meshgrid(np.linspace(0,2*np.pi,48),np.linspace(0,np.pi,30))
    a.plot_surface(center[0]+radii[0]*np.cos(u)*np.sin(v),
                   center[1]+radii[1]*np.sin(u)*np.sin(v),
                   center[2]+radii[2]*np.cos(v), color=color, shade=True, linewidth=0)

# An open ground grid avoids mplot3d's whole-collection depth sorting artifact:
# a large solid floor can incorrectly paint over smaller equipment collections.
for x in np.arange(-5,5.1,1):
    ax.plot([x,x],[-3.1,3.6],[.005,.005],color='#4b6276',lw=.45,alpha=.5)
for y in np.arange(-3,3.6,1):
    ax.plot([-5.25,5.25],[y,y],[.005,.005],color='#4b6276',lw=.45,alpha=.5)

# Fixed receive dish: shaded paraboloid tilted skyward, with rim and LNB support.
c = np.array([-3.6,1.05,2.4]); normal=np.array([0,-.8,.6])
u=np.array([1.,0,0]); v=np.cross(normal,u)
r,t=np.meshgrid(np.linspace(0,1.55,36),np.linspace(0,2*np.pi,90))
xyz=c+ r[:,:,None]*np.cos(t)[:,:,None]*u + r[:,:,None]*np.sin(t)[:,:,None]*v + (.24*r*r)[:,:,None]*normal
ax.plot_surface(xyz[:,:,0],xyz[:,:,1],xyz[:,:,2],color='#d9e3eb',shade=True,linewidth=0)
th=np.linspace(0,2*np.pi,100)
rim=c+1.55*np.cos(th)[:,None]*u+1.55*np.sin(th)[:,None]*v+.24*1.55**2*normal
ax.plot(*rim.T,color='#f3f8fc',lw=2)
box(ax,(-4.3,.65,0),(1.4,1,.16),'#8395a5')
tube(ax,(-3.6,1.15,.12),c,.1,'#9babb9')
lnb=c+1.42*normal
for side in [-1,1]:
    start=c+side*1.3*u+.24*1.3**2*normal
    tube(ax,start,lnb,.035,'#748ca1')
tube(ax,lnb-.12*normal,lnb+.25*normal,.16,'#e5af60')

# Open enclosure. Front and side walls are deliberately low for a cutaway view.
box(ax,(-1.65,-2.35,.10),(2.8,1.85,.16),'#a2b3bf')
box(ax,(-1.65,-.65,.26),(2.8,.15,.65),'#8095a6')
box(ax,(-1.65,-2.35,.26),(.12,1.85,.35),'#b2c2cd')
box(ax,(1.03,-2.35,.26),(.12,1.85,.35),'#9aacba')
box(ax,(-1.65,-2.35,.26),(2.8,.12,.19),'#c4d2dc')
# Raised rear lid, host, SDR, and DC injector as separate solid modules.
box(ax,(-1.65,-.48,.26),(2.8,.10,1.35),'#738b9e')
box(ax,(-1.40,-1.85,.27),(1.2,.95,.30),'#5cb6b0')
for x in np.linspace(-1.28,-.35,7):
    box(ax,(x,-1.73,.57),(.045,.65,.06),'#9cddd3')
# SDR raised in an exploded view above its seat so the enclosure and badge 02
# cannot hide it; the stem marks the intended mounting position.
box(ax,(.04,-1.95,1.42),(.8,.43,.27),'#b6c8d6')
box(ax,(.12,-1.88,1.69),(.64,.29,.06),'#cfdde8')
tube(ax,(.44,-1.735,.30),(.44,-1.735,1.42),.022,'#f1cd83')
box(ax,(.19,-1.26,.27),(.58,.42,.33),'#d7a455')
for x,y in [(.15,-1.97),(.65,-1.97),(.3,-1.29)]:
    tube(ax,(x,y,.42),(x,y-.13,.42),.045,'#f1cd83')

# Independent router on the ground, with two upright antennas.
box(ax,(-3.8,-2.45,.12),(1.35,.8,.25),'#e1e9ed')
for x in [-3.65,-2.65]:
    tube(ax,(x,-1.83,.3),(x,-1.76,1.1),.033,'#c7d6df')
for x in np.linspace(-3.65,-3.1,4):
    ellipsoid(ax,(x,-2.46,.27),(.025,.018,.025),'#5de3bf')

# Moving terrestrial balloon tracker: tripod, az/el head, Yagi and separate radio.
base=np.array([3.,.0,.22]); pivot=np.array([3.,0,2.55])
for end in [(2.05,-.8,.05),(4,-.7,.05),(3,1,.05)]:
    tube(ax,base+[0,0,.7],end,.055,'#a4b7c8')
tube(ax,base,pivot,.075,'#becbd5')
box(ax,(2.75,-.24,2.3),(.5,.48,.48),'#e1ac58')
direction=np.array([.18,.85,.5]); direction/=np.linalg.norm(direction)
across=np.array([1.,-.18/.85,0]); across/=np.linalg.norm(across)
start=pivot-.7*direction; end=pivot+1.8*direction
tube(ax,start,end,.045,'#d7e2eb')
for f,length in zip(np.linspace(0,1,7),np.linspace(1.35,.68,7)):
    p=start+f*(end-start)
    tube(ax,p-.5*length*across,p+.5*length*across,.028,'#e7edf1')
box(ax,(3.65,-1.55,.08),(1.0,.7,.4),'#5f91b2')
for x in np.linspace(3.75,4.4,6):
    box(ax,(x,-1.42,.48),(.035,.43,.035),'#9cc1d8')

# Developmental balloon payloads with small, unpatterned wire antennas.
for center,radii,color in [((.8,2.2,6.45),(.63,.63,.85),'#f1c276'),
                           ((2.65,2.8,6.9),(.46,.46,.64),'#8ed2cf')]:
    ellipsoid(ax,center,radii,color)
    x,y,z=center; bottom=z-radii[2]
    tube(ax,(x,y,bottom),(x,y,bottom-.55),.012,'#d5e0e9')
    box(ax,(x-.11,y-.09,bottom-.72),(.22,.18,.17),'#dfdfc5')
    ax.plot([x,x+.035,x+.01],[y,y,y],[bottom-.72,bottom-.94,bottom-1.10],color='#e4edf4',lw=1)

# Distant GEO satellite in a genuinely separate perspective inset.
fig.add_artist(FancyBboxPatch((.725,.66),.25,.215,boxstyle='round,pad=0.008',
                             transform=fig.transFigure,facecolor='#1b2c43',edgecolor='#425a72',zorder=0))
sat=fig.add_axes([.735,.675,.23,.17],projection='3d',facecolor='#1b2c43')
sat.view_init(22,-55); sat.set_proj_type('persp'); sat.set_axis_off()
sat.set(xlim=(-3,3),ylim=(-1.5,1.5),zlim=(-1,1.5)); sat.set_box_aspect((6,3,2.5))
box(sat,(-.45,-.4,-.4),(.9,.8,.8),'#e3bf74')
for side in [-1,1]:
    tube(sat,(side*.4,0,0),(side*2.7,0,0),.04,'#c4ccd4')
    x0=.7 if side==1 else -2.7
    box(sat,(x0,-.65,-.05),(2,1.3,.10),'#437aaf')
    for x in np.linspace(x0,x0+2,6):
        sat.plot([x,x],[-.65,.65],[.06,.06],color='#a1c4e3',lw=.5)
    sat.plot([x0,x0+2],[0,0],[.06,.06],color='#a1c4e3',lw=.5)
ellipsoid(sat,(.0,-.46,.1),(.26,.12,.26),'#e4e9ec')

label(.035,.95,'Concept render — not a photograph; not to scale; hardware unverified.',17,weight='bold')
label(.035,.912,'LOCAL RECEIVE STATION  /  DEVELOPMENTAL BALLOON TRACKING',11,color='#79d0c8',weight='bold')
label(.74,.85,'DISTANT GEO  /  SEPARATE INSET',10,weight='bold')
label(.74,.665,'QO-100 · regional footprint, not global',10,color=MUTED)
label(.735,.61,'SCENE KEY',12,color='#79d0c8',weight='bold')
entries=[('01','Fixed dish + LNB','Local QO-100 RX direction; untested.'),
         ('02','Open station enclosure','Host · SDR (exploded 02a) · DC injector.'),
         ('03','Local router','Ethernet to host; wiring omitted.'),
         ('04','Moving Yagi tracker + radio','Balloon tracking; interface pending.'),
         ('05','Developmental balloons','Small wire antennas (schematic).')]
for i,(number,title,sub) in enumerate(entries):
    y=.562-i*.086
    label(.738,y,number,12,color='#f1c276',weight='bold')
    label(.770,y,title,12,weight='bold')
    label(.770,y-.025,sub,9.5,color=MUTED)
label(.735,.087,'No always-on availability is implied.',10,color='#f1c276')
label(.035,.062,'WIRING INTENTIONALLY OMITTED  →  See companion topology for connections and DC isolation.',11,color=MUTED)
label(.035,.035,'Host independently serves the balloon controller and tracker; interfaces remain unverified. No transmit path shown.',10,color=MUTED)

# Number badges use projected object anchors, with fixed display-space offsets.
fig.canvas.draw()
for number, point, offset in [ ('01',(-3.6,1.05,3.4),(-55,18)),
                               ('02',(-.25,-1.4,.8),(0,-55)),
                               ('03',(-3.2,-2.1,.6),(-58,-20)),
                               ('04',(3,0,2.6),(65,5)),
                               ('05',(.8,2.2,6.8),(-70,35)),
                               ('02a',(.44,-1.735,1.78),(0,26))]:
    px,py,_=proj3d.proj_transform(*point,ax.get_proj())
    screen=ax.transData.transform((px,py))
    fx,fy=fig.transFigure.inverted().transform(screen+np.array(offset))
    label(fx,fy,number,11,color=BG,ha='center',va='center',weight='bold',
          bbox=dict(boxstyle='circle,pad=.32',facecolor='#f1c276',edgecolor=BG,lw=1.5))

# Measure actual renderer text extents, not estimates. Guards remain reproducible.
fig.canvas.draw()
renderer=fig.canvas.get_renderer()
bounds=fig.bbox
boxes=[(t.get_text(),t.get_window_extent(renderer).expanded(1.025,1.10)) for t in texts]
def overlap(a,b):
    return min(a.x1,b.x1)>max(a.x0,b.x0) and min(a.y1,b.y1)>max(a.y0,b.y0)
errors=[]
for i,(name,b) in enumerate(boxes):
    if b.x0<bounds.x0 or b.y0<bounds.y0 or b.x1>bounds.x1 or b.y1>bounds.y1:
        errors.append(f'OUT OF BOUNDS: {name}')
    for other,c in boxes[i+1:]:
        if overlap(b,c): errors.append(f'TEXT COLLISION: {name} / {other}')
if errors: raise AssertionError('\n'.join(errors))
OUT.parent.mkdir(parents=True,exist_ok=True)
fig.savefig(OUT,dpi=160,facecolor=BG,metadata={'Software':'matplotlib; deterministic station concept'})
assert OUT.stat().st_size>10000
print(f'PASS: {len(boxes)} text bounds; zero text/text collisions')
print(f'PNG: {OUT} ({OUT.stat().st_size} bytes)')
print(f'SHA256: {hashlib.sha256(OUT.read_bytes()).hexdigest()}')
