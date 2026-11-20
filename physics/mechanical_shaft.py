"""Bilan arbre/génératrice. Toutes les puissances sont en W et omega en rad/s."""
import math
from core.numeric_validation import require_finite

class MechanicalShaft:
    def __init__(self,inertia=450.0,nominal_speed=3000.0,eta_mech=0.99,eta_gen=0.985):
        values = (inertia, nominal_speed, eta_mech, eta_gen)
        require_finite(values, name="Paramètres arbre/rendements", message="Paramètres arbre/rendements non finis")
        if inertia<=0 or nominal_speed<=0 or not 0<eta_mech<=1 or not 0<eta_gen<=1:
            raise ValueError("Paramètres arbre/rendements invalides")
        self.inertia=float(inertia); self.nominal_speed=float(nominal_speed)
        self.eta_mech=float(eta_mech); self.eta_gen=float(eta_gen)
        self.SPEED_THRESHOLD_RPM=10.0

    def torque_balance(self,omega,power_turbine,power_compressor,electrical_load,power_accessories=0.0):
        vals=(omega,power_turbine,power_compressor,electrical_load,power_accessories)
        if not all(math.isfinite(float(v)) for v in vals) or min(power_turbine,power_compressor,electrical_load,power_accessories)<0 or omega < 0:
            raise ValueError("Puissances/vitesse non physiques")
        omega=float(omega); rpm=omega*60/(2*math.pi)
        shaft_turbine=self.eta_mech*float(power_turbine)
        shaft_available=shaft_turbine-float(power_compressor)-float(power_accessories)
        electrical_available=max(0.0,shaft_available)*self.eta_gen
        shaft_demand=max(0.0,float(electrical_load))/self.eta_gen
        # Pas de couple artificiellement nul à très basse vitesse: le modèle doit
        # conserver la dynamique de l'arbre, avec une borne numérique sur omega.
        net_torque=(shaft_available-shaft_demand)/max(omega,0.1)
        # La charge demandée reste appliquée au bilan dynamique; la capacité disponible
        # est rapportée séparément et ne doit jamais être confondue avec la consigne.
        return {"net_torque_nm":net_torque,"shaft_available_w":shaft_available,
                "shaft_demand_w":shaft_demand,"electrical_available_w":electrical_available,
                "electrical_load_requested_w":max(0.0,float(electrical_load)),
                "accessory_power_w":float(power_accessories),
                "electrical_shortfall_w":max(0.0,float(electrical_load)-electrical_available),
                "rotor_storage_rate_w":(shaft_available-shaft_demand)}

    def compute_speed_next(self,current_speed_rpm,power_turbine,power_compressor,power_load,dt,power_accessories=0.0):
        vals=(current_speed_rpm,power_turbine,power_compressor,power_load,dt,power_accessories)
        if not all(math.isfinite(float(v)) for v in vals) or current_speed_rpm < 0 or dt <= 0:
            raise ValueError("Vitesse, puissances ou pas de temps invalides")
        omega=max(0.1,float(current_speed_rpm)*2*math.pi/60)
        b=self.torque_balance(omega,power_turbine,power_compressor,power_load,power_accessories)
        # Exact integration of d(0.5*J*omega^2)/dt = P_net for constant
        # net shaft power over the step; avoids explicit-Euler energy drift.
        p_net=b['shaft_available_w']-b['shaft_demand_w']
        omega_sq_next=omega*omega+2.0*p_net*float(dt)/self.inertia
        next_omega=math.sqrt(omega_sq_next) if omega_sq_next > 0.0 else 0.0
        return next_omega*60/(2*math.pi),b['net_torque_nm']

    def estimate_starter_torque(self, speed_rpm, active=True,
                                torque_nm=15000.0, cutoff_fraction=0.20):
        """Optional starter-torque estimate; not connected to the steady-state run path.

        This helper is retained as an explicit extension point. Its default torque
        and cut-off are illustrative and must be replaced by starter OEM data
        before any start-sequence study. It is not used by the current CLI cycle.
        """
        vals = (float(speed_rpm), float(torque_nm), float(cutoff_fraction))
        if not all(math.isfinite(v) for v in vals):
            raise ValueError("Paramètres de démarreur non finis")
        speed, torque, cutoff = vals
        if speed < 0 or torque < 0 or not 0.0 <= cutoff <= 1.0:
            raise ValueError("Paramètres de démarreur hors domaine")
        return torque if active and speed < cutoff * self.nominal_speed else 0.0
