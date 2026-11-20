"""
V70 Industrial Physics - Chemical Reactor Network (CRN) & Zeldovich Kinetics
Reduced-order combustion/emissions estimate; not a detailed chemical-kinetics solver
"""

import math
import numpy as np
from typing import Dict, Tuple, Optional
from dataclasses import dataclass
from physics.thermodynamics import FluidThermodynamics as Thermo

@dataclass(frozen=True)
class CombustionInput:
    p_in_bar: float               # Pression entrée chambre (bar)
    t_in_k: float                 # Température entrée air (K)
    mass_flow_fuel_kg_s: float    # Débit massique combustible (kg/s)
    mass_flow_air_kg_s: float     # Débit massique air (kg/s)
    v_wsr_m3: float = 0.045       # Volume zone primaire WSR (m3)
    v_pfr_m3: float = 0.120       # Volume zone dilution PFR (m3)
    lhv_mj_kg: float = 50.0       # Pouvoir Calorifique Inférieur (MJ/kg)

@dataclass(frozen=True)
class CRNEmissionsOutput:
    t_flame_wsr_k: float
    t_exhaust_pfr_k: float
    nox_ppm_15o2: Optional[float]
    co_ppm: float
    radicals_mole_fractions: Dict[str, float]
    eq_ratio_phi: float
    residence_time_wsr_ms: float
    nox_status: str = "UNAVAILABLE_REDUCED_MODEL_NOT_VALIDATED"

class ReducedOrderCRNEngine:
    """
    Modèle réduit WSR/PFR illustratif avec corrélations simplifiées. Il ne charge pas Cantera/GRI-3.0 et ne remplace pas un mécanisme cinétique validé.
    Zone 1: WSR (Well-Stirred Reactor) - Zone de réaction primaire à mélange parfait.
    Zone 2: PFR (Plug-Flow Reactor) - Zone de dilution et post-combustion monodimensionnelle.
    """
    def __init__(self, mechanism_name: str = "GRI-3.0"):
        self.mechanism_name = mechanism_name
        # Constantes cinétiques de Zeldovich étendue (k_i = A_i * T^b_i * exp(-E_i / RT))
        self.R_gas = 8.314462618  # J/(mol.K)

    def compute_equivalence_ratio(self, m_fuel: float, m_air: float) -> float:
        stochiometric_ratio = 0.0583  # CH4 / Air stœchiométrique (massique)
        far = m_fuel / max(m_air, 1e-6)
        return far / stochiometric_ratio

    def solve_wsr_pfr_network(self, inputs: CombustionInput) -> CRNEmissionsOutput:
        vals = (inputs.p_in_bar, inputs.t_in_k, inputs.mass_flow_fuel_kg_s,
                inputs.mass_flow_air_kg_s, inputs.v_wsr_m3, inputs.v_pfr_m3, inputs.lhv_mj_kg)
        if not all(math.isfinite(float(v)) for v in vals):
            raise ValueError("Entrée combustion non finie")
        if inputs.p_in_bar <= 0 or inputs.t_in_k <= 0 or inputs.mass_flow_fuel_kg_s < 0 or inputs.mass_flow_air_kg_s <= 0:
            raise ValueError("Conditions combustion hors domaine")
        if inputs.v_wsr_m3 <= 0 or inputs.v_pfr_m3 <= 0 or inputs.lhv_mj_kg <= 0:
            raise ValueError("Volumes et PCI doivent être positifs")
        phi = self.compute_equivalence_ratio(inputs.mass_flow_fuel_kg_s, inputs.mass_flow_air_kg_s)
        
        # Reduced-model domain: lean/stoichiometric complete-combustion estimate only.
        # Rich combustion needs species/unburned-fuel accounting and is deliberately
        # rejected rather than hidden behind an arbitrary temperature clamp.
        if phi > 1.0:
            raise ValueError("Reduced CRN is not calibrated for rich combustion (phi > 1); use Cantera with a validated mechanism.")
        # Adiabatic first-law closure with the same variable-Cp property model used
        # by the reduced cycle. Chemical energy is represented once, as LHV input.
        m_total = inputs.mass_flow_fuel_kg_s + inputs.mass_flow_air_kg_s
        h_in = (inputs.mass_flow_air_kg_s * Thermo.enthalpy_air(inputs.t_in_k)
                + inputs.mass_flow_fuel_kg_s * 0.0) / m_total
        h_target = h_in + inputs.mass_flow_fuel_kg_s * inputs.lhv_mj_kg * 1e6 / m_total
        t_wsr = Thermo.temp_from_enthalpy_gas(h_target, T_guess=inputs.t_in_k + 700.0)

        # Temps de séjour dans le WSR (ms)
        rho_wsr = (inputs.p_in_bar * 1e5) / (287.05 * t_wsr)
        m_total = inputs.mass_flow_fuel_kg_s + inputs.mass_flow_air_kg_s
        tau_wsr_s = (rho_wsr * inputs.v_wsr_m3) / max(m_total, 1e-4)
        tau_wsr_ms = tau_wsr_s * 1000.0

        # Radicaux en quasi-stationnarité (QSS) dans le WSR : O, H, OH (fractions molaires)
        # Dérivation d'équilibre dissociatif T-dépendant
        x_o = 1.2e-4 * math.exp(-(21000.0) / t_wsr) * math.sqrt(inputs.p_in_bar)
        x_oh = 3.5e-3 * math.exp(-(14000.0) / t_wsr)
        x_h = 8.0e-5 * math.exp(-(25000.0) / t_wsr)

        # NOx is deliberately not reported by this reduced model. The former
        # rate*volume*residence-time expression had inconsistent dimensions and
        # no species balance; it must not be exposed as an emissions prediction.

        # This reduced PFR has no resolved wall heat transfer or distributed
        # dilution-air injection. Do not impose an unexplained temperature drop.
        # Cooling bleed is mixed explicitly downstream by the engineering core.
        t_pfr = t_wsr
        nox_15o2 = None

        # Taux de CO (ppm) basé sur l'équilibre & trempe thermique
        co_ppm = 12.5 * math.exp(4500.0 / t_pfr) * (1.0 + 0.5 * max(0.0, phi - 0.85))

        return CRNEmissionsOutput(
            t_flame_wsr_k=round(t_wsr, 2),
            t_exhaust_pfr_k=round(t_pfr, 2),
            nox_ppm_15o2=None,
            nox_status="UNAVAILABLE_REDUCED_MODEL_NOT_VALIDATED",
            co_ppm=round(max(0.0, co_ppm), 2),
            radicals_mole_fractions={"O": x_o, "OH": x_oh, "H": x_h},
            eq_ratio_phi=round(phi, 4),
            residence_time_wsr_ms=round(tau_wsr_ms, 2)
        )


# The legacy reduced model is intentionally NOT aliased as CanteraCRNEngine.
# Import CanteraGRI30CRN from physics.combustion_cantera for real kinetics.
