"""Physical gas-turbine model orchestration (legacy V70 API retained for compatibility)."""
from dataclasses import dataclass, asdict
import math
from typing import Any, Dict

from core.numeric_validation import require_finite

from physics.combustion_crn import ReducedOrderCRNEngine, CombustionInput
from physics.combustion_cantera import CanteraGRI30CRN, CanteraCombustionInput
from physics.compressor import Compressor
from physics.turbine import Turbine
from physics.cooling_bleed import CoolingBleed
from physics.mechanical_shaft import MechanicalShaft
from physics.thermodynamics import FluidThermodynamics as Thermo
from diagnostics.monitoring import estimate_surge_margin
from diagnostics.anomaly_detection import AnomalyDetection
from validation.balances import BalanceAuditor
from physics.map_coordinates import corrected_map_coordinates

@dataclass(frozen=True)
class OperatingInputs:
    ambient_temperature_k: float = 288.15
    ambient_pressure_pa: float = 101325.0
    air_flow_kg_s: float = 32.0
    fuel_flow_kg_s: float = 0.70
    shaft_speed_rpm: float = 9800.0
    electrical_load_w: float = 5.0e6
    dt_s: float = 0.1
    fuel_lhv_mj_kg: float = 50.0
    combustor_pressure_recovery: float = 0.96
    exhaust_pressure_ratio: float = 1.03
    fuel_composition: str = "CH4:0.95, C2H6:0.03, C3H8:0.01, N2:0.01"
    oxidizer_composition: str = "O2:1.0, N2:3.76"
    wsr_volume_m3: float = 0.045
    pfr_volume_m3: float = 0.120
    pfr_cells: int = 20
    primary_air_fraction: float = 0.30
    cooling_bleed_mode: str = "fixed_fraction"
    cooling_discharge_coefficient: float | None = None
    cooling_orifice_area_m2: float | None = None
    cooling_pressure_loss_pa: float = 0.0
    cooling_gamma: float = 1.4
    cooling_specific_gas_constant: float = 287.05
    cooling_max_bleed_fraction: float = 0.45
    cooling_branches: tuple | None = None

    def validate(self):
        require_finite((v for v in asdict(self).values() if isinstance(v, (int, float))),
                       name="Operating inputs", message="Operating inputs must be finite")
        if self.ambient_temperature_k<=0 or self.ambient_pressure_pa<=0 or self.air_flow_kg_s<=0 or self.fuel_flow_kg_s<0:
            raise ValueError("Invalid ambient conditions or mass flows")
        if self.shaft_speed_rpm<=0 or self.electrical_load_w<0 or self.dt_s<=0:
            raise ValueError("Invalid shaft speed, load or time step")
        if not 0<self.combustor_pressure_recovery<=1 or self.exhaust_pressure_ratio<=0:
            raise ValueError("Invalid pressure recovery / exhaust pressure ratio")
        if self.wsr_volume_m3<=0 or self.pfr_volume_m3<=0 or not 2<=self.pfr_cells<=200 or not 0.05<=self.primary_air_fraction<=0.80:
            raise ValueError("Invalid reactor volumes or PFR cell count")
        if self.cooling_bleed_mode not in {"fixed_fraction", "orifice", "network"}:
            raise ValueError("cooling_bleed_mode must be fixed_fraction, orifice or network")
        if self.cooling_pressure_loss_pa < 0 or self.cooling_gamma <= 1 or self.cooling_specific_gas_constant <= 0:
            raise ValueError("Invalid cooling-network pressure loss or gas properties")
        if not 0 < self.cooling_max_bleed_fraction < 1:
            raise ValueError("cooling_max_bleed_fraction must be in (0,1)")
        if self.cooling_bleed_mode == "orifice":
            if self.cooling_discharge_coefficient is None or self.cooling_orifice_area_m2 is None:
                raise ValueError("orifice mode requires calibrated Cd and effective area")
            if not 0 < self.cooling_discharge_coefficient <= 1 or self.cooling_orifice_area_m2 <= 0:
                raise ValueError("Invalid cooling orifice Cd or area")
        if self.cooling_bleed_mode == "network":
            if not isinstance(self.cooling_branches,(list,tuple)) or not self.cooling_branches:
                raise ValueError("network mode requires measured cooling_branches")

