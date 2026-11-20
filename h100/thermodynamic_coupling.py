"""Thermodynamic-to-mechanical coupling for the H-100 dual-shaft reference.

The module converts station enthalpy changes and mass flows into HP/LP shaft
powers and torques. It is a transparent reduced-order coupling layer, not an
OEM stage model: station temperatures/flows and process-compressor power must
come from measurements, an identified component model, or explicitly tagged
estimates. The underlying HP/LP rotor equations are not modified.
"""
from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Dict, Mapping, Any

from physics.thermodynamics import FluidThermodynamics as Thermo

ALLOWED_PROVENANCE = {"MEASURED", "OEM_PUBLISHED", "DERIVED", "ESTIMATED"}
REQUIRED_PROVENANCE = {
    "air_flow_kg_s", "hp_gas_flow_kg_s", "lp_gas_flow_kg_s",
    "t1_k", "t2_k", "t3_hp_in_k", "t4_hp_out_k", "t5_lp_out_k",
    "process_compressor_power_w",
}


def _finite(name: str, value: float) -> float:
    value = float(value)
    if not math.isfinite(value):
        raise ValueError(f"{name} doit être fini")
    return value


@dataclass(frozen=True)
class H100GasPathPoint:
    """One synchronized gas-path operating point in SI units.

    T1/T2: compressor inlet/outlet; T3: HP turbine inlet; T4: HP turbine
    outlet and LP turbine inlet; T5: LP turbine outlet. Mass flows are allowed
    to differ between compressor, HP and LP sections to represent bleed/mixing.
    Process-compressor power is the shaft power absorbed at the LP coupling.
    """
    air_flow_kg_s: float
    hp_gas_flow_kg_s: float
    lp_gas_flow_kg_s: float
    t1_k: float
    t2_k: float
    t3_hp_in_k: float
    t4_hp_out_k: float
    t5_lp_out_k: float
    process_compressor_power_w: float
    provenance: Mapping[str, str]
    # Optional explicit mass streams. None means unavailable, never assumed zero.
    fuel_flow_kg_s: float | None = None
    compressor_bleed_kg_s: float | None = None
    cooling_injection_kg_s: float | None = None
    lp_extraction_kg_s: float | None = None

    def validate(self) -> None:
        for name in REQUIRED_PROVENANCE:
            status = str(self.provenance.get(name, "")).upper()
            if status not in ALLOWED_PROVENANCE:
                raise ValueError(f"Provenance absente/invalide pour {name}: {status!r}")
        for name in ("air_flow_kg_s", "hp_gas_flow_kg_s", "lp_gas_flow_kg_s",
                     "process_compressor_power_w"):
            value = _finite(name, getattr(self, name))
            if value < 0.0:
                raise ValueError(f"{name} doit être positif ou nul")
        if min(self.air_flow_kg_s, self.hp_gas_flow_kg_s, self.lp_gas_flow_kg_s) <= 0:
            raise ValueError("Les trois débits massiques doivent être strictement positifs")
        for name in ("t1_k", "t2_k"):
            t = _finite(name, getattr(self, name))
            if not 200.0 <= t <= 1400.0:
                raise ValueError(f"{name} hors domaine de la corrélation air: {t} K")
        for name in ("t3_hp_in_k", "t4_hp_out_k", "t5_lp_out_k"):
            t = _finite(name, getattr(self, name))
            if not 298.15 <= t <= 2200.0:
                raise ValueError(f"{name} hors domaine de la corrélation gaz: {t} K")
        if self.t2_k <= self.t1_k:
            raise ValueError("Le compresseur doit avoir T2 > T1 pour ce bilan de puissance")
        if self.t3_hp_in_k <= self.t4_hp_out_k:
            raise ValueError("La détente HP doit avoir T3_HP > T4_HP")
        if self.t4_hp_out_k <= self.t5_lp_out_k:
            raise ValueError("La détente LP doit avoir T4_HP > T5_LP")
        for name in ("fuel_flow_kg_s", "compressor_bleed_kg_s", "cooling_injection_kg_s", "lp_extraction_kg_s"):
            value = getattr(self, name)
            if value is not None and (not math.isfinite(float(value)) or float(value) < 0.0):
                raise ValueError(f"{name} doit être fini et positif ou nul")


