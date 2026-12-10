# README visual sources

These are explanatory drawings, not evidence that hardware was built or tested.
The 3D scene uses perspective projection and shaded mesh surfaces. It is not a
photograph, photorealistic reconstruction, dimensioned CAD model, or a rendering
of the actual PCB layouts. Wiring is intentionally confined to the topology.

## Reproduce from repository root

Tested with Python 3.11.15, matplotlib 3.11.2, numpy (version recorded by command
below), DejaVu Sans; PNG bytes can vary across font/library versions. No network,
external model download, hardware access or random seed is needed by renderers.

```sh
python3 -m venv .venv-visuals
.venv-visuals/bin/python -m pip install matplotlib==3.11.2 numpy
.venv-visuals/bin/python docs/visuals/render_topology.py
.venv-visuals/bin/python docs/visuals/render_scene.py
.venv-visuals/bin/python docs/visuals/check_visuals.py
# Deliberately refresh hashes only after reviewing regenerated PNGs:
sha256sum figures/receive-first-topology.svg figures/receive-first-topology.png figures/station-concept.png > docs/visuals/SHA256SUMS
python3 -c 'import matplotlib,numpy; print(matplotlib.__version__,numpy.__version__)'
git diff --check
```

Outputs: `figures/receive-first-topology.svg` (searchable text), matching PNG,
and `figures/station-concept.png`. The scripts assert text bounds and pairwise
label separation and fail on missing output. `check_visuals.py` verifies hashes,
README local paths/anchors, label claims and topology source invariants.
Re-render, check that committed hashes still match, then review images before
refreshing hashes; do not make a changed image silently pass by rewriting hashes.

## Provenance / reuse / status

- Topology re-expresses the pre-existing README receive-first proposal,
  [ADR-159 amendment](../adr/159-base-station-is-a-radio-modem.md), and
  [receive-first gates](../analysis/QO100-RECEIVE-FIRST.md).
- Host/router and independent balloon radio/tracker roles are reused concepts,
  not measured assemblies. Exact host, LNB, SDR, enclosure and mechanics remain
  proposed or unspecified. The fleet MCU choice follows ADR-155, not old C3 images.
- Solid teal = proposed RF/data, amber = LNB DC leg only; dashed = pending
  interface or gated TX. DC is blocked before the SDR. The WebSDR is remote RX
  via the Internet, not proof of local reception. Future TX does not use the LNB.
- QO-100 coverage is regional, not global. Neither availability nor permission to
  transmit is guaranteed. Balloon radio is developmental.
- Scene distances are compressed; GEO is a separate inset. Balloons and antennas
  are illustrative shapes, not engineering dimensions or an antenna selection.
- [Audit and review residue](README-AUDIT.md): topology final CLEAN; the scene
  draws the SDR exploded above its seat (badge 02a) so it is no longer hidden by
  the enclosure. Phone users should tap/zoom the landscape scene. Both full PNGs
  were reviewed using vision; model ID was not exposed by the tool. SHA256SUMS
  identifies the reviewed bytes.

No new board gallery is claimed: selecting canonical current product artifacts
and rendering them with source hashes is explicitly deferred in the audit.
