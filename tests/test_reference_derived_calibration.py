import math
from calibration.public_data_campaign import h100_reference_derived


def test_h100_lp_torque_is_power_over_angular_speed():
    result = h100_reference_derived()
    by_variant = {x['variant']: x for x in result['points']}
    for x in by_variant.values():
        expected = x['power_kw'] * 1000 / (2 * math.pi * x['lp_speed_rpm'] / 60) / 1000
        assert math.isclose(x['derived_lp_shaft_end_torque_kNm'], expected, rel_tol=1e-12)
        assert 'not measured torque' in x['provenance']


def test_h100_inertias_and_component_maps_remain_unidentified():
    result = h100_reference_derived()
    assert 'HP rotor inertia' in result['not_identified']
    assert 'compressor/turbine maps' in result['not_identified']
