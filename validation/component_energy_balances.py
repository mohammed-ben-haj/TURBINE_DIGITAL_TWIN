"""Explicit first-law balances at component control-volume boundaries.

All enthalpies are specific enthalpy in J/kg and all powers/heat rates in W.
The caller owns station definitions, fuel reference enthalpy and sign convention.
"""
from __future__ import annotations
import math

def _finite_positive(name, value, *, allow_zero=False):
    x=float(value)
    if not math.isfinite(x) or (x < 0 if allow_zero else x <= 0):
        raise ValueError(f"{name} must be finite and {'non-negative' if allow_zero else 'positive'}")
    return x

def _result(name, energy_in, energy_out, terms):
    residual=energy_in-energy_out
    scale=max(abs(energy_in),abs(energy_out),1.0)
    return {"component":name,"energy_in_w":energy_in,"energy_out_w":energy_out,
            "residual_w":residual,"relative_residual_pct":100.0*abs(residual)/scale,
            "terms_w":terms,"status":"RESIDUAL_COMPUTED_ACCEPTANCE_LIMIT_NOT_PRESET"}

def compressor_balance(*, m_air_in_kg_s, h_air_in_j_kg, m_air_out_kg_s,
                        h_air_out_j_kg, shaft_power_in_w, heat_loss_out_w=0.0):
    mi=_finite_positive("m_air_in",m_air_in_kg_s,allow_zero=True); mo=_finite_positive("m_air_out",m_air_out_kg_s,allow_zero=True)
    hi=float(h_air_in_j_kg); ho=float(h_air_out_j_kg); power=_finite_positive("shaft_power_in",shaft_power_in_w,allow_zero=True); q=_finite_positive("heat_loss_out",heat_loss_out_w,allow_zero=True)
    if not all(math.isfinite(x) for x in (hi,ho)): raise ValueError("Enthalpies must be finite")
    mass=mi-mo; energy_in=mi*hi+power; energy_out=mo*ho+q
    r=_result("compressor",energy_in,energy_out,{"air_in_enthalpy":mi*hi,"shaft_power_in":power,"air_out_enthalpy":mo*ho,"heat_loss_out":q})
    r["mass_residual_kg_s"]=mass; return r

def combustor_balance(*, m_air_kg_s, h_air_j_kg, m_fuel_kg_s,
                       h_fuel_sensible_j_kg, fuel_lhv_j_kg, m_products_kg_s,
                       h_products_j_kg, heat_loss_out_w=0.0):
    ma=_finite_positive("m_air",m_air_kg_s,allow_zero=True); mf=_finite_positive("m_fuel",m_fuel_kg_s,allow_zero=True); mp=_finite_positive("m_products",m_products_kg_s,allow_zero=True)
    ha,hf,hp=map(float,(h_air_j_kg,h_fuel_sensible_j_kg,h_products_j_kg))
    lhv=_finite_positive("fuel_lhv",fuel_lhv_j_kg,allow_zero=True); q=_finite_positive("heat_loss_out",heat_loss_out_w,allow_zero=True)
    if not all(math.isfinite(x) for x in (ha,hf,hp)): raise ValueError("Enthalpies must be finite")
    energy_in=ma*ha+mf*(hf+lhv); energy_out=mp*hp+q
    r=_result("combustor",energy_in,energy_out,{"air_enthalpy_in":ma*ha,"fuel_sensible_enthalpy_in":mf*hf,"fuel_chemical_energy_in":mf*lhv,"products_enthalpy_out":mp*hp,"heat_loss_out":q})
    r["mass_residual_kg_s"]=ma+mf-mp; return r

def turbine_balance(*, m_gas_in_kg_s, h_gas_in_j_kg, m_gas_out_kg_s,
                    h_gas_out_j_kg, shaft_power_out_w, heat_loss_out_w=0.0):
    mi=_finite_positive("m_gas_in",m_gas_in_kg_s,allow_zero=True); mo=_finite_positive("m_gas_out",m_gas_out_kg_s,allow_zero=True)
    hi,ho=map(float,(h_gas_in_j_kg,h_gas_out_j_kg)); power=_finite_positive("shaft_power_out",shaft_power_out_w,allow_zero=True); q=_finite_positive("heat_loss_out",heat_loss_out_w,allow_zero=True)
    if not all(math.isfinite(x) for x in (hi,ho)): raise ValueError("Enthalpies must be finite")
    energy_in=mi*hi; energy_out=mo*ho+power+q
    r=_result("turbine",energy_in,energy_out,{"gas_enthalpy_in":mi*hi,"gas_enthalpy_out":mo*ho,"shaft_power_out":power,"heat_loss_out":q})
    r["mass_residual_kg_s"]=mi-mo; return r
