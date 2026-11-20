"""Typed, validated configuration loading for V70.6.

The YAML file is the runtime source of truth for model construction.  This
module only maps configuration values to existing model constructor inputs;
it does not alter any physical equation or default physical parameter.
"""
from dataclasses import dataclass
from pathlib import Path
import math
from typing import Any, Dict, Optional
import yaml

@dataclass(frozen=True)
class ModelConfiguration:
    version: str
    compressor_pressure_ratio: float
    compressor_efficiency: float
    compressor_nominal_speed_rpm: float
    compressor_nominal_air_flow_kg_s: float
    turbine_efficiency: float
    bleed_ratio: float
    cooling_bleed_mode: str
    cooling_discharge_coefficient: Optional[float]
    cooling_orifice_area_m2: Optional[float]
    cooling_pressure_loss_pa: float
    cooling_gamma: float
    cooling_specific_gas_constant: float
    cooling_max_bleed_fraction: float
    shaft_inertia_kg_m2: float
    shaft_nominal_speed_rpm: float
    combustion_mode: str
    combustion_mechanism: str
    fuel_composition: str
    oxidizer_composition: str
    primary_air_fraction: float
    wsr_volume_m3: float
    pfr_volume_m3: float
    pfr_cells: int
    fuel_lhv_mj_kg: float
    flow_reference_mass_kg_s: float
    flow_reference_t3_k: float
    flow_reference_source: str
    combustor_pressure_recovery: float
    exhaust_pressure_ratio: float
    mass_tolerance_pct: float
    shaft_power_residual_tolerance_w: float
    ambient_temperature_k: float
    ambient_pressure_pa: float
    air_flow_kg_s: float
    fuel_flow_kg_s: float
    shaft_speed_rpm: float
    electrical_load_w: float
    dt_s: float
    raw: Dict[str, Any]

    @classmethod
    def from_mapping(cls, d: Dict[str, Any]) -> "ModelConfiguration":
        try:
            m=d["model"]; c=m["compressor"]; t=m["turbine"]; b=m["cooling_bleed"]; s=m["shaft"]
            combustion=d["combustion"]; reduced=m["combustion_reduced_order"]
            flow=d["turbine_flow_matching"]; val=d["validation"]; op=d["operating_conditions"]
            obj=cls(
                version=str(d["version"]),
                compressor_pressure_ratio=float(c["pressure_ratio"]),
                compressor_efficiency=float(c["efficiency"]),
                compressor_nominal_speed_rpm=float(c["nominal_speed_rpm"]),
                compressor_nominal_air_flow_kg_s=float(c["nominal_air_flow_kg_s"]),
                turbine_efficiency=float(t["efficiency"]), bleed_ratio=float(b["bleed_ratio"]),
                cooling_bleed_mode=str(b.get("mode", "fixed_fraction")),
                cooling_discharge_coefficient=(None if b.get("discharge_coefficient") is None else float(b["discharge_coefficient"])),
                cooling_orifice_area_m2=(None if b.get("orifice_area_m2") is None else float(b["orifice_area_m2"])),
                cooling_pressure_loss_pa=float(b.get("pressure_loss_pa", 0.0)),
                cooling_gamma=float(b.get("gamma", 1.4)),
                cooling_specific_gas_constant=float(b.get("specific_gas_constant_j_kg_k", 287.05)),
                cooling_max_bleed_fraction=float(b.get("max_bleed_fraction", 0.45)),
                shaft_inertia_kg_m2=float(s["inertia_kg_m2"]),
                shaft_nominal_speed_rpm=float(s["nominal_speed_rpm"]),
                combustion_mode=str(combustion["mode"]).lower(),
                combustion_mechanism=str(combustion["mechanism"]),
                fuel_composition=str(combustion["fuel_mole_fraction"]),
                oxidizer_composition=str(combustion["oxidizer_mole_fraction"]),
                primary_air_fraction=float(combustion["primary_air_fraction"]),
                wsr_volume_m3=float(combustion["wsr_volume_m3"]),
                pfr_volume_m3=float(combustion["pfr_volume_m3"]),
                pfr_cells=int(combustion["pfr_cstr_cells"]),
                fuel_lhv_mj_kg=float(reduced["fuel_lhv_mj_kg"]),
                flow_reference_mass_kg_s=float(flow["reference_mass_flow_kg_s"]),
                flow_reference_t3_k=float(flow["reference_t3_k"]),
                flow_reference_source=str(flow["reference_source"]),
                combustor_pressure_recovery=float(flow["combustor_pressure_recovery"]),
                exhaust_pressure_ratio=float(flow["exhaust_pressure_ratio"]),
                mass_tolerance_pct=float(val["mass_tolerance_pct"]),
                shaft_power_residual_tolerance_w=float(val["shaft_power_residual_tolerance_w"]),
                ambient_temperature_k=float(op["ambient_temperature_k"]),
                ambient_pressure_pa=float(op["ambient_pressure_pa"]),
                air_flow_kg_s=float(op["air_flow_kg_s"]), fuel_flow_kg_s=float(op["fuel_flow_kg_s"]),
                shaft_speed_rpm=float(op["shaft_speed_rpm"]), electrical_load_w=float(op["electrical_load_w"]),
                dt_s=float(op["dt_s"]), raw=d)
        except (KeyError, TypeError, ValueError) as exc:
            raise ValueError(f"Invalid/incomplete engineering.yaml configuration: {exc}") from exc
        obj.validate()
        return obj

    def validate(self) -> None:
        numeric=[v for v in self.__dict__.values() if isinstance(v,(int,float))]
        if not all(math.isfinite(float(v)) for v in numeric): raise ValueError("Configuration: all numeric values must be finite")
        positive=(self.compressor_pressure_ratio,self.compressor_efficiency,
          self.compressor_nominal_speed_rpm,self.compressor_nominal_air_flow_kg_s,
          self.turbine_efficiency,self.shaft_inertia_kg_m2,self.shaft_nominal_speed_rpm,
          self.wsr_volume_m3,self.pfr_volume_m3,self.fuel_lhv_mj_kg,
          self.flow_reference_mass_kg_s,self.flow_reference_t3_k,
          self.exhaust_pressure_ratio,self.shaft_power_residual_tolerance_w,
          self.ambient_temperature_k,self.ambient_pressure_pa,self.air_flow_kg_s,
          self.shaft_speed_rpm,self.dt_s)
        if any(x<=0 for x in positive): raise ValueError("Configuration: positive physical/solver parameters required")
        if not 0<self.compressor_efficiency<=1 or not 0<self.turbine_efficiency<=1:
            raise ValueError("Configuration: component efficiencies must be in (0,1]")
        if self.fuel_flow_kg_s<0 or self.electrical_load_w<0: raise ValueError("Configuration: fuel flow/load cannot be negative")
        if not 0<=self.bleed_ratio<1: raise ValueError("Configuration: bleed_ratio must be in [0,1)")
        if self.cooling_bleed_mode not in {"fixed_fraction", "orifice", "network"}:
            raise ValueError("Configuration: cooling bleed mode must be fixed_fraction, orifice or network")
        if self.cooling_pressure_loss_pa < 0 or self.cooling_gamma <= 1 or self.cooling_specific_gas_constant <= 0:
            raise ValueError("Configuration: invalid cooling-network pressure/gas properties")
        if not 0 < self.cooling_max_bleed_fraction < 1:
            raise ValueError("Configuration: cooling maximum bleed fraction must be in (0,1)")
        if self.cooling_bleed_mode == "orifice":
            if self.cooling_discharge_coefficient is None or self.cooling_orifice_area_m2 is None:
                raise ValueError("Configuration: orifice mode requires Cd and effective area")
            if not 0 < self.cooling_discharge_coefficient <= 1 or self.cooling_orifice_area_m2 <= 0:
                raise ValueError("Configuration: invalid cooling Cd or area")
        if self.cooling_bleed_mode == "network":
            branches=self.raw.get("model",{}).get("cooling_bleed",{}).get("branches",[])
            if not isinstance(branches,list) or not branches:
                raise ValueError("Configuration: network mode requires cooling branch definitions")
        if not 0<self.combustor_pressure_recovery<=1: raise ValueError("Configuration: combustor pressure recovery must be in (0,1]")
        if not 0.05<=self.primary_air_fraction<=0.80: raise ValueError("Configuration: primary_air_fraction outside supported model range")
        if not 2<=self.pfr_cells<=200: raise ValueError("Configuration: pfr_cstr_cells must be in [2, 200]")
        if self.combustion_mode not in {"cantera","reduced"}: raise ValueError("Configuration: combustion.mode must be cantera or reduced")
        if self.mass_tolerance_pct<=0: raise ValueError("Configuration: mass tolerance must be positive")

    def operating_inputs_kwargs(self) -> Dict[str, Any]:
        return {"fuel_lhv_mj_kg":self.fuel_lhv_mj_kg,
          "combustor_pressure_recovery":self.combustor_pressure_recovery,
          "exhaust_pressure_ratio":self.exhaust_pressure_ratio,
          "fuel_composition":self.fuel_composition,"oxidizer_composition":self.oxidizer_composition,
          "wsr_volume_m3":self.wsr_volume_m3,"pfr_volume_m3":self.pfr_volume_m3,
          "pfr_cells":self.pfr_cells,"primary_air_fraction":self.primary_air_fraction,
          "cooling_bleed_mode":self.cooling_bleed_mode,
          "cooling_discharge_coefficient":self.cooling_discharge_coefficient,
          "cooling_orifice_area_m2":self.cooling_orifice_area_m2,
          "cooling_pressure_loss_pa":self.cooling_pressure_loss_pa,
          "cooling_gamma":self.cooling_gamma,
          "cooling_specific_gas_constant":self.cooling_specific_gas_constant,
          "cooling_max_bleed_fraction":self.cooling_max_bleed_fraction,
          "cooling_branches":tuple(self.raw.get("model",{}).get("cooling_bleed",{}).get("branches",[]) or []),
          "ambient_temperature_k":self.ambient_temperature_k,"ambient_pressure_pa":self.ambient_pressure_pa,
          "air_flow_kg_s":self.air_flow_kg_s,"fuel_flow_kg_s":self.fuel_flow_kg_s,
          "shaft_speed_rpm":self.shaft_speed_rpm,"electrical_load_w":self.electrical_load_w,"dt_s":self.dt_s}

def load_configuration(path: Optional[str]=None) -> ModelConfiguration:
    """Load YAML; default is the repository's config/engineering.yaml."""
    p=Path(path) if path else Path(__file__).resolve().parents[1]/"config"/"engineering.yaml"
    if not p.is_file(): raise FileNotFoundError(f"Engineering configuration not found: {p}")
    with p.open("r",encoding="utf-8") as f: data=yaml.safe_load(f)
    if not isinstance(data,dict): raise ValueError("engineering.yaml must contain a YAML mapping")
    return ModelConfiguration.from_mapping(data)
