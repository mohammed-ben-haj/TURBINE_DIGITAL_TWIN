import math
from core.numeric_validation import require_finite
from physics.thermodynamics import FluidThermodynamics as Thermo

class Compressor:
    """Compresseur à carte analytique illustrative ; à remplacer/calibrer par carte constructeur."""
    def __init__(self,pressure_ratio=15.0,efficiency=0.86,speed_nominal=3000.0,air_flow_nominal=120.0,performance_map=None,surge_line=None):
        self.pr=float(pressure_ratio); self.eff=float(efficiency)
        self.speed_nominal=float(speed_nominal); self.air_flow_nominal=float(air_flow_nominal)
        self.performance_map=performance_map; self.surge_line=surge_line
        values=(self.pr,self.eff,self.speed_nominal,self.air_flow_nominal)
        require_finite(values, name="Paramètres compresseur", message="Paramètres compresseur non finis")
        if self.pr<=1 or not 0<self.eff<=1 or self.speed_nominal<=0 or self.air_flow_nominal<=0: raise ValueError("Paramètres compresseur invalides")

    def _get_map_performance(self,N_corr_rel,m_corr_rel):
        n=float(N_corr_rel); m=float(m_corr_rel)
        if not (0.2 <= n <= 1.15 and 0.1 <= m <= 1.2):
            raise ValueError("Operating point outside illustrative compressor-map domain; no clipping/extrapolation is permitted")
        # Illustrative compressor characteristic: at fixed corrected speed,
        # pressure ratio decreases with increasing corrected flow (surge-to-choke direction).
        pr=1.0+(self.pr-1.0)*(n**2.1)*(1.2-0.2*m)
        eta=self.eff*(1.0-0.35*(m-n)**2)*(0.7+0.3*n)
        if not math.isfinite(eta) or not 0.50 <= eta <= 0.92:
            raise ValueError("Illustrative compressor map produced efficiency outside [0.50, 0.92]")
        return pr,eta

    def compute(self,T_amb=288.15,P_amb=101325.0,m_air_in=120.0,degradation_factor=1.0,speed_rpm=3000.0,*,allow_nominal_fallback=True):
        inputs=(T_amb,P_amb,m_air_in,speed_rpm)
        require_finite(inputs, name="Conditions compresseur", message="Conditions compresseur non finies")
        if T_amb<=0 or P_amb<=0 or m_air_in<0 or speed_rpm<0: raise ValueError("Conditions compresseur invalides")
        if isinstance(degradation_factor, dict):
            deg_eff = float(degradation_factor.get("efficiency_factor", 1.0))
            deg_flow = float(degradation_factor.get("flow_capacity_factor", 1.0))
        else:
            deg_eff = float(degradation_factor)
            deg_flow = float(degradation_factor)
        if not all(math.isfinite(v) and 0.0 < v <= 1.0 for v in (deg_eff, deg_flow)):
            raise ValueError("Compressor degradation factors must be finite and in (0, 1]")
        deg=deg_eff
        theta=T_amb/288.15; delta=P_amb/101325.0  # Changement de 298.15 à 288.15 K (ISO)
        n_corr=(speed_rpm/self.speed_nominal)/math.sqrt(theta)
        m_corr=(m_air_in*math.sqrt(theta)/delta)/(self.air_flow_nominal * deg_flow)
        map_fallback_reason=None
        if self.performance_map:
            try:
                pr_map,eta_map=self.performance_map.evaluate(n_corr,m_corr)
                if not (math.isfinite(float(pr_map)) and math.isfinite(float(eta_map))):
                    raise ValueError("Non-finite map interpolation")
                map_domain_status="MEASURED_MAP_HULL"
            except (ValueError, FloatingPointError) as exc:
                # Never extrapolate a measured map. Legacy mode can use the explicitly
                # declared nominal point; qualification mode fails closed.
                if not allow_nominal_fallback:
                    raise ValueError(f"Measured compressor map domain failure: {exc}") from exc
                map_fallback_reason=str(exc)
                pr_map,eta_map=self.pr,self.eff
                map_domain_status="FALLBACK_NOMINAL_NO_MAP_EXTRAPOLATION"
        else:
            pr_map,eta_map=self._get_map_performance(n_corr,m_corr)
            map_domain_status="ILLUSTRATIVE_DOMAIN_ONLY"
        pr_actual=pr_map*(0.95+0.05*deg)
        eta_actual=eta_map*deg
        if not math.isfinite(pr_actual) or pr_actual <= 1.0 or not math.isfinite(eta_actual) or not 0.0 < eta_actual <= 1.0:
            raise ValueError("Carte compresseur/degradation: PR ou rendement non physique")
        # Les limites empiriques ne s'appliquent qu'à la carte analytique illustrative.
        if self.performance_map is None and not 0.50 <= eta_actual <= 0.92:
            raise ValueError("Illustrative compressor efficiency outside declared validity interval")
        
        # Compression isentropique cohérente avec Cp_air(T) variable.
        T2_is=Thermo.temp_from_entropy_air(T_amb,pr_actual)
        h1=Thermo.enthalpy_air(T_amb)
        h2is=Thermo.enthalpy_air(T2_is)
        h2=h1+(h2is-h1)/eta_actual
        T2=Thermo.temp_from_enthalpy_air(h2,T_guess=T2_is)

        power=max(0.0,m_air_in*(h2-h1))
        return {"T2":T2,"T2_is":T2_is,"P2":P_amb*pr_actual,"power_consumed":power,
                "specific_work_j_kg":h2-h1,"pr_actual":pr_actual,"eff_actual":eta_actual,
                "m_corr_rel":m_corr,"N_corr_rel":n_corr,
                "map_source":getattr(self.performance_map, "source", "ILLUSTRATIVE_ANALYTIC") if self.performance_map else "ILLUSTRATIVE_ANALYTIC",
                "map_interpolation_method":getattr(self.performance_map, "interpolation_method", "ANALYTIC_OR_LINEAR"),
                "map_domain_status":map_domain_status,
                "map_fallback_reason":map_fallback_reason,
                "surge_margin_pct":(self.surge_line.margin(pr_actual,m_corr) if self.surge_line else None),
                "surge_status":"CALCULATED_FROM_SUPPLIED_LINE" if self.surge_line and self.surge_line.margin(pr_actual,m_corr) is not None else "UNAVAILABLE_NO_VALID_SURGE_LINE"}