class V70EngineeringModel:
    """Orchestrate component models, combustion, matching and balance audits.

    The class name is retained as a public compatibility API from the V70
    development line; the packaged software release is independently versioned
    in VERSION.txt and config/engineering.yaml. Component provenance is recorded
    in docs/ARCHITECTURE_AND_PROVENANCE.md, not encoded in this class docstring.

    ``cantera`` is the detailed-chemistry mode. ``reduced`` is a reduced-order
    fallback intended for screening and tests, not a substitute for validation.
    """
    def __init__(self, *, compressor_pressure_ratio=12.2, compressor_efficiency=0.86,
                 turbine_efficiency=0.89, bleed_ratio=0.05, shaft_inertia_kg_m2=450.0,
                 shaft_nominal_speed_rpm=9800.0, combustion_mode="cantera",
                 flow_reference_mass_kg_s=32.7, flow_reference_t3_k=1400.0,
                 flow_reference_source="V70_DEMO_DESIGN_POINT_NOT_OEM",
                 compressor_map_csv=None, turbine_map_csv=None, compressor_map_method="linear",
                 combustion_mechanism="gri30.yaml", compressor_nominal_air_flow_kg_s=32.0):
        self.combustion_mode=combustion_mode.lower()
        if self.combustion_mode=="cantera":
            self.combustor=CanteraGRI30CRN(combustion_mechanism)
        elif self.combustion_mode=="reduced":
            self.combustor=ReducedOrderCRNEngine()
        else:
            raise ValueError("combustion_mode must be 'cantera' or 'reduced'")
        from calibration.map_calibration import load_compressor_map, load_adaptive_compressor_map, load_turbine_map
        if compressor_map_method not in {"linear", "adaptive"}:
            raise ValueError("compressor_map_method must be linear or adaptive")
        map_loader = load_adaptive_compressor_map if compressor_map_method == "adaptive" else load_compressor_map
        compressor_map=map_loader(compressor_map_csv) if compressor_map_csv else None
        turbine_map=load_turbine_map(turbine_map_csv) if turbine_map_csv else None
        self.compressor=Compressor(pressure_ratio=compressor_pressure_ratio,
            efficiency=compressor_efficiency,speed_nominal=shaft_nominal_speed_rpm,
            air_flow_nominal=compressor_nominal_air_flow_kg_s,performance_map=compressor_map)
        p3ref=compressor_pressure_ratio*101325.0*0.96
        p4ref=101325.0*1.03
        self.turbine=Turbine(efficiency=turbine_efficiency,
            flow_reference_mass_kg_s=flow_reference_mass_kg_s,
            flow_reference_t3_k=flow_reference_t3_k,
            flow_reference_p3_pa=p3ref,flow_reference_p4_pa=p4ref,
            flow_reference_source=flow_reference_source,performance_map=turbine_map)
        self.bleed=CoolingBleed(bleed_ratio=bleed_ratio)
        self.shaft=MechanicalShaft(inertia=shaft_inertia_kg_m2,nominal_speed=shaft_nominal_speed_rpm)
        self.balance_auditor=BalanceAuditor(eta_mech=self.shaft.eta_mech, eta_gen=self.shaft.eta_gen)

    @classmethod
    def from_config(cls, config_path=None, *, combustion_mode=None,
                    compressor_map_csv=None, turbine_map_csv=None, compressor_map_method="linear"):
        """Construct the model from the validated YAML source of truth."""
        from core.configuration import load_configuration
        cfg=load_configuration(config_path)
        model=cls(compressor_pressure_ratio=cfg.compressor_pressure_ratio,
            compressor_efficiency=cfg.compressor_efficiency,
            turbine_efficiency=cfg.turbine_efficiency, bleed_ratio=cfg.bleed_ratio,
            shaft_inertia_kg_m2=cfg.shaft_inertia_kg_m2,
            shaft_nominal_speed_rpm=cfg.shaft_nominal_speed_rpm,
            combustion_mode=combustion_mode or cfg.combustion_mode,
            flow_reference_mass_kg_s=cfg.flow_reference_mass_kg_s,
            flow_reference_t3_k=cfg.flow_reference_t3_k,
            flow_reference_source=cfg.flow_reference_source,
            compressor_map_csv=compressor_map_csv,turbine_map_csv=turbine_map_csv,
            compressor_map_method=compressor_map_method, combustion_mechanism=cfg.combustion_mechanism,
            compressor_nominal_air_flow_kg_s=cfg.compressor_nominal_air_flow_kg_s)
        model.configuration=cfg
        return model

    def calibrate_stodola_from_csv(self, csv_path: str, *, holdout_csv_path: str | None = None) -> Dict[str,Any]:
        """Fit Stodola on training measurements only; optionally score a separate holdout.

        A fit without a separate holdout is explicitly marked unvalidated. The
        method never treats the same rows as both calibration and validation.
        """
        from calibration.fit_stodola import fit_stodola_csv
        report=fit_stodola_csv(csv_path)
        self.turbine.stodola_k=float(report["stodola_k"])
        import csv
        with open(csv_path,newline="",encoding="utf-8-sig") as f:
            rows=list(csv.DictReader(f))
        mean=lambda key: sum(float(row[key]) for row in rows)/len(rows)
        self.turbine.stodola_reference={
            "mass_flow_kg_s":mean("mass_flow_kg_s"),"t3_k":mean("t3_k"),
            "p3_pa":mean("p3_pa"),"p4_pa":mean("p4_pa"),
            "source":"SUPPLIED_MEASURED_OR_OEM_TRAINING_CSV",
            "calibration_report":report}
        if holdout_csv_path is not None:
            from calibration.holdout_validation import validate_stodola_external_holdout
            holdout=validate_stodola_external_holdout(csv_path,holdout_csv_path)
            report["external_holdout"]=holdout
            report["status"]="TRAIN_FIT_WITH_SEPARATE_HOLDOUT_METRICS_REVIEW_REQUIRED"
            self.turbine.stodola_reference["source"]="MEASURED_OR_OEM_TRAIN_PLUS_SEPARATE_HOLDOUT"
            self.turbine.stodola_reference["holdout_report"]=holdout
        else:
            report["status"]="TRAIN_FIT_ONLY_HOLDOUT_NOT_PROVIDED"
        self.turbine.stodola_reference["calibration_status"]=report["status"]
        return report

    def _evaluate(self, inputs: OperatingInputs, power_accessories_w: float=0.0) -> Dict[str,Any]:
        inputs.validate()
        comp=self.compressor.compute(T_amb=inputs.ambient_temperature_k,
            P_amb=inputs.ambient_pressure_pa,m_air_in=inputs.air_flow_kg_s,
            speed_rpm=inputs.shaft_speed_rpm)
        p3=comp["P2"]*inputs.combustor_pressure_recovery
        p4=inputs.ambient_pressure_pa*inputs.exhaust_pressure_ratio
        if p3<=p4: raise ValueError("Combustor outlet pressure must exceed exhaust pressure")
        # Lumped passage loss is deducted from compressor-discharge pressure;
        # the orifice discharges against the actual turbine-inlet gas pressure.
        cooling_upstream_pressure = comp["P2"] - inputs.cooling_pressure_loss_pa
        cooling_downstream_pressure = p3
        if inputs.cooling_bleed_mode == "network":
            for index, branch in enumerate(inputs.cooling_branches):
                p_up=float(branch.get("upstream_pressure_pa", float("nan")))
                p_down=float(branch.get("downstream_pressure_pa", float("nan")))
                if not math.isfinite(p_up+p_down) or p_up<=p_down:
                    raise ValueError(f"Cooling branch {index} has no valid forward pressure head")
                if p_up > comp["P2"]*1.01:
                    raise ValueError(f"Cooling branch {index} upstream pressure exceeds compressor discharge")
                if abs(p_down-p3)/p3*100.0 > 1.0:
                    raise ValueError(f"Cooling branch {index} downstream pressure does not match the modelled turbine-inlet mixing station P3; multi-station reinjection is not modelled")
        mass=self.bleed.compute_mass_balance(inputs.air_flow_kg_s,inputs.fuel_flow_kg_s,
            mode=inputs.cooling_bleed_mode,
            upstream_pressure_pa=cooling_upstream_pressure if inputs.cooling_bleed_mode=="orifice" else None,
            downstream_pressure_pa=cooling_downstream_pressure if inputs.cooling_bleed_mode=="orifice" else None,
            upstream_temperature_k=comp["T2"] if inputs.cooling_bleed_mode=="orifice" else None,
            discharge_coefficient=inputs.cooling_discharge_coefficient,
            area_m2=inputs.cooling_orifice_area_m2,gamma=inputs.cooling_gamma,
            specific_gas_constant=inputs.cooling_specific_gas_constant,
            branches=inputs.cooling_branches,
            max_bleed_fraction=inputs.cooling_max_bleed_fraction)
        cooling_air_temperature = mass.get("cooling_air_effective_temperature_k") or comp["T2"]

        if self.combustion_mode=="cantera":
            combustion=self.combustor.solve(CanteraCombustionInput(
                p_in_pa=p3,t_in_k=comp["T2"],mass_flow_fuel_kg_s=inputs.fuel_flow_kg_s,
                mass_flow_air_kg_s=mass["m_air_comb"],v_wsr_m3=inputs.wsr_volume_m3,
                v_pfr_m3=inputs.pfr_volume_m3,pfr_cells=inputs.pfr_cells,
                fuel=inputs.fuel_composition,oxidizer=inputs.oxidizer_composition,
                primary_air_fraction=inputs.primary_air_fraction))
            hot_mdot=mass["m_air_comb"]+inputs.fuel_flow_kg_s
            mixed=self.combustor.mix_cooling_air(hot_temperature_k=combustion.t_pfr_out_k,
                pressure_pa=p3,hot_mass_flow_kg_s=hot_mdot,
                hot_mass_fractions=combustion.species_mass_fractions,
                cooling_air_mass_flow_kg_s=mass["m_bleed"],
                cooling_air_temperature_k=cooling_air_temperature)
            t3=mixed["temperature_k"]; m_gas=mixed["mass_flow_kg_s"]
            turb=self.turbine.compute_cantera(mechanism="gri30.yaml",T3=t3,P3=p3,P4=p4,
                m_gas=m_gas,mass_fractions=mixed["mass_fractions"],
                **corrected_map_coordinates(speed_rpm=inputs.shaft_speed_rpm,
                    speed_reference_rpm=self.shaft.nominal_speed,
                    inlet_temperature_k=t3, reference_temperature_k=getattr(self.turbine,"map_reference_t3_k",self.turbine.stodola_reference.get("t3_k",1400.0)),
                    mass_flow_kg_s=m_gas, reference_mass_flow_kg_s=getattr(self.turbine,"map_reference_mass_flow_kg_s",self.turbine.stodola_reference.get("mass_flow_kg_s",32.7)),
                    inlet_pressure_pa=p3, reference_pressure_pa=getattr(self.turbine,"map_reference_p3_pa",self.turbine.stodola_reference.get("p3_pa",p3))))
            combustion_dict=combustion.to_dict()
            combustion_dict["cooling_mixing"]=mixed
            combustion_status="CANTERA_GRI30_WSR_CSTR_CASCADE_PFR"
            thermo_status="CANTERA_MIXTURE_H_S"
            chemistry_warnings=list(combustion.warnings)
        else:
            combustion=self.combustor.solve_wsr_pfr_network(CombustionInput(
                p_in_bar=p3/1e5,t_in_k=comp["T2"],mass_flow_fuel_kg_s=inputs.fuel_flow_kg_s,
                mass_flow_air_kg_s=mass["m_air_comb"],lhv_mj_kg=inputs.fuel_lhv_mj_kg,
                v_wsr_m3=inputs.wsr_volume_m3,v_pfr_m3=inputs.pfr_volume_m3))
            hot_mdot=mass["m_air_comb"]+inputs.fuel_flow_kg_s
            hhot=Thermo.enthalpy_gas(combustion.t_exhaust_pfr_k)
            hbleed=Thermo.enthalpy_air(cooling_air_temperature)
            hmix=(hot_mdot*hhot+mass["m_bleed"]*hbleed)/mass["m_gas_total"]
            t3=Thermo.temp_from_enthalpy_gas(hmix)
            m_gas=mass["m_gas_total"]
            mix_energy_in=hot_mdot*hhot+mass["m_bleed"]*hbleed
            mix_energy_out=m_gas*Thermo.enthalpy_gas(t3)
            mix_energy_residual=mix_energy_in-mix_energy_out
            turb=self.turbine.compute(T3=t3,pr=p3/p4,m_gas=m_gas,
                **corrected_map_coordinates(speed_rpm=inputs.shaft_speed_rpm,
                    speed_reference_rpm=self.shaft.nominal_speed,
                    inlet_temperature_k=t3, reference_temperature_k=getattr(self.turbine,"map_reference_t3_k",self.turbine.stodola_reference.get("t3_k",1400.0)),
                    mass_flow_kg_s=m_gas, reference_mass_flow_kg_s=getattr(self.turbine,"map_reference_mass_flow_kg_s",self.turbine.stodola_reference.get("mass_flow_kg_s",32.7)),
                    inlet_pressure_pa=p3, reference_pressure_pa=getattr(self.turbine,"map_reference_p3_pa",self.turbine.stodola_reference.get("p3_pa",p3))))
            combustion_dict=asdict(combustion)
            combustion_dict["cooling_mixing"]={"temperature_k":t3,"mass_flow_kg_s":m_gas,
                "energy_in_w":mix_energy_in,"energy_out_w":mix_energy_out,
                "energy_residual_w":mix_energy_residual,
                "method":"ENTHALPY_MIXING_USING_REDUCED_CP_MODELS"}
            combustion_status="REDUCED_ORDER_EMPIRICAL_UNCALIBRATED"
            thermo_status="V70_REDUCED_CP_CORRELATIONS"
            chemistry_warnings=["Legacy empirical combustion mode; not used for scientific emissions claims."]

        # Turbine expansion is evaluated with the same p3/p4 as the swallowing-capacity check.
        capacity=self.turbine.swallow_capacity(t3,p3,p4)
        residual=m_gas-capacity
        residual_pct=abs(residual)/max(m_gas,1e-12)*100.0
        omega=inputs.shaft_speed_rpm*2*math.pi/60
        shaft=self.shaft.torque_balance(omega=omega,power_turbine=turb["power_produced"],
            power_compressor=comp["power_consumed"],electrical_load=inputs.electrical_load_w,
            power_accessories=power_accessories_w)
        speed_next,_=self.shaft.compute_speed_next(inputs.shaft_speed_rpm,
            turb["power_produced"],comp["power_consumed"],inputs.electrical_load_w,inputs.dt_s,
            power_accessories=power_accessories_w)
        omega_next=speed_next*2*math.pi/60
        # Independent discrete kinetic-energy rate from the actual speed update.
        rotor_energy_rate_discrete=0.5*self.shaft.inertia*(omega_next**2-omega**2)/inputs.dt_s
        mass_error=abs(inputs.air_flow_kg_s+inputs.fuel_flow_kg_s-m_gas)/max(m_gas,1e-12)*100
        balance_audit=self.balance_auditor.audit_operating_point(
            m_air=inputs.air_flow_kg_s, m_fuel=inputs.fuel_flow_kg_s, m_gas=m_gas,
            shaft_available_w=shaft["shaft_available_w"],
            shaft_demand_w=shaft["shaft_demand_w"],
            rotor_storage_rate_w=rotor_energy_rate_discrete,
            mass_tolerance_pct=0.05, shaft_tolerance_w=1.0e4)
        if self.combustion_mode == "reduced":
            component_energy_audit = self.balance_auditor.audit_component_energy(
                T_amb=inputs.ambient_temperature_k, T2=comp["T2"],
                T3_comb=combustion.t_exhaust_pfr_k, T3_turb=t3, T4=turb["T4"],
                m_air=inputs.air_flow_kg_s, m_air_comb=mass["m_air_comb"],
                m_fuel=inputs.fuel_flow_kg_s, m_gas=m_gas,
                fuel_lhv_j_kg=inputs.fuel_lhv_mj_kg*1.0e6,
                P_comp=comp["power_consumed"], P_turb=turb["power_produced"])
            cooling_energy_in=(hot_mdot*Thermo.enthalpy_gas(combustion.t_exhaust_pfr_k)
                               +mass["m_bleed"]*Thermo.enthalpy_air(cooling_air_temperature))
            cooling_energy_out=m_gas*Thermo.enthalpy_gas(t3)
            cooling_residual=cooling_energy_in-cooling_energy_out
            component_energy_audit["cooling_mixing"]={
                "energy_in_w":cooling_energy_in,"energy_out_w":cooling_energy_out,
                "residual_w":cooling_residual,
                "residual_pct":100.0*abs(cooling_residual)/max(abs(cooling_energy_in),1.0),
                "method":"REDUCED_CP_ADIABATIC_ENTHALPY_MIXING"}
            component_energy_audit["numerical_closure_status"]=(
                "INTERNAL_CONSISTENCY_PASS" if max(component_energy_audit[k]["residual_pct"]
                               for k in ("compressor","combustor","turbine","cooling_mixing")) <= 0.1 else "INTERNAL_CONSISTENCY_FAIL")
        else:
            if all(k in combustion_dict for k in ("energy_in_w", "energy_out_w", "energy_residual_w", "energy_residual_pct")):
                comp_expected=inputs.air_flow_kg_s*(Thermo.enthalpy_air(comp["T2"])-Thermo.enthalpy_air(inputs.ambient_temperature_k))
                comp_res=comp["power_consumed"]-comp_expected
                turb_expected=m_gas*(float(turb["h3_J_kg"])-float(turb["h4_J_kg"]))
                turb_res=turb["power_produced"]-turb_expected
                element_errors=combustion_dict.get("element_balance_relative_error", {})
                element_tolerance=1.0e-6
                element_max_error=max(element_errors.values(), default=float("inf"))
                element_balance_status=("ELEMENTAL_BALANCE_PASS" if element_errors and element_max_error<=element_tolerance else "ELEMENTAL_BALANCE_FAIL")
                component_energy_audit={
                    "property_basis":"CANTERA_MIXTURE_H_S_FOR_COMBUSTOR_AND_TURBINE; AIR_CP_CORRELATION_FOR_COMPRESSOR",
                    "compressor":{"expected_power_w":comp_expected,"model_power_w":comp["power_consumed"],
                                  "residual_w":comp_res,"residual_pct":100.0*abs(comp_res)/max(abs(comp_expected),1.0)},
                    "combustor":{"energy_in_w":combustion_dict["energy_in_w"],"energy_out_w":combustion_dict["energy_out_w"],
                                 "residual_w":combustion_dict["energy_residual_w"],"residual_pct":combustion_dict["energy_residual_pct"],
                                 "basis":"CANTERA_ENTHALPIES_INCLUDE_FORMATION_ENTHALPY_NO_EXTRA_LHV"},
                    "cooling_mixing":{"residual_w":mixed["energy_residual_w"],
                                      "residual_pct":100.0*abs(mixed["energy_residual_w"])/max(abs(mixed["mass_flow_kg_s"]*mixed["enthalpy_j_kg"]),1.0)},
                    "turbine":{"expected_power_w":turb_expected,"model_power_w":turb["power_produced"],
                               "residual_w":turb_res,"residual_pct":100.0*abs(turb_res)/max(abs(turb_expected),1.0)},
                    "element_balance_relative_error":element_errors,
                    "element_balance_tolerance":element_tolerance,
                    "element_balance_status":element_balance_status,
                    "numerical_closure_status":("INTERNAL_CONSISTENCY_PASS" if element_balance_status=="ELEMENTAL_BALANCE_PASS" and max(
                        100.0*abs(comp_res)/max(abs(comp_expected),1.0),
                        float(combustion_dict["energy_residual_pct"]),
                        100.0*abs(mixed["energy_residual_w"])/max(abs(mixed["mass_flow_kg_s"]*mixed["enthalpy_j_kg"]),1.0),
                        100.0*abs(turb_res)/max(abs(turb_expected),1.0)) <= 0.1 else "INTERNAL_CONSISTENCY_FAIL"),
                    "status":"INTERNAL_CONSISTENCY_ONLY_NOT_EXPERIMENTAL_VALIDATION"}
            else:
                component_energy_audit = {
                    "status": "NOT_COMPUTED_CANtera_MIXTURE_PROPERTY_BASIS_REQUIRED",
                    "reason": "Cantera energy audit fields unavailable; do not mix Cantera mixture enthalpies with V70 reduced cp correlations."}
        alarms=AnomalyDetection.check_health(t3,turb["T4"])
        if residual_pct<=0.5:
            match_status="MATCHED_TO_DECLARED_DESIGN_REFERENCE_NOT_OEM_VALIDATED"
        else:
            match_status="FLOW_CAPACITY_MISMATCH"
        return {
            "inputs":asdict(inputs),"compressor":comp,
            "mass_balance":{**mass,"m_gas_kg_s":m_gas,"error_pct":mass_error,
                "station_equation":"m_air = m_air_comb + m_bleed; m_turbine = m_air_comb + m_fuel + m_bleed"},
            "combustion":combustion_dict,
            "turbine":{**turb,"T3":t3,"P3":p3,"P4":p4,"pressure_ratio_expansion":p3/p4,
                "swallow_capacity_kg_s":capacity,"capacity_residual_kg_s":residual,
                "capacity_residual_pct":residual_pct,"stodola_reference":self.turbine.stodola_reference},
            "shaft":{**shaft,"speed_next_rpm":speed_next,
                "rotor_kinetic_energy_rate_discrete_w":rotor_energy_rate_discrete,
                "power_accessories_w":power_accessories_w},
            "validation": {"balance_audit": balance_audit,
                "component_energy_audit": component_energy_audit,
                "experimental_validation_status": "NOT_PERFORMED_NO_PLANT_DATA"},
            "diagnostics":{"alarms":alarms,"surge":estimate_surge_margin(comp["pr_actual"],comp["m_corr_rel"]),
                "mass_balance_status":balance_audit["mass"]["status"],
                "shaft_balance_status":balance_audit["shaft"]["status"],
                "component_energy_closure_status":component_energy_audit.get("numerical_closure_status", "NOT_AVAILABLE"),
                "turbine_flow_matching_status":match_status,
                "turbine_flow_matching_residual_kg_s":residual,
                "combustion_model_status":combustion_status,
                "thermodynamic_properties_status":thermo_status,
                "chemistry_warnings":chemistry_warnings,
                "compressor_map_status":comp["map_source"],
                "compressor_domain_status":comp.get("map_domain_status", "NOT_REPORTED"),
                "turbine_efficiency_map_status":turb.get("map_source"),
                "compressor_map_fallback_reason":comp.get("map_fallback_reason"),
                "turbine_map_fallback_reason":turb.get("map_fallback_reason"),
                "cooling_bleed_model_status":mass.get("bleed_model_status", "NOT_REPORTED"),
                "cooling_bleed_flow_regime":mass.get("flow_regime", "NOT_APPLICABLE"),
                "cooling_bleed_mass_flow_kg_s":mass.get("m_bleed"),
                "cooling_air_effective_temperature_k":cooling_air_temperature,
                "cooling_bleed_pressure_upstream_pa":cooling_upstream_pressure if inputs.cooling_bleed_mode=="orifice" else None,
                "cooling_bleed_pressure_downstream_pa":cooling_downstream_pressure if inputs.cooling_bleed_mode=="orifice" else None,
                "cooling_mix_energy_residual_w":combustion_dict.get("cooling_mixing", {}).get("energy_residual_w"),
                "turbine_capacity_calibration_status":self.turbine.stodola_reference["source"]}
        }

    def run(self, inputs: OperatingInputs, *, solve_matching: bool=False, power_accessories_w: float=0.0) -> Dict[str,Any]:
        """Run a fixed point or delegate coupled closure to the solver service."""
        if not solve_matching:
            return self._evaluate(inputs, power_accessories_w)
        from core.services.matching_solver import solve_coupled_operating_point
        return solve_coupled_operating_point(self, inputs, power_accessories_w)
