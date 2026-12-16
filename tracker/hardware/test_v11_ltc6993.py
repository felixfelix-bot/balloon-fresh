"""LTC6993-1 S6: Rev F pp2,10,12-14. Test the emitted design, not a prose claim."""
import build_v11_cut as C


def test_nonretriggerable_timer_and_real_programming_values():
    parts = {r: (lib, val, fp, note) for r, lib, val, fp, _, note in C.components()}
    assert parts['U_MONO'][0] == 'balloon_flight_v11:LTC6993-1'
    assert 'LVC1G123' not in str(parts.values())
    assert parts['R_SET'][1] == '336k 1%'
    assert parts['R_MDIV1'][1] == '1M 1%'
    assert parts['R_MDIV2'][1] == '523k 1%'
    assert 'DIVCODE 5' in parts['U_MONO'][3]
    assert '32768' in parts['U_MONO'][3]
    assert 'R_TW' not in parts and 'C_TW' not in parts


def test_s6_pin_table_and_positive_pulse_divider():
    rows = {(r, p): n for r, p, n, _ in C.registry_rows()}
    assert {p: n for (r, p), n in rows.items() if r == 'U_MONO'} == {
        '1': '/CUT_LATCH_OUT', '2': 'GND', '3': '/CUT_SET',
        '4': '/CUT_DIV', '5': '+3V3', '6': '/CUT_FIRE'}
    for r, ends in {'R_SET': ('/CUT_SET', 'GND'),
                    'R_MDIV1': ('+3V3', '/CUT_DIV'),
                    'R_MDIV2': ('/CUT_DIV', 'GND'),
                    'C_MONO': ('+3V3', 'GND')}.items():
        assert (rows[r, '1'], rows[r, '2']) == ends
    # Table 1: divider stays in code 5 even at opposing 1% tolerances.
    for a, b in [(1.01, .99), (.99, 1.01)]:
        ratio = 523*b/(1000*a+523*b)
        assert .34375-.015 < ratio < .34375+.015
    assert {r for r,p,n,_ in C.shared_rows() if r.startswith(('R_MDIV','R_SET','C_MONO','U_MONO'))} == {'U_MONO','R_SET','R_MDIV1','R_MDIV2','C_MONO'}
