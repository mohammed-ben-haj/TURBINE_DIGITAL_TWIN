import math
import pytest
from physics.cooling_bleed import CoolingBleed
from physics.compressor import Compressor
from physics.turbine import Turbine

class OutsideCompressorMap:
    def evaluate(self, n, m):
        raise ValueError('outside measured map hull')

class OutsideTurbineMap:
    def evaluate(self, n, pr, m):
        raise ValueError('outside measured map hull')

def test_compressor_map_outside_hull_uses_explicit_nominal_fallback():
    model=Compressor(pressure_ratio=12.0,efficiency=0.86,speed_nominal=9800,
                     air_flow_nominal=32.0,performance_map=OutsideCompressorMap())
    out=model.compute(T_amb=288.15,P_amb=101325,m_air_in=32.0,speed_rpm=9800)
    assert out['map_domain_status']=='FALLBACK_NOMINAL_NO_MAP_EXTRAPOLATION'
    assert out['map_fallback_reason']=='outside measured map hull'
    assert math.isfinite(out['power_consumed']) and out['pr_actual']>1

def test_turbine_map_outside_hull_uses_explicit_constant_eta_fallback():
    model=Turbine(efficiency=0.89,performance_map=OutsideTurbineMap())
    out=model.compute(T3=1400,pr=8,m_gas=32,speed_corr_rel=1,flow_corr_rel=1)
    assert out['map_source']=='FALLBACK_CONSTANT_EFFICIENCY_NO_MAP_EXTRAPOLATION'
    assert out['map_fallback_reason']=='outside measured map hull'
    assert 0<out['eff_actual']<=1 and math.isfinite(out['power_produced'])

def test_orifice_bleed_choked_and_subcritical_regimes():
    common=dict(upstream_pressure_pa=1e6,upstream_temperature_k=700,
                discharge_coefficient=0.8,area_m2=1e-4,gamma=1.33,
                specific_gas_constant=287.0)
    choked=CoolingBleed.orifice_mass_flow(downstream_pressure_pa=1e5,**common)
    sub=CoolingBleed.orifice_mass_flow(downstream_pressure_pa=8e5,**common)
    assert choked['flow_regime']=='CHOKED' and choked['mass_flow_kg_s']>0
    assert sub['flow_regime']=='SUBSONIC' and 0<sub['mass_flow_kg_s']<choked['mass_flow_kg_s']

def test_orifice_bleed_rejects_nonphysical_parameters():
    with pytest.raises(ValueError):
        CoolingBleed.orifice_mass_flow(upstream_pressure_pa=1e5,downstream_pressure_pa=2e5,
            upstream_temperature_k=700,discharge_coefficient=1.2,area_m2=1e-4)
