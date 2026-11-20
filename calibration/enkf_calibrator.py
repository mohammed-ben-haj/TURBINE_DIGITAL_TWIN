"""
V70 Calibration & SCADA Grounding - Ensemble Kalman Filter (EnKF)
Simplified EnKF estimator; observation model requires plant-specific identification
"""

import numpy as np
from dataclasses import dataclass
from typing import Tuple

@dataclass(frozen=True)
class CalibratedParameters:
    fouling_factor: float      # Coefficient d'encrassement (1.0 = neuf, <0.95 = encrassé)
    wear_factor: float         # Coefficient d'usure mécanique (1.0 = nominal, >1.05 = usé)
    estimation_covariance: list

class EnsembleKalmanFilterV70:
    """
    Filtre de Kalman Ensembliste (EnKF) à 50 membres.
    Estime des facteurs indicatifs via un modèle d’observation simplifié; ne pas assimiler à une calibration terrain avant identification.
    """
    def __init__(self, num_ensembles: int = 50):
        self.N = num_ensembles
        # Vecteur d'état x = [theta_fouling, theta_wear]^T
        self.x_mean = np.array([1.0, 1.0])
        
        # Initialisation de l'ensemble avec du bruit gaussien
        if self.N < 3:
            raise ValueError("EnKF exige au moins 3 membres")
        self.rng = np.random.default_rng(42)
        self.ensemble = np.tile(self.x_mean, (self.N, 1)).T + self.rng.normal(0, 0.015, (2, self.N))
        self.R = np.diag([0.05, 0.8])  # Bruit de mesure SCADA (T_exhaust, P_comp)

    def predict(self, dt_hours: float = 1.0) -> None:
        """Modèle de dérive temporelle de la dégradation."""
        # Cinétique lente d'encrassement (-0.0001 / heure) et d'usure (+0.00005 / heure)
        if not np.isfinite(dt_hours) or dt_hours < 0:
            raise ValueError("dt_hours doit être fini et positif ou nul")
        if dt_hours == 0:
            return
        drift = np.array([[-0.0001 * dt_hours], [0.00005 * dt_hours]])
        # 0.001 is the process-noise standard deviation per sqrt(hour).
        process_noise = self.rng.normal(0, 0.001 * np.sqrt(dt_hours), (2, self.N))
        self.ensemble += drift + process_noise

    def update_from_scada(self, t_exhaust_meas_k: float, p_comp_meas_bar: float) -> CalibratedParameters:
        """
        Mise à jour d'Ensemble sur réception des mesures SCADA terrain réelles z.
        """
        z_obs = np.array([t_exhaust_meas_k, p_comp_meas_bar], dtype=float)
        if not np.all(np.isfinite(z_obs)) or np.any(z_obs <= 0):
            raise ValueError("Mesures SCADA invalides")
        
        # Modèle d me mesure H(x) : prédiction des observables SCADA selon l'état actuel
        # T_exhaust monte si fouling baisse; P_comp baisse si fouling baisse
        H_ensemble = np.zeros((2, self.N))
        for i in range(self.N):
            foul, wear = self.ensemble[0, i], self.ensemble[1, i]
            t_pred = 850.0 + (1.0 - foul) * 45.0 + (wear - 1.0) * 20.0
            p_pred = 12.0 * foul - (wear - 1.0) * 0.5
            H_ensemble[:, i] = [t_pred, p_pred]

        # Calcul des covariances ensemblistes
        x_mean = np.mean(self.ensemble, axis=1, keepdims=True)
        h_mean = np.mean(H_ensemble, axis=1, keepdims=True)

        A = self.ensemble - x_mean
        HA = H_ensemble - h_mean

        P_xz = (A @ HA.T) / (self.N - 1)
        P_zz = (HA @ HA.T) / (self.N - 1) + self.R

        # Gain de Kalman K
        K = np.linalg.solve(P_zz.T, P_xz.T).T

        # Injection du bruit de mesure pour chaque membre
        v = self.rng.multivariate_normal([0, 0], self.R, self.N).T
        Z_perturbed = np.tile(z_obs, (self.N, 1)).T + v

        # Correction de l'ensemble
        self.ensemble = self.ensemble + K @ (Z_perturbed - H_ensemble)
        self.ensemble[0, :] = np.clip(self.ensemble[0, :], 0.70, 1.05)
        self.ensemble[1, :] = np.clip(self.ensemble[1, :], 0.70, 1.30)
        self.x_mean = np.mean(self.ensemble, axis=1)

        cov_matrix = np.cov(self.ensemble).tolist()

        return CalibratedParameters(
            fouling_factor=round(float(self.x_mean[0]), 4),
            wear_factor=round(float(self.x_mean[1]), 4),
            estimation_covariance=cov_matrix
        )
