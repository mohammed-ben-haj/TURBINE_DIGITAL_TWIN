"""Reduced-order, dual-shaft H-100 mechanical-drive reference model.

This module solves the two mechanical rotor balances only. Turbine gas-path
power/torque, compressor maps, controls, thermal states and protection logic
are not inferred from brochure ratings; they must be supplied or identified.

Manufacturer reference values are provenance-separated by source document.
The supplied Mechanical Drive brochure supports the mechanical-drive ratings;
the HP rated speed and four-stage HP/LP split are sourced separately from the
MHI Technical Review Vol.54 No.3 (2017). Unsupported values are not fabricated.
"""
from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Any, Dict


# Public Mitsubishi Power H-100 Mechanical Drive brochure values.
# Output is specified at the gas-turbine shaft end under ISO conditions.
H100_VARIANTS: Dict[str, Dict[str, Any]] = {
    "60HZ_3600RPM": {
        "grid_frequency_hz": 60,
        "rated_hp_speed_rpm": 4580.0,
        "rated_lp_speed_rpm": 3600.0,
        "lp_speed_min_rpm": 2520.0,
        "lp_speed_max_rpm": 3780.0,
        "rated_output_kw": 107650.0,
        "thermal_efficiency_lhv_pct": 38.9,
        "heat_rate_kj_kwh": 9256.0,
        "nox_ppm_at_15pct_o2": 9.0,
    },
    "50HZ_3000RPM": {
        "grid_frequency_hz": 50,
        "rated_hp_speed_rpm": 4580.0,
        "rated_lp_speed_rpm": 3000.0,
        "lp_speed_min_rpm": 2100.0,
        "lp_speed_max_rpm": 3150.0,
        "rated_output_kw": 119900.0,
        "thermal_efficiency_lhv_pct": 38.9,
        "heat_rate_kj_kwh": 9266.0,
        "nox_ppm_at_15pct_o2": 9.0,
    },
}

H100_ARCHITECTURE: Dict[str, Any] = {
    "number_of_shafts": 2,
    "compressor_type": "axial",
    "compressor_stages": 17,
    "combustor_type": "reverse_flow",
    "combustor_cans": 10,
    "turbine_total_stages": 4,
    "hp_turbine_stages": 2,
    "lp_turbine_stages": 2,
    "hp_turbine_air_cooled_stages": [1, 2],
    "lp_turbine_air_cooled_nozzle_reference": 3,
    "gearbox": "none",
    "lp_variable_speed_fraction": [0.70, 1.05],
}

ISO_REFERENCE: Dict[str, Any] = {
    "ambient_pressure_kpa": 101.3,
    "ambient_temperature_c": 15.0,
    "relative_humidity_pct": 60.0,
    "fuel_basis": "natural gas",
    "output_basis": "gas turbine shaft end",
}


def _finite(name: str, value: float) -> float:
    value = float(value)
    if not math.isfinite(value):
        raise ValueError(f"{name} doit être fini")
    return value


def _finite_nonnegative(name: str, value: float) -> float:
    value = _finite(name, value)
    if value < 0.0:
        raise ValueError(f"{name} doit être positif ou nul")
    return value


def _finite_positive(name: str, value: float) -> float:
    value = _finite(name, value)
    if value <= 0.0:
        raise ValueError(f"{name} doit être strictement positif")
    return value


@dataclass
class RotorState:
    """Mechanical rotor state; angular speed is stored in rad/s."""
    speed_rad_s: float

    @property
    def speed_rpm(self) -> float:
        return self.speed_rad_s * 60.0 / (2.0 * math.pi)


