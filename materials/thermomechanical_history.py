"""History-based creep/LCF damage bookkeeping with explicit calibration gating."""
from __future__ import annotations
import math
from materials.durability_models import MaterialDurabilityEvaluator

class ThermomechanicalHistoryEvaluator:
    """Accumulate Miner-style creep and LCF damage over supplied history blocks.

    Each block: duration_hours, metal_temperature_k, stress_mpa, strain_range,
    cycles. Creep/LCF outputs remain illustrative unless BOTH corresponding
    material calibration datasets/parameter sets are supplied.
    """
    def __init__(self, material_key="CMSX_4", *, creep_calibration=None, lcf_calibration=None):
        self.evaluator = MaterialDurabilityEvaluator(material_key, creep_calibration=creep_calibration,
                                                     lcf_calibration=lcf_calibration)
        self.calibrated = bool(creep_calibration and lcf_calibration)
    def evaluate(self, history):
        if not history: raise ValueError("Thermomechanical history cannot be empty")
        creep_damage=0.0; lcf_damage=0.0; n_blocks=0
        for i, block in enumerate(history):
            try:
                dt=float(block["duration_hours"]); temp=float(block["metal_temperature_k"])
                stress=float(block["stress_mpa"]); strain=float(block.get("strain_range",0.0)); cycles=float(block.get("cycles",0.0))
            except (KeyError,TypeError,ValueError) as exc: raise ValueError(f"Invalid history block {i}") from exc
            if not all(math.isfinite(x) for x in (dt,temp,stress,strain,cycles)) or dt<0 or temp<=0 or stress<=0 or strain<0 or cycles<0:
                raise ValueError(f"Non-physical history block {i}")
            if dt>0:
                tr=self.evaluator.compute_creep_rupture_time_hours(stress,temp)
                creep_damage += dt/max(tr,1e-30)
            if cycles>0:
                if strain<=0: raise ValueError(f"Positive cycle count requires strain_range > 0 in block {i}")
                nf=self.evaluator.compute_lcf_cycles_to_failure(strain,temp)
                lcf_damage += cycles/max(nf,1e-30)
            n_blocks += 1
        return {"n_history_blocks":n_blocks,"creep_damage_fraction":creep_damage,
                "lcf_damage_fraction":lcf_damage,"combined_linear_damage_fraction":creep_damage+lcf_damage,
                "parameter_status":"CALIBRATED_TO_SUPPLIED_CREEP_AND_LCF_DATA" if self.calibrated else "ILLUSTRATIVE_UNCALIBRATED",
                "rul_status":"NOT_ESTIMATED_UNCALIBRATED_MATERIAL_PARAMETERS" if not self.calibrated else "DAMAGE_FRACTION_REPORTED_RUL_REQUIRES_COMPONENT_VALIDATION",
                "model":"LINEAR_DAMAGE_ACCUMULATION_SCREENING_ONLY",
                "limitations":["Creep and LCF interaction is not modelled.","Thermal gradients, dwell transients and multiaxial stress are not resolved.","Material calibration does not by itself validate component-level life."]}
