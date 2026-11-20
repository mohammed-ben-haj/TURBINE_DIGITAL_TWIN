"""Turbine expansion and Stodola capacity with explicit design-point provenance."""
from physics.thermodynamics import FluidThermodynamics as Thermo
import math

class Turbine:
    def __init__(self, efficiency=0.89, tau_egt=3.5, performance_map=None,
                 flow_reference_mass_kg_s=32.7, flow_reference_t3_k=1400.0,
                 flow_reference_p3_pa=None, flow_reference_p4_pa=None,
                 flow_reference_source="DEMO_REFERENCE_NOT_OEM"):
        eff=float(efficiency); tau=float(tau_egt)
        if not math.isfinite(eff) or not math.isfinite(tau) or not 0<eff<=1 or tau<=0:
            raise ValueError("Invalid turbine efficiency/time constant")
        self.eff=eff; self.tau_egt=tau; self.performance_map=performance_map
        # The old hard-coded 120 kg/s reference was unrelated to the V70 32.7 kg/s demo point.
        # Require an explicit, traceable reference; the default is clearly marked as demo-only.
        p3=float(flow_reference_p3_pa if flow_reference_p3_pa is not None else 12.2*101325.0*0.96)
        p4=float(flow_reference_p4_pa if flow_reference_p4_pa is not None else 101325.0*1.03)
        mref=float(flow_reference_mass_kg_s); tref=float(flow_reference_t3_k)
        if not all(math.isfinite(v) for v in (p3,p4,mref,tref)) or p3<=p4 or p4<=0 or mref<=0 or tref<=0:
            raise ValueError("Invalid Stodola reference point")
        if not str(flow_reference_source).strip():
            raise ValueError("Stodola reference source/provenance must be non-empty")
        self.stodola_reference={"mass_flow_kg_s":mref,"t3_k":tref,"p3_pa":p3,"p4_pa":p4,"source":str(flow_reference_source).strip()}
        self.map_reference_mass_flow_kg_s=mref
        self.map_reference_t3_k=tref
        self.map_reference_p3_pa=p3
        self.stodola_k=mref*math.sqrt(tref)/(p3*math.sqrt(1.0-(p4/p3)**2))

    def swallow_capacity(self,T3,P3,P4):
        vals=(T3,P3,P4)
        if not all(math.isfinite(float(v)) for v in vals) or T3<=0 or P3<=0 or P4<=0:
            raise ValueError("Invalid Stodola state: T3, P3 and P4 must be finite and positive")
        if P3<=P4: return 0.0
        return self.stodola_k*P3/math.sqrt(T3)*math.sqrt(1.0-(P4/P3)**2)

    def compute(self,T3,pr,m_gas,degradation_factor=1.0,speed_corr_rel=1.0,flow_corr_rel=1.0,*,allow_nominal_fallback=True):
        vals=(T3,pr,m_gas,degradation_factor,speed_corr_rel,flow_corr_rel)
        if not all(math.isfinite(float(v)) for v in vals) or T3<300 or pr<1 or m_gas<0:
            raise ValueError("Invalid turbine inputs")
        if not 0.0 < float(degradation_factor) <= 1.0:
            raise ValueError("Turbine degradation factor must be in (0, 1]")
        map_fallback_reason=None
        if self.performance_map:
            try:
                eta_base=float(self.performance_map.evaluate(speed_corr_rel,pr,flow_corr_rel))
                if not math.isfinite(eta_base): raise ValueError("Non-finite map interpolation")
                map_source="OEM_OR_TEST_CSV"
            except (ValueError, FloatingPointError) as exc:
                # No map extrapolation: legacy mode can use nominal eta; qualification
                # mode rejects an out-of-hull point instead of silently continuing.
                if not allow_nominal_fallback:
                    raise ValueError(f"Measured turbine map domain failure: {exc}") from exc
                eta_base=self.eff
                map_source="FALLBACK_CONSTANT_EFFICIENCY_NO_MAP_EXTRAPOLATION"
                map_fallback_reason=str(exc)
        else:
            eta_base=self.eff
            map_source="ILLUSTRATIVE_ANALYTIC"
        eta=eta_base*float(degradation_factor)
        if not math.isfinite(eta) or not 0<eta<=1: raise ValueError("Non-physical turbine efficiency")
        if self.performance_map is None and not 0.50 <= eta <= 0.95:
            raise ValueError("Illustrative turbine efficiency outside declared validity interval")
        T4is=Thermo.temp_from_entropy_gas(T3,pr); h3=Thermo.enthalpy_gas(T3)
        h4is=Thermo.enthalpy_gas(T4is); h4=h3-eta*(h3-h4is)
        T4=Thermo.temp_from_enthalpy_gas(h4,T_guess=T3-eta*(T3-T4is))
        return {"T4":T4,"T4_is":T4is,"power_produced":m_gas*(h3-h4),"eff_actual":eta,
                "h3_J_kg":h3,"h4_J_kg":h4,
                "map_source":map_source,"map_fallback_reason":map_fallback_reason}

    def compute_cantera(self, *, mechanism="gri30.yaml", T3, P3, P4, m_gas, mass_fractions,
                        degradation_factor=1.0, speed_corr_rel=1.0, flow_corr_rel=1.0):
        """Expansion using Cantera mixture h,s at actual product composition."""
        try: import cantera as ct
        except ImportError as exc: raise ImportError("Cantera required for Cantera turbine expansion") from exc
        vals=(T3,P3,P4,m_gas,degradation_factor,speed_corr_rel,flow_corr_rel)
        if not all(math.isfinite(float(v)) for v in vals) or P3<=P4 or T3<=0 or m_gas<0:
            raise ValueError("Invalid Cantera turbine state")
        if not 0.0 < float(degradation_factor) <= 1.0:
            raise ValueError("Turbine degradation factor must be in (0, 1]")
        gas=ct.Solution(mechanism); gas.TPY=T3,P3,mass_fractions
        h3=float(gas.enthalpy_mass); s3=float(gas.entropy_mass)
        gas.SP=s3,P4; T4is=float(gas.T); h4is=float(gas.enthalpy_mass)
        map_fallback_reason=None
        if self.performance_map:
            try:
                eta_base=float(self.performance_map.evaluate(speed_corr_rel,P3/P4,flow_corr_rel))
                if not math.isfinite(eta_base): raise ValueError("Non-finite map interpolation")
                map_source="OEM_OR_TEST_CSV"
            except (ValueError, FloatingPointError) as exc:
                eta_base=self.eff
                map_source="FALLBACK_CONSTANT_EFFICIENCY_NO_MAP_EXTRAPOLATION"
                map_fallback_reason=str(exc)
        else:
            eta_base=self.eff
            map_source="CONSTANT_EFFICIENCY_ILLUSTRATIVE"
        eta=eta_base*float(degradation_factor)
        if not math.isfinite(eta) or not 0<eta<=1: raise ValueError("Non-physical Cantera turbine efficiency")
        h4=h3-eta*(h3-h4is)
        gas.HP=h4,P4; T4=float(gas.T)
        return {"T4":T4,"T4_is":T4is,"power_produced":m_gas*(h3-h4),
                "eff_actual":eta,"h3_J_kg":h3,"h4_J_kg":h4,
                "map_source":map_source,"map_fallback_reason":map_fallback_reason,
                "thermo_source":mechanism}

    def compute_egt_derivative(self,T4_gas,T4_wall): return (T4_gas-T4_wall)/self.tau_egt

    @staticmethod
    def estimate_metal_temperature(t_gas,t_coolant,effectiveness=0.55):
        vals=(float(t_gas),float(t_coolant),float(effectiveness))
        if not all(math.isfinite(v) for v in vals): raise ValueError("Non-finite metal temperature inputs")
        tg,tc,eps=vals
        if tg<=0 or tc<=0 or not 0<=eps<=1: raise ValueError("Invalid metal temperature inputs")
        return tg-eps*(tg-tc)
