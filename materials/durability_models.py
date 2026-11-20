"""
V70 Metallurgical & Durability Module - Creep, Fatigue & Crack Growth
Supports: Inconel 718, CMSX-4, Rene 80
"""

import math
from dataclasses import dataclass
from typing import Dict

@dataclass(frozen=True)
class MaterialProperties:
    name: str
    density_kg_m3: float
    young_modulus_25c_gpa: float
    larson_miller_c: float         # Constante de Larson-Miller (typ. 20)
    sigma_f_prime_mpa: float      # Coeff. de résistance en fatigue
    epsilon_f_prime: float        # Coeff. de ductilité en fatigue
    b_elastic_exp: float          # Exposant élastique (-0.05 à -0.12)
    c_plastic_exp: float          # Exposant plastique (-0.5 à -0.8)
    paris_c: float                # Constante de Paris-Erdogan
    paris_m: float                # Exposant de Paris-Erdogan

MATERIALS_DB: Dict[str, MaterialProperties] = {
    "INCONEL_718": MaterialProperties(
        name="Inconel 718",
        density_kg_m3=8190.0,
        young_modulus_25c_gpa=205.0,
        larson_miller_c=20.0,
        sigma_f_prime_mpa=1240.0,
        epsilon_f_prime=0.65,
        b_elastic_exp=-0.08,
        c_plastic_exp=-0.62,
        paris_c=1.8e-11,
        paris_m=3.2
    ),
    "CMSX_4": MaterialProperties(
        name="CMSX-4 Single Crystal",
        density_kg_m3=8700.0,
        young_modulus_25c_gpa=130.0,  # Orientation <100>
        larson_miller_c=21.5,
        sigma_f_prime_mpa=1450.0,
        epsilon_f_prime=0.45,
        b_elastic_exp=-0.065,
        c_plastic_exp=-0.58,
        paris_c=8.5e-12,
        paris_m=3.0
    ),
    "RENE_80": MaterialProperties(
        name="Rene 80",
        density_kg_m3=8160.0,
        young_modulus_25c_gpa=198.0,
        larson_miller_c=20.2,
        sigma_f_prime_mpa=1180.0,
        epsilon_f_prime=0.50,
        b_elastic_exp=-0.09,
        c_plastic_exp=-0.65,
        paris_c=2.2e-11,
        paris_m=3.35
    )
}

