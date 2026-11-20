"""Modèle de dommage Miner + Larson-Miller/Coffin-Manson.
Les paramètres par défaut sont explicitement des hypothèses de démonstration, non des
propriétés certifiées. Fournir des données matériau/essais avant usage de maintenance.
"""
import math

class LifeConsumptionModel:
    def __init__(self,design_life_hours=100000.0,T3_design_k=1373.15,C_constant=20.0,
                 E_modulus=190e9,reference_stress_mpa=120.0,reference_life_hours=None,
                 lmp_stress_slope=3800.0,centrifugal_stress_mpa_at_rated=25.0,
                 rated_speed_rpm=3000.0,stress_exponent=1.5,epsilon_f=0.35,coffin_manson_c=-0.58,
                 material_name="UNSPECIFIED_DEMONSTRATION_MATERIAL",calibrated=False):
        numeric = (design_life_hours,T3_design_k,C_constant,E_modulus,reference_stress_mpa,
                   lmp_stress_slope,centrifugal_stress_mpa_at_rated,rated_speed_rpm,
                   stress_exponent,epsilon_f,coffin_manson_c)
        if not all(math.isfinite(float(v)) for v in numeric):
            raise ValueError("Paramètres matériau non finis")
        if min(design_life_hours,T3_design_k,E_modulus,reference_stress_mpa,rated_speed_rpm)<=0:
            raise ValueError("Paramètres matériau invalides")
        self.design_life_hours=float(design_life_hours); self.T3_design_k=float(T3_design_k)
        self.C=float(C_constant); self.E=float(E_modulus); self.reference_stress_mpa=float(reference_stress_mpa)
        self.reference_life_hours=float(reference_life_hours or design_life_hours)
        self.lmp_stress_slope=float(lmp_stress_slope); self.centrifugal_stress=float(centrifugal_stress_mpa_at_rated)
        self.rated_speed=float(rated_speed_rpm); self.stress_exponent=float(stress_exponent)
        self.epsilon_f=float(epsilon_f); self.coffin_c=float(coffin_manson_c)
        self.material_name=str(material_name); self.calibrated=bool(calibrated)
        if (not math.isfinite(self.reference_life_hours) or self.epsilon_f<=0 or self.coffin_c>=0
                or self.reference_life_hours<=0 or self.stress_exponent<=0
                or self.lmp_stress_slope<0 or self.centrifugal_stress<0):
            raise ValueError("Paramètres fatigue/fluage invalides")
        self.cumulative_eoh=0.0; self.D_creep_total=0.0; self.D_fatigue_total=0.0
        # LMP de référence dérivé de la durée de vie de référence au point de calibration.
        self._lmp_ref=self.T3_design_k*(self.C+math.log10(self.reference_life_hours))

    @classmethod
    def from_config(cls,config_path=None):
        """Construit le modèle depuis material_model; les valeurs restent non calibrées par défaut."""
        import yaml
        from pathlib import Path
        path=Path(config_path) if config_path else Path(__file__).resolve().parents[1]/"config"/"engineering.yaml"
        data=yaml.safe_load(path.read_text(encoding="utf-8")) or {}
        m=data.get("material_model", data.get("materials", {}))
        return cls(design_life_hours=float(m.get("design_life_hours",100000.0)),
            T3_design_k=float(m.get("reference_temperature_k",1373.15)),
            C_constant=float(m.get("larson_miller_C",20.0)),
            E_modulus=float(m.get("elastic_modulus_pa",190e9)),
            reference_stress_mpa=float(m.get("reference_stress_mpa",120.0)),
            reference_life_hours=float(m.get("reference_life_hours",100000.0)),
            lmp_stress_slope=float(m.get("lmp_stress_slope",3800.0)),
            centrifugal_stress_mpa_at_rated=float(m.get("centrifugal_stress_mpa_at_rated",25.0)),
            rated_speed_rpm=float(m.get("rated_speed_rpm",3000.0)),
            epsilon_f=float(m.get("epsilon_f",0.35)),coffin_manson_c=float(m.get("coffin_manson_c",-0.58)),
            material_name=m.get("material_name",m.get("default_alloy","UNSPECIFIED_DEMONSTRATION_MATERIAL")),
            calibrated=bool(m.get("calibrated",False)) and not bool(m.get("calibration_data_required",True)))

    def compute_creep_life_hours(self,T_metal_k,stress_mpa):
        if not all(math.isfinite(float(v)) for v in (T_metal_k, stress_mpa)) or T_metal_k<=0 or stress_mpa<0:
            raise ValueError("Température métal/contrainte non finie ou non physique")
        if T_metal_k<600.0 or stress_mpa==0: return float('inf')
        lmp=self._lmp_ref-self.lmp_stress_slope*math.log10(stress_mpa/self.reference_stress_mpa)
        log10_tr=(lmp/T_metal_k)-self.C
        return 10.0**max(-8.0,min(12.0,log10_tr))

    def _stress(self,load_fraction,speed_rpm):
        load=max(0.0,min(1.2,float(load_fraction)))
        speed=max(0.0,float(speed_rpm))
        return (self.reference_stress_mpa*load**self.stress_exponent +
                self.centrifugal_stress*(speed/self.rated_speed)**2)

    def compute_damage_rate(self,T3_actual_k,load_fraction=1.0,speed_rpm=3000.0):
        if not all(math.isfinite(float(v)) for v in (T3_actual_k, load_fraction, speed_rpm)) or T3_actual_k<=0 or speed_rpm<0:
            raise ValueError("Entrées de dommage non finies ou non physiques")
        if T3_actual_k<=300: return 0.0
        stress=self._stress(load_fraction,speed_rpm)
        tr_design=self.compute_creep_life_hours(self.T3_design_k,self.reference_stress_mpa)
        tr_actual=self.compute_creep_life_hours(T3_actual_k,stress)
        return max(0.0,tr_design/max(tr_actual,1e-12))

    def update_life_consumption(self,T3_actual_k,dt_seconds,load_fraction=1.0,is_transient_cycle=False,speed_rpm=3000.0,metal_temperature_k=None,strain_range=None):
        values = (T3_actual_k, dt_seconds, load_fraction, speed_rpm)
        if not all(math.isfinite(float(v)) for v in values) or dt_seconds<0 or speed_rpm<0 or T3_actual_k<=0:
            raise ValueError("Entrées de consommation de vie invalides")
        Tmetal=float(metal_temperature_k if metal_temperature_k is not None else T3_actual_k)
        if not math.isfinite(Tmetal) or Tmetal<=0:
            raise ValueError("Température métal invalide")
        stress=self._stress(load_fraction,speed_rpm)
        tr=self.compute_creep_life_hours(Tmetal,stress)
        self.D_creep_total += (dt_seconds/3600.0)/tr if math.isfinite(tr) and tr>0 else 0.0
        if is_transient_cycle:
            # La plage de déformation doit idéalement provenir d'une analyse thermomécanique.
            de=float(strain_range) if strain_range is not None else ((stress*1e6/self.E)+0.002*(T3_actual_k/1400.0)**2)
            if de<=0 or not math.isfinite(de): raise ValueError("Plage de déformation invalide")
            Nf=0.5*(max(de,1e-12)/(2*self.epsilon_f))**(1.0/self.coffin_c)
            self.D_fatigue_total += 1.0/max(1.0,Nf)
        acc=self.compute_damage_rate(Tmetal,load_fraction,speed_rpm)
        eoh=(dt_seconds/3600.0)*acc; self.cumulative_eoh+=eoh
        D=min(1.0,self.D_creep_total+self.D_fatigue_total)
        eoh_fraction=min(1.0,self.cumulative_eoh/self.design_life_hours)
        consumed=max(D,eoh_fraction)
        rul_damage=max(0.0,self.design_life_hours*(1.0-D))
        rul_eoh=max(0.0,self.design_life_hours-self.cumulative_eoh)
        return {"acceleration_factor":float(acc),"eoh_added_seconds":float(eoh*3600.0),
                "cumulative_eoh_hours":float(self.cumulative_eoh),"D_creep_total":float(self.D_creep_total),
                "D_fatigue_total":float(self.D_fatigue_total),"consumed_life_pct":float(consumed*100.0),
                "rul_hours":float(min(rul_damage,rul_eoh)),"material_name":self.material_name,
                "calibration_status":"CALIBRATED" if self.calibrated else "ILLUSTRATIVE_UNCALIBRATED"}
