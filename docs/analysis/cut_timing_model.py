#!/usr/bin/env python3
"""Conditional RC arithmetic, not a guaranteed SN74LVC1G123 timing model."""
import json
import math
from pathlib import Path

R_OHM = 100_000  # Candidate E24; Yageo RC0603FR-07100KL specsheet.
C_F = 2.2e-6  # Candidate E12; Samsung CL31B225KCHSNN component sheet.
K_NOMINAL = 1.0  # ESTIMATE: TI SCES586E p9 Fig5-6/p14 example, extrapolated.
R_TOL = .01  # Yageo specsheet.
R_TCR = 100e-6  # /degC; Yageo specsheet.
DELTA_T_C = 100  # ASSUMPTION: screening -40..125C, reference 25C.
C_TOL = .10  # Samsung specsheet.
C_TEMP = .15  # X7R class; not simultaneous DC bias guarantee.
ENERGY_J = 2.59  # registry computed.t_cut_note; thermal inputs TODO(unverified).
GUARANTEED_MIN_S = None  # No specified min at this R/C across V/T.
GUARANTEED_MAX_S = None  # No specified max at this R/C; retrigger extends pulse.


def width_s(r_ohm, c_f, k=K_NOMINAL):
    """t = K R C, SI units. K is a scenario input, not a guarantee."""
    if any(not math.isfinite(v) or v <= 0 for v in (r_ohm, c_f, k)):
        raise ValueError('R, C and K must be finite and positive')
    return k * r_ohm * c_f


def passive_interval_s(bias_min=1.0):
    """Conditional extrema with K=1, no ageing/leakage; bias_min is assumed."""
    if not math.isfinite(bias_min) or not 0 <= bias_min <= 1:
        raise ValueError('assumed bias retention must be in [0,1]')
    t = width_s(R_OHM, C_F)
    r_min = (1 - R_TOL) * (1 - R_TCR * DELTA_T_C)
    r_max = (1 + R_TOL) * (1 + R_TCR * DELTA_T_C)
    return (t * r_min * (1 - C_TOL) * (1 - C_TEMP) * bias_min,
            t * r_max * (1 + C_TOL) * (1 + C_TEMP))


def planning_target_s():
    """Recompute the planning target, not its stored rounded t_cut_s."""
    registry = Path(__file__).resolve().parents[2] / 'tracker/hardware/v11_cut_channels.json'
    data = json.loads(registry.read_text())
    cut = data['cut_channel']
    rw = cut['wire']['resistance_ohm']
    loop_r = rw + data['sense']['shunt']['value_ohm'] + cut['drive']['rds_on_max_ohm']
    current = cut['drive']['vscap_v'] / loop_r
    return ENERGY_J / (current**2 * rw)


if __name__ == '__main__':
    print('COMPUTED planning target = E / ((V / Rloop)^2 * Rwire) = '
          f'{planning_target_s()*1000:.5f} ms (unverified thermal inputs)')
    print(f'ESTIMATE t = K*R*C = 1*100000*2.2e-6 = {width_s(R_OHM, C_F)*1000:.3f} ms')
    print('CONDITIONAL passive factors = (1 +/- .01)*(1 +/- .01)*(1 +/- .10)*(1 +/- .15)')
    for retention in (1.0, .9, .8):  # sensitivity scenarios, NOT measured part data.
        lo, hi = passive_interval_s(retention)
        print(f'ASSUMED bias retention [{retention:.1f},1], K=1: {lo*1000:.5f} .. {hi*1000:.5f} ms')
    print('GUARANTEED full-system interval: UNKNOWN; repeated triggers allow 100% duty.')