class H100ThermodynamicCoupler:
    """Compute component powers then call the unchanged dual-rotor integrator."""

    @staticmethod
    def component_powers(point: H100GasPathPoint) -> Dict[str, Any]:
        point.validate()
        h1 = Thermo.enthalpy_air(point.t1_k)
        h2 = Thermo.enthalpy_air(point.t2_k)
        h3 = Thermo.enthalpy_gas(point.t3_hp_in_k)
        h4 = Thermo.enthalpy_gas(point.t4_hp_out_k)
        h5 = Thermo.enthalpy_gas(point.t5_lp_out_k)
        p_comp = point.air_flow_kg_s * (h2 - h1)
        p_hpt = point.hp_gas_flow_kg_s * (h3 - h4)
        p_lpt = point.lp_gas_flow_kg_s * (h4 - h5)
        p_proc = float(point.process_compressor_power_w)
        values = (p_comp, p_hpt, p_lpt, p_proc)
        if not all(math.isfinite(v) and v >= 0.0 for v in values):
            raise ValueError("Puissance thermodynamique non physique")
        from validation_v764.physical_audit import mass_flow_closure
        mass_inputs = {
            "air_flow_kg_s": point.air_flow_kg_s,
            "hp_gas_flow_kg_s": point.hp_gas_flow_kg_s,
            "lp_gas_flow_kg_s": point.lp_gas_flow_kg_s,
            "fuel_flow_kg_s": point.fuel_flow_kg_s,
            "compressor_bleed_kg_s": point.compressor_bleed_kg_s,
            "cooling_injection_kg_s": point.cooling_injection_kg_s,
            "lp_extraction_kg_s": point.lp_extraction_kg_s,
        }
        mass_audit = mass_flow_closure(mass_inputs)
        return {
            "compressor_power_w": p_comp,
            "hp_turbine_power_w": p_hpt,
            "lp_turbine_power_w": p_lpt,
            "process_compressor_power_w": p_proc,
            "hp_gas_path_net_power_w": p_hpt - p_comp,
            "lp_gas_path_net_power_w": p_lpt - p_proc,
            "enthalpies_j_kg": {"h1_air": h1, "h2_air": h2, "h3_hp_in_gas": h3,
                                "h4_hp_out_gas": h4, "h5_lp_out_gas": h5},
            "property_model": "FluidThermodynamics_CpT_APPROXIMATION_NOT_H100_CALIBRATED",
            "provenance": dict(point.provenance),
            "mass_flow_closure": mass_audit,
        }

    @classmethod
    def advance(cls, twin, point: H100GasPathPoint, dt_s: float, *,
                hp_loss_torque_nm: float = 0.0, lp_loss_torque_nm: float = 0.0) -> Dict[str, Any]:
        powers = cls.component_powers(point)
        omega_hp = twin.hp.speed_rad_s
        omega_lp = twin.lp.speed_rad_s
        # Power-to-torque conversion is undefined at standstill. Start-up needs
        # OEM torque/speed maps and is intentionally not fabricated here.
        if omega_hp <= 1e-6 or omega_lp <= 1e-6:
            raise ValueError("Couplage en régime tournant seulement: vitesse HP/LP non nulle requise; démarrage non modélisé")
        hp_turbine_torque = powers["hp_turbine_power_w"] / omega_hp
        hp_compressor_torque = powers["compressor_power_w"] / omega_hp
        lp_turbine_torque = powers["lp_turbine_power_w"] / omega_lp
        process_compressor_torque = powers["process_compressor_power_w"] / omega_lp
        rotor = twin.step(
            dt_s,
            hp_turbine_torque_nm=hp_turbine_torque,
            hp_compressor_torque_nm=hp_compressor_torque,
            lp_turbine_torque_nm=lp_turbine_torque,
            process_compressor_torque_nm=process_compressor_torque,
            hp_loss_torque_nm=hp_loss_torque_nm,
            lp_loss_torque_nm=lp_loss_torque_nm,
        )
        return {
            "coupling_status": "THERMODYNAMIC_STATION_POWER_TO_DUAL_SHAFT_TORQUE",
            "component_powers": powers,
            "derived_torques_nm": {
                "hp_turbine": hp_turbine_torque,
                "hp_compressor": hp_compressor_torque,
                "lp_turbine": lp_turbine_torque,
                "process_compressor": process_compressor_torque,
            },
            "rotor_step": rotor,
            "limitations": [
                "Cp(T) property correlations are generic and not H-100 calibrated.",
                "Station states and mass flows must be measured or separately identified.",
                "Process-compressor power must be measured or supplied by an identified compressor model.",
                "Cooling/bleed mixing between stations must be reflected in the supplied mass flows.",
                "No start-up model: OEM torque maps are required near zero speed.",
                "No OEM stage maps, control laws, or protection logic are solved here.",
            ],
        }
