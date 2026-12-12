"""Regression contract for the opt-in minimum-relay component variant."""
import importlib.util
from pathlib import Path
import unittest


spec = importlib.util.spec_from_file_location(
    "build_v11_sch", Path(__file__).with_name("build_v11_sch.py")
)
assert spec is not None and spec.loader is not None
board = importlib.util.module_from_spec(spec)
spec.loader.exec_module(board)


class MinimumRelayComponentsTest(unittest.TestCase):
    def test_default_preserves_explicit_legacy(self):
        self.assertEqual(board.v11_components(), board.v11_components(variant="legacy"))

    def test_minimum_relay_removes_only_two_radios(self):
        legacy = board.v11_components()
        legacy_refs = [component[0] for component in legacy]
        self.assertTrue({"U_C", "U_LORA1280", "U2", "U3"} <= set(legacy_refs))
        minimum = board.v11_components(variant="minimum-relay")
        minimum_refs = [component[0] for component in minimum]
        self.assertEqual(len(legacy_refs), len(set(legacy_refs)))
        self.assertEqual(len(minimum_refs), len(set(minimum_refs)))
        self.assertEqual(set(minimum_refs), set(legacy_refs) - {"U_C", "U_LORA1280"})
        self.assertEqual(minimum, [c for c in legacy if c[0] not in {"U_C", "U_LORA1280"}])

    def test_unknown_variant_is_rejected(self):
        with self.assertRaises(ValueError):
            board.v11_components(variant="unknown")


class MinimumRelayEmissionTest(unittest.TestCase):
    def test_isolated_generation_and_retained_net_parity(self):
        import hashlib
        import tempfile
        import subprocess
        import xml.etree.ElementTree as ET
        root = Path(board.HERE)
        before = {p: hashlib.sha256(p.read_bytes()).digest()
                  for p in root.rglob('*') if p.is_file() and '__pycache__' not in str(p)}
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)
            stats = board.v11_emit(variant='minimum-relay', output_dir=out)
            self.assertFalse(any(r in {'U_C', 'U_LORA1280'} for r, _, _ in stats['undrawn']))
            self.assertTrue((out / 'v11_minimum_relay.net').is_file())
            sch = out / 'v11_minimum_relay.kicad_sch'
            self.assertTrue(sch.exists())
            subprocess.run(['kicad-cli', 'sch', 'export', 'netlist', '--format',
                            'kicadxml', '-o', str(out / 'test.xml'), str(sch)], check=True)
            tree = ET.parse(out / 'test.xml')
            refs = {c.attrib['ref'] for c in tree.findall('./components/comp')}
            self.assertEqual(refs, {c[0] for c in board.v11_components('minimum-relay')})
            actual = {n.attrib['name'].lstrip('/'): {(x.attrib['ref'], x.attrib['pin'])
                      for x in n.findall('node') if not x.attrib['ref'].startswith('#')}
                      for n in tree.findall('./nets/net')}
            nets, _ = board.B.v10_read_registry(board.V11_REG)
            expected = {n.lstrip('/'): {(r, p) for r, p in nodes if r in refs}
                        for n, nodes, _ in nets}
            expected = {n: nodes for n, nodes in expected.items() if nodes}
            for n, nodes in expected.items():
                self.assertEqual(actual.get(n), nodes, n)
            self.assertFalse(set(actual) & {n.lstrip('/') for n, nodes, _ in nets
                              if nodes and all(r not in refs for r, p in nodes)})
        for p, digest in before.items():
            self.assertEqual(hashlib.sha256(p.read_bytes()).digest(), digest, str(p))


if __name__ == "__main__":
    unittest.main()
