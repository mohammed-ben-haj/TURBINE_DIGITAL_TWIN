"""Independent ideal-gas dry-air property cross-check using NASA-7 polynomials.

Reference domain: 200-1000 K. This is a transparent reference calculation,
not an OEM gas-path validation. Mixture: 79 mol% N2 / 21 mol% O2.
"""
from __future__ import annotations
import math

R_UNIVERSAL = 8.31446261815324  # J/mol/K
MW_N2 = 28.0134e-3
MW_O2 = 31.9988e-3
X_N2, X_O2 = 0.79, 0.21
MW_AIR = X_N2 * MW_N2 + X_O2 * MW_O2
R_AIR_REF = R_UNIVERSAL / MW_AIR
# NASA-7 low-temperature coefficients (200-1000 K), conventional N2/O2 fits.
NASA7 = {
    "N2": (3.53100528, -1.23660987e-4, -5.02999433e-7, 2.43530612e-9, -1.40881235e-12, -1.04697628e3, 2.96747468),
    "O2": (3.78245636, -2.99673416e-3, 9.84730201e-6, -9.68129509e-9, 3.24372837e-12, -1.06394356e3, 3.65767573),
}

def _species_cp_h(T: float, coeffs: tuple[float, ...]) -> tuple[float, float]:
    a1,a2,a3,a4,a5,a6,_ = coeffs
    cp_R = a1 + a2*T + a3*T*T + a4*T**3 + a5*T**4
    h_RT = a1 + a2*T/2 + a3*T*T/3 + a4*T**3/4 + a5*T**4/5 + a6/T
    return cp_R*R_UNIVERSAL, h_RT*R_UNIVERSAL*T

def dry_air_reference(T: float) -> dict:
    T=float(T)
    if not math.isfinite(T) or not 200.0 <= T <= 1000.0:
        raise ValueError("NASA-7 dry-air reference is valid only from 200 to 1000 K")
    cp_n2,h_n2=_species_cp_h(T,NASA7["N2"])
    cp_o2,h_o2=_species_cp_h(T,NASA7["O2"])
    cp_molar=X_N2*cp_n2+X_O2*cp_o2
    h_molar=X_N2*h_n2+X_O2*h_o2
    return {"temperature_K":T,"cp_J_kgK":cp_molar/MW_AIR,
            "h_relative_29815_J_kg":(h_molar-_mixture_h_molar(298.15))/MW_AIR,
            "R_J_kgK":R_AIR_REF,"gamma":cp_molar/(cp_molar-R_UNIVERSAL)}

def _mixture_h_molar(T: float) -> float:
    return X_N2*_species_cp_h(T,NASA7["N2"])[1] + X_O2*_species_cp_h(T,NASA7["O2"])[1]

def compare_internal_air_model(temperatures=None) -> dict:
    from physics.thermodynamics import FluidThermodynamics
    temperatures=list(temperatures or [200,250,300,400,500,600,700,800,900,1000])
    rows=[]
    for T in temperatures:
        ref=dry_air_reference(T)
        cp_model=FluidThermodynamics.cp_air(T)
        h_model=FluidThermodynamics.enthalpy_air(T)
        cp_err=100*(cp_model-ref["cp_J_kgK"])/ref["cp_J_kgK"]
        h_den=max(abs(ref["h_relative_29815_J_kg"]),1.0)
        h_err=100*(h_model-ref["h_relative_29815_J_kg"])/h_den
        rows.append({**ref,"cp_internal_J_kgK":cp_model,"cp_error_pct":cp_err,
                     "h_internal_relative_29815_J_kg":h_model,"h_error_pct":h_err})
    return {"reference":"NASA-7 N2/O2 ideal-gas mixture, 79/21 molar",
            "domain_K":[200,1000],"n_points":len(rows),"rows":rows,
            "max_abs_cp_error_pct":max(abs(r["cp_error_pct"]) for r in rows),
            "max_abs_h_error_pct":max(abs(r["h_error_pct"]) for r in rows),
            "status":"REFERENCE_CROSSCHECK_ONLY_NOT_OEM_VALIDATION"}