class MaterialDurabilityEvaluator:
    """
    Évaluateur de tendances d’endommagement. Paramètres illustratifs non calibrés; ne pas utiliser pour décisions de maintenance sans validation matériau.
    - Fluage: Larson-Miller P_LM(sigma) = T * (C + log10(t_r)) * 1e-3
    - Fatigue LCF: Manson-Coffin delta_epsilon / 2 = (sigma_f'/E)*(2N_f)^b + epsilon_f'*(2N_f)^c
    - Fissuration: Paris da/dN = C * (delta_K)^m
    """
    def __init__(self, material_key: str = "CMSX_4", *, creep_calibration=None, paris_calibration=None, lcf_calibration=None):
        if material_key not in MATERIALS_DB:
            raise ValueError(f"Matériau {material_key} non répertorié. Choix: {list(MATERIALS_DB.keys())}")
        self.mat = MATERIALS_DB[material_key]
        self.creep_calibration = dict(creep_calibration) if creep_calibration else None
        self.paris_calibration = dict(paris_calibration) if paris_calibration else None
        self.lcf_calibration = dict(lcf_calibration) if lcf_calibration else None
        self._validate_calibration("creep", self.creep_calibration, ("A", "B", "C"))
        self._validate_calibration("Paris", self.paris_calibration, ("C", "m"))
        self._validate_calibration("LCF", self.lcf_calibration,
                                   ("sigma_f_prime_mpa", "epsilon_f_prime", "b_elastic_exp", "c_plastic_exp"))
        self.parameter_status = "CALIBRATED_TO_SUPPLIED_TEST_DATA" if (self.creep_calibration or self.paris_calibration or self.lcf_calibration) else "ILLUSTRATIVE_UNCALIBRATED"

    @staticmethod
    def _validate_calibration(name, calibration, required):
        if calibration is None:
            return
        missing = [key for key in required if key not in calibration]
        if missing:
            raise ValueError(f"{name} calibration missing parameters: {missing}")
        values = [float(calibration[key]) for key in required]
        if not all(math.isfinite(v) for v in values):
            raise ValueError(f"{name} calibration parameters must be finite")
        if name == "creep" and (values[1] <= 0):
            raise ValueError("Creep calibration B must be positive")
        if name == "Paris" and (values[0] <= 0 or values[1] <= 0):
            raise ValueError("Paris calibration C and m must be positive")
        if name == "LCF" and (values[0] <= 0 or values[1] <= 0 or values[2] >= 0 or values[3] >= 0):
            raise ValueError("LCF calibration requires positive strengths and negative fatigue exponents")

    def compute_creep_rupture_time_hours(self, stress_mpa: float, temp_kelvin: float) -> float:
        """
        Calcule le temps à la rupture par fluage t_r (heures).
        P_LM = 1000 * (A - B * log10(sigma))
        """
        if not math.isfinite(float(stress_mpa)) or not math.isfinite(float(temp_kelvin)) or stress_mpa <= 0 or temp_kelvin <= 0:
            raise ValueError("Contrainte et température doivent être finies et positives")
        # Corrélation de démonstration P_LM vs Sigma; à remplacer par données matériau.
        if self.creep_calibration:
            A=float(self.creep_calibration["A"]); B=float(self.creep_calibration["B"]); C=float(self.creep_calibration["C"])
        else:
            A,B,C=32.5,4.8,self.mat.larson_miller_c
        p_lm = (A - B * math.log10(stress_mpa)) * 1000.0
        exponent = (p_lm / temp_kelvin) - C
        # Bornage numérique explicite; ne constitue pas une limite matériau validée.
        t_r = 10.0 ** max(-8.0, min(12.0, exponent))
        return t_r

    def compute_lcf_cycles_to_failure(self, strain_range_total: float, temp_kelvin: float) -> float:
        """
        Résolution numérique de l'équation de Manson-Coffin pour N_f.
        """
        if (not math.isfinite(float(strain_range_total)) or not math.isfinite(float(temp_kelvin))
                or strain_range_total <= 0 or temp_kelvin <= 0):
            raise ValueError("Déformation totale et température doivent être finies et positives")
        # Ajustement linéaire illustratif du module d'Young avec la température.
        e_t_gpa = self.mat.young_modulus_25c_gpa * (1.0 - 3.5e-4 * (temp_kelvin - 298.15))
        if e_t_gpa <= 0:
            raise ValueError("Module d'Young extrapolé non physique; domaine matériau dépassé")
        e_t_mpa = e_t_gpa * 1000.0

        target_half_strain = strain_range_total / 2.0
        
        # Dichotomie pour 2N_f dans [10^2, 10^8]
        low_log, high_log = 1.0, 8.0
        for _ in range(40):
            mid_log = (low_log + high_log) / 2.0
            n2 = 10.0 ** mid_log
            sf=float(self.lcf_calibration["sigma_f_prime_mpa"]) if self.lcf_calibration else self.mat.sigma_f_prime_mpa
            ef=float(self.lcf_calibration["epsilon_f_prime"]) if self.lcf_calibration else self.mat.epsilon_f_prime
            b=float(self.lcf_calibration["b_elastic_exp"]) if self.lcf_calibration else self.mat.b_elastic_exp
            c=float(self.lcf_calibration["c_plastic_exp"]) if self.lcf_calibration else self.mat.c_plastic_exp
            elastic = (sf / e_t_mpa) * (n2 ** b)
            plastic = ef * (n2 ** c)
            total = elastic + plastic
            if total > target_half_strain:
                low_log = mid_log
            else:
                high_log = mid_log
        
        n_f = (10.0 ** mid_log) / 2.0
        return max(100.0, n_f)

    def compute_crack_growth_rate(self, delta_sigma_mpa: float, crack_length_mm: float) -> float:
        """
        Calcule la vitesse de propagation de fissure da/dN (mm/cycle).
        """
        if not math.isfinite(float(delta_sigma_mpa)) or not math.isfinite(float(crack_length_mm)) or delta_sigma_mpa < 0 or crack_length_mm <= 0:
            raise ValueError("Delta sigma doit être positif ou nul et la fissure strictement positive")
        a_m = crack_length_mm / 1000.0
        y_geo = 1.12  # Facteur géométrique d'entaille de pied d'aube
        delta_k = y_geo * delta_sigma_mpa * math.sqrt(math.pi * a_m)  # MPa.m^0.5
        paris_c=float(self.paris_calibration["C"]) if self.paris_calibration else self.mat.paris_c
        paris_m=float(self.paris_calibration["m"]) if self.paris_calibration else self.mat.paris_m
        da_dn_m = paris_c * (delta_k ** paris_m)
        return da_dn_m * 1000.0  # mm/cycle
