"""
V70 Software Safety & Combinatorial FMEA Guard - Prototype operational threshold guard; not an IEC 61508 / SIL certified safety system
Deterministic fault propagation engine with MC/DC traceability
"""

from enum import Enum
from dataclasses import dataclass
from typing import List, Optional, Tuple
import math

class GuardAction(Enum):
    NOMINAL_OPERATION = "NOMINAL"
    DEGRADED_ALARM = "ALARM_WARNING"
    PROTECTIVE_TRIP_REQUEST = "PROTECTIVE_TRIP_REQUEST"
    EMERGENCY_COOL_DOWN = "EMERGENCY_COOL"

@dataclass(frozen=True)
class SensorTelemetry:
    t_bearing_oil_k: float
    p_bearing_oil_bar: float
    vibration_rms_mm_s: float
    t_exhaust_spread_k: float
    flame_detector_signal: float

class PrototypeFaultRuleEvaluator:
    """
    Superviseur logiciel illustratif. Ne constitue pas un SIS et ne revendique aucune conformité SIL.
    Remplace les seuils scalaires simples par un moteur combinatoire d'analyse d'arbres de défaillances.
    """
    def __init__(self, p_oil_trip_bar: float = 1.2, t_oil_max_k: float = 368.15):
        self.p_oil_trip_bar = p_oil_trip_bar
        self.t_oil_max_k = t_oil_max_k

    def evaluate_safety_rules(self, data: SensorTelemetry) -> Tuple[GuardAction, List[str]]:
        values = (data.t_bearing_oil_k, data.p_bearing_oil_bar,
                  data.vibration_rms_mm_s, data.t_exhaust_spread_k,
                  data.flame_detector_signal)
        if not all(math.isfinite(float(v)) for v in values):
            raise ValueError("Télémétrie non finie")
        if data.t_bearing_oil_k <= 0 or data.p_bearing_oil_bar < 0 or data.vibration_rms_mm_s < 0 or data.t_exhaust_spread_k < 0:
            raise ValueError("Télémétrie hors domaine physique")
        if not 0.0 <= data.flame_detector_signal <= 1.0:
            raise ValueError("flame_detector_signal must be normalized in [0, 1]")
        reasons = []

        # Règle 1 (MC/DC Condition A & B): Perte d'huile + Échauffement palier (Risque de grippage catastrophique)
        cond_oil_pressure_low = data.p_bearing_oil_bar < self.p_oil_trip_bar
        cond_oil_temp_high = data.t_bearing_oil_k > self.t_oil_max_k
        
        if cond_oil_pressure_low and cond_oil_temp_high:
            reasons.append("[FMEA-CRIT-01] Combinaison Critique: Chute de pression d'huile ET surchauffe palier.")
            return GuardAction.PROTECTIVE_TRIP_REQUEST, reasons

        # Règle 2: Balourd dynamique rotor combiné à une dissymétrie thermique de chambre
        cond_vib_excessive = data.vibration_rms_mm_s > 7.1
        cond_spread_thermal = data.t_exhaust_spread_k > 45.0

        if cond_vib_excessive and cond_spread_thermal:
            reasons.append("[FMEA-CRIT-02] Instabilité aéro-mécanique: Vibration RMS > 7.1 mm/s avec Spread thermique élevé.")
            return GuardAction.PROTECTIVE_TRIP_REQUEST, reasons

        # Règle 3: Perte de flamme intempestive en fonctionnement
        if data.flame_detector_signal < 0.1:
            reasons.append("[FMEA-CRIT-03] Perte de signal flamme en régime établi.")
            return GuardAction.EMERGENCY_COOL_DOWN, reasons

        # Alarmes dégradées préventives
        if cond_oil_pressure_low or cond_oil_temp_high or cond_vib_excessive:
            reasons.append("[FMEA-WARN-01] Dérive ponctuelle détectée sur un paramètre secondaire.")
            return GuardAction.DEGRADED_ALARM, reasons

        return GuardAction.NOMINAL_OPERATION, ["Système nominal - aucun seuil de garde dépassé"]


# Compatibility alias; no SIL certification is implied.
SILAction = GuardAction


# Deprecated compatibility alias. The historical name never represented SIL certification.
IndustrialFMEAGuardSIL2 = PrototypeFaultRuleEvaluator
