"""Auditeur de bilans : frontière centrale, puissance disponible et stockage rotor séparés.
La fermeture globale est un contrôle de cohérence du modèle, pas une validation expérimentale.
"""
from dataclasses import dataclass,asdict
import math
from physics.thermodynamics import FluidThermodynamics as Thermo

@dataclass
class BalanceReport:
    mass_error_pct: float
    energy_error_pct: float
    compressor_energy_residual_w: float
    combustor_energy_residual_w: float
    turbine_energy_residual_w: float
    shaft_available_w: float
    shaft_demand_w: float
    electrical_available_w: float
    electrical_delivered_w: float
    electrical_shortfall_w: float
    capacity_deficit_w: float
    rotor_storage_rate_w: float
    shaft_dynamic_residual_w: float
    air_split_residual_kg_s: float
    energy_residual_w: float
    def to_dict(self): return asdict(self)

class BalanceAuditor:
    def __init__(self,eta_mech=0.99,eta_gen=0.985):
        if not all(math.isfinite(float(v)) for v in (eta_mech, eta_gen)) or not (0<eta_mech<=1 and 0<eta_gen<=1):
            raise ValueError("Rendements invalides ou non finis")
        self.eta_mech=float(eta_mech); self.eta_gen=float(eta_gen)

    def compute(self,*,T_amb,T2,T3_comb,T3_turb,T4,m_air,m_air_comb,m_bleed,m_fuel,m_gas,
                fuel_lhv,eta_comb,heat_loss_fraction,P_comp,P_turb,load_electric_w,omega,domega_dt,
                rotor_inertia_kgm2=450.0,load_requested_w=None):
        vals=[T_amb,T2,T3_comb,T3_turb,T4,m_air,m_air_comb,m_bleed,m_fuel,m_gas,fuel_lhv,
              eta_comb,heat_loss_fraction,P_comp,P_turb,load_electric_w,omega,domega_dt]
        if not all(math.isfinite(float(v)) for v in vals): raise ValueError("Valeur non finie dans bilan")
        if min(T_amb,T2,T3_comb,T3_turb,T4)<200 or min(m_air,m_air_comb,m_bleed,m_fuel,m_gas,P_comp,P_turb,load_electric_w)<0:
            raise ValueError("État physique invalide dans bilan")
        if not 0<eta_comb<=1 or not 0<=heat_loss_fraction<1: raise ValueError("Rendement/perte combustion invalide")
        air_split_residual = float(m_air) - float(m_air_comb) - float(m_bleed)
        if abs(air_split_residual) > max(1e-9, 1e-6*float(m_air)):
            raise ValueError("Bilan de répartition d'air non fermé: m_air doit égaler m_air_comb + m_bleed")
        if not math.isfinite(float(rotor_inertia_kgm2)) or rotor_inertia_kgm2 <= 0:
            raise ValueError("Inertie rotor invalide: elle doit être finie et positive")
        if omega < 0:
            raise ValueError("Vitesse angulaire négative dans bilan")
        if load_requested_w is not None and (not math.isfinite(float(load_requested_w)) or float(load_requested_w) < 0):
            raise ValueError("Charge électrique demandée invalide")
        mass_in=m_air+m_fuel
        mass_err=abs(mass_in-m_gas)/max(mass_in,1e-12)*100
        comp_expected=m_air*(Thermo.enthalpy_air(T2)-Thermo.enthalpy_air(T_amb))
        comp_res=P_comp-comp_expected
        m_hot=m_air_comb+m_fuel
        q_useful=m_fuel*fuel_lhv*eta_comb*(1-heat_loss_fraction)
        combustor_res=m_air_comb*Thermo.enthalpy_air(T2)+q_useful-m_hot*Thermo.enthalpy_gas(T3_comb)
        turbine_expected=m_gas*(Thermo.enthalpy_gas(T3_turb)-Thermo.enthalpy_gas(T4))
        turbine_res=P_turb-turbine_expected

        shaft_available=self.eta_mech*P_turb-P_comp
        shaft_demand=load_electric_w/self.eta_gen
        electrical_available=max(0.0,shaft_available)*self.eta_gen
        electrical_delivered=max(0.0,load_electric_w)
        requested=electrical_delivered if load_requested_w is None else max(0.0,float(load_requested_w))
        electrical_shortfall=max(0.0,requested-electrical_delivered)
        capacity_deficit=max(0.0,requested-electrical_available)
        # Stockage cinétique indépendant: dE/dt = J * omega * domega/dt.
        rotor_storage=float(rotor_inertia_kgm2)*omega*domega_dt
        shaft_dynamic_residual=rotor_storage-(shaft_available-shaft_demand)
        chemical=m_fuel*fuel_lhv
        combustion_loss=chemical-q_useful
        mechanical_loss=(1-self.eta_mech)*P_turb
        generator_loss=(1-self.eta_gen)*shaft_demand
        exhaust=m_gas*Thermo.enthalpy_gas(T4)
        ambient=m_air*Thermo.enthalpy_air(T_amb)
        energy_in=ambient+chemical
        energy_out=exhaust+electrical_delivered+mechanical_loss+generator_loss+combustion_loss+rotor_storage
        energy_residual = energy_in - energy_out
        energy_err=abs(energy_residual)/max(abs(energy_in),1.0)*100
        return BalanceReport(mass_err,energy_err,comp_res,combustor_res,turbine_res,shaft_available,
            shaft_demand,electrical_available,electrical_delivered,electrical_shortfall,capacity_deficit,
            rotor_storage,shaft_dynamic_residual,air_split_residual,energy_residual)
    def audit_operating_point(self, *, m_air, m_fuel, m_gas, shaft_available_w,
                              shaft_demand_w, rotor_storage_rate_w,
                              mass_tolerance_pct=0.05, shaft_tolerance_w=1.0e4):
        """Audit mass and shaft closure at every integrated model evaluation.

        This deliberately does not label a model-to-model closure as experimental
        validation. Component energy residuals require a property-consistent
        thermodynamic boundary and are reported separately by the caller.
        """
        values = (m_air, m_fuel, m_gas, shaft_available_w, shaft_demand_w,
                  rotor_storage_rate_w, mass_tolerance_pct, shaft_tolerance_w)
        if not all(math.isfinite(float(v)) for v in values):
            raise ValueError("Non-finite value in operating-point audit")
        if min(m_air, m_fuel, m_gas, shaft_demand_w) < 0:
            raise ValueError("Negative flow or shaft demand in operating-point audit")
        # Negative net shaft availability is physically possible: it indicates
        # a deficit and must be reported, not rejected as invalid input.
        if mass_tolerance_pct <= 0 or shaft_tolerance_w <= 0:
            raise ValueError("Audit tolerances must be positive")
        mass_residual = float(m_air) + float(m_fuel) - float(m_gas)
        mass_error_pct = abs(mass_residual) / max(float(m_gas), 1e-12) * 100.0
        shaft_residual = float(shaft_available_w) - float(shaft_demand_w) - float(rotor_storage_rate_w)
        mass_ok = mass_error_pct <= float(mass_tolerance_pct)
        shaft_ok = abs(shaft_residual) <= float(shaft_tolerance_w)
        return {
            "mass": {"in_kg_s": float(m_air) + float(m_fuel),
                     "out_kg_s": float(m_gas), "residual_kg_s": mass_residual,
                     "error_pct": mass_error_pct, "tolerance_pct": float(mass_tolerance_pct),
                     "status": "INTERNAL_CONSISTENCY_PASS" if mass_ok else "INTERNAL_CONSISTENCY_FAIL"},
            "shaft": {"available_w": float(shaft_available_w),
                      "demand_w": float(shaft_demand_w),
                      "rotor_storage_rate_w": float(rotor_storage_rate_w),
                      "residual_w": shaft_residual,
                      "tolerance_w": float(shaft_tolerance_w),
                      "status": "INTERNAL_CONSISTENCY_PASS" if shaft_ok else "INTERNAL_CONSISTENCY_FAIL"},
            "overall_status": "INTERNAL_CONSISTENCY_PASS" if mass_ok and shaft_ok else "INTERNAL_CONSISTENCY_FAIL",
            "scope": "NUMERICAL_PHYSICAL_BALANCE_CHECK_NOT_EXPERIMENTAL_VALIDATION"
        }
    @staticmethod
    def audit_component_energy(*, T_amb, T2, T3_comb, T3_turb, T4,
                               m_air, m_air_comb, m_fuel, m_gas, fuel_lhv_j_kg,
                               P_comp, P_turb):
        """Return component first-law residuals using the V70 reduced property set.

        Residuals are diagnostics only: no pass/fail threshold is asserted until
        the property model and component maps are calibrated against test data.
        This method must not be used for Cantera mixture states.
        """
        vals = (T_amb, T2, T3_comb, T3_turb, T4, m_air, m_air_comb,
                m_fuel, m_gas, fuel_lhv_j_kg, P_comp, P_turb)
        if not all(math.isfinite(float(v)) for v in vals):
            raise ValueError("Non-finite value in component energy audit")
        if min(T_amb, T2, T3_comb, T3_turb, T4) < 200 or min(
                m_air, m_air_comb, m_fuel, m_gas, fuel_lhv_j_kg, P_comp, P_turb) < 0:
            raise ValueError("Non-physical state in component energy audit")
        if m_air_comb > m_air + max(1e-9, 1e-6*m_air):
            raise ValueError("Combustor air flow cannot exceed compressor air flow")
        comp_expected = float(m_air) * (Thermo.enthalpy_air(T2) - Thermo.enthalpy_air(T_amb))
        comp_res = float(P_comp) - comp_expected
        m_hot = float(m_air_comb) + float(m_fuel)
        combustor_in = float(m_air_comb) * Thermo.enthalpy_air(T2) + float(m_fuel) * float(fuel_lhv_j_kg)
        combustor_out = m_hot * Thermo.enthalpy_gas(T3_comb)
        combustor_res = combustor_in - combustor_out
        turbine_expected = float(m_gas) * (Thermo.enthalpy_gas(T3_turb) - Thermo.enthalpy_gas(T4))
        turbine_res = float(P_turb) - turbine_expected
        def pct(residual, reference):
            return 100.0 * abs(residual) / max(abs(reference), 1.0)
        return {
            "property_basis": "V70_REDUCED_CP_CORRELATIONS",
            "compressor": {"expected_power_w": comp_expected, "model_power_w": float(P_comp),
                           "residual_w": comp_res, "residual_pct": pct(comp_res, comp_expected)},
            "combustor": {"inlet_enthalpy_plus_lhv_w": combustor_in,
                          "outlet_enthalpy_w": combustor_out, "residual_w": combustor_res,
                          "residual_pct": pct(combustor_res, combustor_in)},
            "turbine": {"expected_power_w": turbine_expected, "model_power_w": float(P_turb),
                        "residual_w": turbine_res, "residual_pct": pct(turbine_res, turbine_expected)},
            "numerical_closure_status": "INTERNAL_CONSISTENCY_PASS" if max(pct(comp_res,comp_expected), pct(combustor_res,combustor_in), pct(turbine_res,turbine_expected)) <= 0.1 else "INTERNAL_CONSISTENCY_FAIL",
            "status": "INTERNAL_CONSISTENCY_ONLY_NOT_EXPERIMENTAL_VALIDATION"
        }

