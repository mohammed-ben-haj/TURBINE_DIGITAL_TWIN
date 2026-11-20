"""Contrôles de seuils thermiques simples, sans modèle IA."""
import math


class AnomalyDetection:
    @staticmethod
    def check_health(T3, T4, t3_limit=1400.0, t4_limit=900.0):
        values = (float(T3), float(T4), float(t3_limit), float(t4_limit))
        if not all(math.isfinite(v) for v in values):
            raise ValueError("Températures et seuils doivent être finis")
        if min(values) <= 0:
            raise ValueError("Températures absolues et seuils doivent être positifs")
        alerts = []
        if T3 > t3_limit:
            alerts.append(f"ALERTE: Température entrée turbine T3 ({T3:.1f} K > {t3_limit:.1f} K)")
        if T4 > t4_limit:
            alerts.append(f"ALERTE: Température échappement T4 ({T4:.1f} K > {t4_limit:.1f} K)")
        return alerts
