"""Modèle thermique concentré à deux nœuds gaz/métal/refroidissement.

Modèle dynamique de premier ordre fondé sur des bilans d'énergie. Les paramètres
A*h, masses et chaleurs spécifiques doivent être identifiés pour la machine.
"""
from dataclasses import dataclass
import math

@dataclass(frozen=True)
class BladeThermalParameters:
    metal_mass_kg: float
    metal_cp_J_kgK: float
    gas_htc_W_m2K: float
    gas_area_m2: float
    coolant_htc_W_m2K: float
    coolant_area_m2: float
    emissivity: float = 0.0
    stefan_boltzmann: float = 5.670374419e-8

    def validate(self):
        vals = [self.metal_mass_kg, self.metal_cp_J_kgK, self.gas_htc_W_m2K,
                self.gas_area_m2, self.coolant_htc_W_m2K, self.coolant_area_m2,
                self.emissivity, self.stefan_boltzmann]
        if not all(math.isfinite(float(v)) for v in vals):
            raise ValueError("Paramètres thermiques non finis")
        if min(vals[:6]) <= 0 or self.stefan_boltzmann <= 0 or not 0 <= self.emissivity <= 1:
            raise ValueError("Masses, Cp, coefficients et surfaces positifs; emissivité dans [0,1]")

class BladeThermalModel:
    def __init__(self, parameters: BladeThermalParameters):
        parameters.validate(); self.p = parameters

    def heat_rates(self, T_gas_K, T_metal_K, T_coolant_K):
        if min(T_gas_K, T_metal_K, T_coolant_K) <= 0:
            raise ValueError("Températures absolues positives requises")
        p = self.p
        q_gas = p.gas_htc_W_m2K*p.gas_area_m2*(T_gas_K-T_metal_K)
        q_cool = p.coolant_htc_W_m2K*p.coolant_area_m2*(T_metal_K-T_coolant_K)
        q_rad = p.emissivity*p.stefan_boltzmann*p.gas_area_m2*(T_gas_K**4-T_metal_K**4)
        return {"q_gas_W": q_gas, "q_coolant_W": q_cool, "q_radiation_W": q_rad,
                "q_net_W": q_gas+q_rad-q_cool}

    def derivative(self, T_gas_K, T_metal_K, T_coolant_K):
        q = self.heat_rates(T_gas_K, T_metal_K, T_coolant_K)
        return q["q_net_W"]/(self.p.metal_mass_kg*self.p.metal_cp_J_kgK)
