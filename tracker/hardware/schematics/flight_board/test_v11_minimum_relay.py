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


if __name__ == "__main__":
    unittest.main()
