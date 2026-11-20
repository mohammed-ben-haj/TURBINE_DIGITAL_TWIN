"""Évaluation indicative fluage/fatigue/fissuration avec paramètres matériau explicites."""
from dataclasses import asdict
from materials.durability_models import MaterialDurabilityEvaluator


def assess_material_condition(*, material_key: str, stress_mpa: float,
                              metal_temperature_k: float,
                              total_strain_range: float,
                              crack_length_mm: float,
                              stress_range_mpa: float,
                              creep_calibration=None, paris_calibration=None, lcf_calibration=None) -> dict:
    """Calcule des indicateurs matériau; résultats non utilisables en maintenance sans calibration.

    Les coefficients de la base V70 sont des valeurs de démonstration. Cette fonction
    exige des entrées mécaniques/thermiques explicites et marque le résultat non calibré.
    """
    evaluator = MaterialDurabilityEvaluator(material_key,
        creep_calibration=creep_calibration, paris_calibration=paris_calibration,
        lcf_calibration=lcf_calibration)
    creep_h = evaluator.compute_creep_rupture_time_hours(stress_mpa, metal_temperature_k)
    lcf_cycles = evaluator.compute_lcf_cycles_to_failure(total_strain_range, metal_temperature_k)
    crack_rate = evaluator.compute_crack_growth_rate(stress_range_mpa, crack_length_mm)
    return {
        "material": evaluator.mat.name,
        "creep_rupture_time_hours_estimate": creep_h,
        "lcf_cycles_to_failure_estimate": lcf_cycles,
        "crack_growth_mm_per_cycle_estimate": crack_rate,
        "parameter_status": "CALIBRATED_TO_SUPPLIED_TEST_DATA" if (creep_calibration and paris_calibration and lcf_calibration) else ("PARTIALLY_CALIBRATED" if (creep_calibration or paris_calibration or lcf_calibration) else "ILLUSTRATIVE_UNCALIBRATED"),
        "law_calibration_status": {
            "creep": "CALIBRATED_TO_SUPPLIED_TEST_DATA" if creep_calibration else "ILLUSTRATIVE_UNCALIBRATED",
            "lcf": "CALIBRATED_TO_SUPPLIED_TEST_DATA" if lcf_calibration else "ILLUSTRATIVE_UNCALIBRATED",
            "crack_growth": "CALIBRATED_TO_SUPPLIED_TEST_DATA" if paris_calibration else "ILLUSTRATIVE_UNCALIBRATED",
        },
        "maintenance_use": "NOT_PERMITTED_WITHOUT_MATERIAL_AND_COMPONENT_VALIDATION",
    }
