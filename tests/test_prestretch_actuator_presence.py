"""Synthetic topology controls are NOT a selected or qualified circuit."""
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
GATE = ROOT / 'scripts/check_prestretch_actuator_presence.py'
ACTUAL = ROOT / 'tracker/hardware/pressure-controller-core/core.xml'
# Independent fixture: do not import the gate's role/pin constants.
FIXTURE = '''<export><components>
<comp ref="F_PUMP"><libsource part="Fuse"/></comp>
<comp ref="K_CUTOFF"><libsource part="Relay_SPST"/></comp>
<comp ref="J_PUMP"><libsource part="Conn_01x02"/></comp>
<comp ref="Q_PUMP"><libsource part="Q_NMOS_GSD"/></comp>
<comp ref="R_PD"><libsource part="R"/></comp>
<comp ref="R_GATE"><libsource part="R"/></comp>
<comp ref="D_PUMP"><libsource part="D"/></comp>
</components><nets>
<net name="LOAD_IN"><node ref="F_PUMP" pin="1"/></net>
<net name="PUMP_FUSED"><node ref="F_PUMP" pin="2"/><node ref="K_CUTOFF" pin="3"/></net>
<net name="PUMP_SAFE"><node ref="K_CUTOFF" pin="4"/><node ref="J_PUMP" pin="1"/><node ref="D_PUMP" pin="1"/></net>
<net name="PUMP_LOW"><node ref="J_PUMP" pin="2"/><node ref="Q_PUMP" pin="3"/><node ref="D_PUMP" pin="2"/></net>
<net name="PUMP_GATE"><node ref="Q_PUMP" pin="1"/><node ref="R_PD" pin="1"/><node ref="R_GATE" pin="2"/></net>
<net name="PUMP_CMD"><node ref="R_GATE" pin="1"/></net>
<net name="SAFETY_ENABLE"><node ref="K_CUTOFF" pin="1"/></net>
<net name="GND"><node ref="K_CUTOFF" pin="2"/><node ref="Q_PUMP" pin="2"/><node ref="R_PD" pin="2"/></net>
</nets></export>'''

class PresenceTests(unittest.TestCase):
    def run_path(self, path):
        return subprocess.run([sys.executable, str(GATE), str(path)], capture_output=True, text=True)

    def run_xml(self, text):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / 'fixture.xml'
            path.write_text(text)
            return self.run_path(path)

    def test_synthetic_good_is_presence_only(self):
        p = self.run_xml(FIXTURE)
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        self.assertIn('PRESENCE_ONLY_NOT_QUALIFIED', p.stdout)

    def test_actual_core_is_blocked(self):
        p = self.run_path(ACTUAL)
        self.assertEqual(p.returncode, 1, p.stdout + p.stderr)
        self.assertIn('"present_role_count": 0', p.stdout)
        for ref in ('F_PUMP', 'K_CUTOFF', 'J_PUMP', 'Q_PUMP', 'R_PD', 'R_GATE', 'D_PUMP'):
            self.assertIn(ref + ': required actuator role absent', p.stdout)

    def test_every_pin_fault_rejected(self):
        root = ET.fromstring(FIXTURE)
        for node in root.findall('./nets/net/node'):
            original = node.get('pin')
            with self.subTest(ref=node.get('ref'), pin=original):
                node.set('pin', '99')
                p = self.run_xml(ET.tostring(root, encoding='unicode'))
                self.assertEqual(p.returncode, 1, p.stdout + p.stderr)
                node.set('pin', original)

    def test_every_missing_role_rejected(self):
        for ref in ('F_PUMP', 'K_CUTOFF', 'J_PUMP', 'Q_PUMP', 'R_PD', 'R_GATE', 'D_PUMP'):
            root = ET.fromstring(FIXTURE)
            root.find('components').remove(root.find(f'./components/comp[@ref="{ref}"]'))
            for net in root.findall('./nets/net'):
                for node in list(net):
                    if node.get('ref') == ref:
                        net.remove(node)
            with self.subTest(ref=ref):
                p = self.run_xml(ET.tostring(root, encoding='unicode'))
                self.assertEqual(p.returncode, 1, p.stdout + p.stderr)

    def test_wrong_device_and_dnp_rejected(self):
        self.assertEqual(self.run_xml(FIXTURE.replace('Q_NMOS_GSD', 'R')).returncode, 1)
        self.assertEqual(self.run_xml(FIXTURE.replace('<comp ref="Q_PUMP">', '<comp ref="Q_PUMP"><property name="dnp"/>')).returncode, 1)

    def test_duplicate_net_name_refused(self):
        duplicate = FIXTURE.replace('</nets>', '<net name="PUMP_SAFE"/></nets>')
        self.assertEqual(self.run_xml(duplicate).returncode, 2)

    def test_missing_and_malformed_refused(self):
        self.assertEqual(self.run_path('/nonexistent/actuator.xml').returncode, 2)
        for text in ('garbage', '<export/>', '<export><components/><nets/></export>',
                     FIXTURE.replace('ref="D_PUMP" pin="2"', 'ref="MISSING" pin="2"')):
            with self.subTest(text=text[:30]):
                self.assertEqual(self.run_xml(text).returncode, 2)

if __name__ == '__main__':
    unittest.main()
