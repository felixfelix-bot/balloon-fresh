"""Compute the study placements at 41.4 mm and dump them as JSON."""
import importlib.util, json, os, sys

spec = importlib.util.spec_from_file_location(
    'floor',
    os.path.join(os.path.dirname(__file__), 'hub-chip-level-floor.py'))
m = importlib.util.module_from_spec(spec)
m.draw = lambda *a, **k: None
spec.loader.exec_module(m)

W = 41.4
bf = m.best(m.FRONT + m.SMAS, W)
bb = m.best(m.BACK, W)
print(f'front_h={bf[0]:.2f}  back_h={bb[0]:.2f}  need_h={max(bf[0], bb[0]):.2f}')
print('FRONT (x, y = bottom-left of body, mm):')
for p in bf[1]:
    ref, x, y, w, h, edge, rigid, col = p
    print(f'  {ref:4s} x={x:6.2f} y={y:6.2f} w={w:5.2f} h={h:5.2f} edge={edge}')
print('BACK:')
for p in bb[1]:
    ref, x, y, w, h, edge, rigid, col = p
    print(f'  {ref:4s} x={x:6.2f} y={y:6.2f} w={w:5.2f} h={h:5.2f} edge={edge}')

out = {
    'W': W, 'H': max(bf[0], bb[0]),
    'front': [{'ref': p[0], 'x': p[1], 'y': p[2], 'w': p[3], 'h': p[4]} for p in bf[1]],
    'back':  [{'ref': p[0], 'x': p[1], 'y': p[2], 'w': p[3], 'h': p[4]} for p in bb[1]],
}
with open(os.path.join(os.path.dirname(__file__), 'hub-chip-level-placements.json'), 'w') as f:
    json.dump(out, f, indent=2)
print('wrote hub-chip-level-placements.json')