class H100MechanicalDriveTwin:
    """Two-shaft mechanical reference model, not an OEM-calibrated twin.

    Required inertias have no defaults because the public brochure does not
    provide HP/LP rotor inertias. Torque inputs are interface values in N.m.
    The default HP initial speed is zero as an explicit stopped initial state;
    it is not an H-100 rated HP speed or a validated start-up condition.
    """

    def __init__(self, variant: str, *, hp_inertia_kg_m2: float,
                 lp_inertia_kg_m2: float, initial_hp_speed_rpm: float = 0.0,
                 initial_lp_speed_rpm: float | None = None):
        if variant not in H100_VARIANTS:
            raise ValueError(
                f"Variante inconnue: {variant}. Choix: {', '.join(H100_VARIANTS)}"
            )
        self.variant = variant
        self.spec = dict(H100_VARIANTS[variant])
        self.hp_inertia = _finite_positive("Inertie HP", hp_inertia_kg_m2)
        self.lp_inertia = _finite_positive("Inertie LP", lp_inertia_kg_m2)

        hp_rpm = _finite_nonnegative("Vitesse initiale HP", initial_hp_speed_rpm)
        lp_rpm = (self.spec["rated_lp_speed_rpm"] if initial_lp_speed_rpm is None
                  else _finite_nonnegative("Vitesse initiale LP", initial_lp_speed_rpm))
        self.hp = RotorState(hp_rpm * 2.0 * math.pi / 60.0)
        self.lp = RotorState(lp_rpm * 2.0 * math.pi / 60.0)

    @staticmethod
    def _rotor_candidate(state: RotorState, inertia: float, dt_s: float,
                         driver_torque_nm: float, load_torque_nm: float,
                         loss_torque_nm: float) -> tuple[float, Dict[str, float]]:
        """Compute a rotor step without mutation and close its energy balance.

        Torques are assumed constant over dt. If net braking torque would
        reverse the rotor, the model stops at zero speed and integrates only
        until the stopping instant. No artificial negative rotation is allowed.
        """
        dt = _finite_positive("dt_s", dt_s)
        driver = _finite_nonnegative("Couple moteur", driver_torque_nm)
        load = _finite_nonnegative("Couple de charge", load_torque_nm)
        loss = _finite_nonnegative("Couple de pertes", loss_torque_nm)
        omega0 = _finite_nonnegative("Vitesse angulaire initiale", state.speed_rad_s)
        net = driver - load - loss
        alpha = net / inertia

        if alpha < 0.0 and omega0 + alpha * dt < 0.0:
            stop_time = omega0 / (-alpha) if omega0 > 0.0 else 0.0
            active_time = min(dt, stop_time)
            omega1 = 0.0
        else:
            active_time = dt
            omega1 = omega0 + alpha * dt

        # Angular displacement over the interval during which the rotor moves.
        theta = omega0 * active_time + 0.5 * alpha * active_time**2
        theta = max(0.0, theta)
        omega_avg = theta / dt

        delta_kinetic_j = 0.5 * inertia * (omega1**2 - omega0**2)
        net_work_j = net * theta
        energy_residual_j = net_work_j - delta_kinetic_j
        scale_j = max(abs(net_work_j), abs(delta_kinetic_j), 1.0)

        result = {
            "speed_before_rpm": omega0 * 60.0 / (2.0 * math.pi),
            "speed_after_rpm": omega1 * 60.0 / (2.0 * math.pi),
            "acceleration_rad_s2": (omega1 - omega0) / dt,
            "driver_torque_nm": driver,
            "load_torque_nm": load,
            "loss_torque_nm": loss,
            "net_torque_nm": net,
            "angular_displacement_rad": theta,
            "driver_work_j": driver * theta,
            "load_work_j": load * theta,
            "loss_work_j": loss * theta,
            "net_work_j": net_work_j,
            "rotor_kinetic_energy_change_j": delta_kinetic_j,
            "energy_balance_residual_j": energy_residual_j,
            "energy_balance_relative_residual": abs(energy_residual_j) / scale_j,
            "mean_speed_rad_s": omega_avg,
            "driver_power_mean_kw": driver * omega_avg / 1000.0,
            "load_power_mean_kw": load * omega_avg / 1000.0,
            "loss_power_mean_kw": loss * omega_avg / 1000.0,
        }
        return omega1, result

    def step(self, dt_s: float, *, hp_turbine_torque_nm: float,
             hp_compressor_torque_nm: float, lp_turbine_torque_nm: float,
             process_compressor_torque_nm: float, hp_loss_torque_nm: float = 0.0,
             lp_loss_torque_nm: float = 0.0) -> Dict[str, Any]:
        """Advance both rotor states atomically using externally supplied torques."""
        # Compute both candidates before committing either state.
        hp_next, hp = self._rotor_candidate(
            self.hp, self.hp_inertia, dt_s, hp_turbine_torque_nm,
            hp_compressor_torque_nm, hp_loss_torque_nm,
        )
        lp_next, lp = self._rotor_candidate(
            self.lp, self.lp_inertia, dt_s, lp_turbine_torque_nm,
            process_compressor_torque_nm, lp_loss_torque_nm,
        )

        self.hp.speed_rad_s = hp_next
        self.lp.speed_rad_s = lp_next

        lo, hi = self.spec["lp_speed_min_rpm"], self.spec["lp_speed_max_rpm"]
        lp_rpm = self.lp.speed_rpm
        lp_status = "WITHIN_PUBLISHED_RANGE" if lo <= lp_rpm <= hi else "OUTSIDE_PUBLISHED_RANGE"
        return {
            "variant": self.variant,
            "hp_rotor": hp,
            "lp_rotor": lp,
            "lp_speed_range_status": lp_status,
            "lp_speed_range_rpm": [lo, hi],
            "hp_speed_limit_status": "NOT_ASSESSED_NO_PUBLIC_HP_LIMIT_IN_INPUT_BROCHURE",
            "gas_path_coupling": "NOT_SOLVED_EXTERNAL_TORQUES_REQUIRED",
            "qualification": "REFERENCE_MODEL_NOT_OEM_CALIBRATED",
        }

    def step_from_gas_path(self, point, dt_s: float, *,
                           hp_loss_torque_nm: float = 0.0,
                           lp_loss_torque_nm: float = 0.0) -> Dict[str, Any]:
        """Advance HP/LP rotors from station thermodynamics, without changing
        the established mechanical rotor equations.

        `point` must be an h100.thermodynamic_coupling.H100GasPathPoint with
        explicit provenance for every measured/estimated input.
        """
        from h100.thermodynamic_coupling import H100ThermodynamicCoupler
        return H100ThermodynamicCoupler.advance(
            self, point, dt_s,
            hp_loss_torque_nm=hp_loss_torque_nm,
            lp_loss_torque_nm=lp_loss_torque_nm,
        )

    def reference_point(self) -> Dict[str, Any]:
        """Return published LP rating and torque derived from P = T * omega."""
        power_w = self.spec["rated_output_kw"] * 1000.0
        omega = self.spec["rated_lp_speed_rpm"] * 2.0 * math.pi / 60.0
        return {
            "variant": self.variant,
            "rated_output_kw": self.spec["rated_output_kw"],
            "rated_lp_speed_rpm": self.spec["rated_lp_speed_rpm"],
            "lp_rated_torque_kNm_derived": power_w / omega / 1000.0,
            "thermal_efficiency_lhv_pct": self.spec["thermal_efficiency_lhv_pct"],
            "heat_rate_kj_kwh": self.spec["heat_rate_kj_kwh"],
            "nox_ppm_at_15pct_o2": self.spec["nox_ppm_at_15pct_o2"],
            "architecture": dict(H100_ARCHITECTURE),
            "iso_reference": dict(ISO_REFERENCE),
            "rating_basis": "MHI brochure ISO rating; natural gas; gas-turbine shaft-end output",
            "lp_torque_status": "DERIVED_FROM_PUBLISHED_POWER_AND_SPEED_NOT_MEASURED",
            "hp_rated_speed_rpm": self.spec["rated_hp_speed_rpm"],
            "hp_rated_speed_status": "PUBLISHED_MHI_H100_SERIES_TECHNICAL_REVIEW_2017_NOT_IN_MECHANICAL_DRIVE_LEAFLET",
            "hp_rated_speed_source": "MHI Technical Review Vol.54 No.3 (2017), H-100 series basic specifications, Table 1",
            "inertias_status": "REQUIRED_FROM_OEM_OR_MEASUREMENT",
            "maps_status": "NOT_PROVIDED",
        }
