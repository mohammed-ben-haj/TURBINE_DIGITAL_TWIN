"""Cooling bleed mass balance and optional compressible-orifice estimator.

The default fixed ratio remains a demonstration assumption. The integrated
orifice/network modes require identified Cd, effective areas, gas properties
and branch pressure/temperature measurements. They are never auto-enabled.
"""
import math
from physics.thermodynamics import FluidThermodynamics as Thermo

class CoolingBleed:
    def __init__(self, bleed_ratio=0.05):
        if not math.isfinite(float(bleed_ratio)) or not 0 <= bleed_ratio < 0.5:
            raise ValueError("bleed_ratio invalide")
        self.bleed_ratio=float(bleed_ratio)

    @staticmethod
    def orifice_mass_flow(*, upstream_pressure_pa, downstream_pressure_pa,
                          upstream_temperature_k, discharge_coefficient,
                          area_m2, gamma=1.4, specific_gas_constant=287.05):
        """Ideal-gas compressible orifice flow [kg/s], including choking.

        This is a first-order restriction model, not a calibrated cooling-network
        model. Inputs must represent the actual bleed take-off and destination.
        """
        vals=(upstream_pressure_pa,downstream_pressure_pa,upstream_temperature_k,
              discharge_coefficient,area_m2,gamma,specific_gas_constant)
        if not all(math.isfinite(float(v)) for v in vals):
            raise ValueError("Orifice inputs must be finite")
        pu,pd,T,cd,A,g,R=map(float,vals)
        if pu<=0 or pd<0 or T<=0 or not 0<cd<=1 or A<=0 or g<=1 or R<=0:
            raise ValueError("Invalid compressible-orifice parameters")
        if pd>=pu:
            return {"mass_flow_kg_s":0.0,"flow_regime":"NO_FORWARD_PRESSURE_DIFFERENCE",
                    "critical_pressure_ratio":(2/(g+1))**(g/(g-1))}
        critical=(2/(g+1))**(g/(g-1))
        ratio=pd/pu
        if ratio<=critical:
            factor=math.sqrt(g/R/T)*(2/(g+1))**((g+1)/(2*(g-1)))
            regime="CHOKED"
        else:
            term=(2*g/(R*T*(g-1)))*(ratio**(2/g)-ratio**((g+1)/g))
            factor=math.sqrt(max(0.0,term))
            regime="SUBSONIC"
        mdot=cd*A*pu*factor
        if not math.isfinite(mdot): raise ArithmeticError("Non-finite orifice mass flow")
        return {"mass_flow_kg_s":mdot,"flow_regime":regime,
                "critical_pressure_ratio":critical,"pressure_ratio":ratio,
                "model_status":"IDEAL_GAS_ORIFICE_UNCALIBRATED"}

    def compute_mass_balance(self,m_air_total,m_fuel,*,mode="fixed_fraction",
                             upstream_pressure_pa=None,downstream_pressure_pa=None,
                             upstream_temperature_k=None,discharge_coefficient=None,
                             area_m2=None,gamma=1.4,specific_gas_constant=287.05,
                             branches=None,max_bleed_fraction=0.45):
        """Close the compressor/combustor/cooling/turbine mass network.

        ``orifice`` uses one equivalent restriction; ``network`` sums measured
        parallel branches. Both remain ideal-gas restriction approximations.
        """
        if not all(math.isfinite(float(v)) for v in (m_air_total,m_fuel)) or m_air_total<=0 or m_fuel<0:
            raise ValueError("Air/fuel flows must be finite; air flow > 0 and fuel flow >= 0")
        mode=str(mode).lower()
        if mode=="fixed_fraction":
            m_bleed=float(m_air_total)*self.bleed_ratio
            details={"bleed_model_status":"FIXED_FRACTION_DEMONSTRATION_NOT_PRESSURE_GOVERNED",
                     "flow_regime":"NOT_APPLICABLE"}
        elif mode in {"orifice", "network"}:
            if mode=="orifice":
                required=(upstream_pressure_pa,downstream_pressure_pa,upstream_temperature_k,
                          discharge_coefficient,area_m2)
                if any(v is None for v in required):
                    raise ValueError("orifice mode requires upstream/downstream pressure, upstream temperature, Cd and area")
                branch_results=[self.orifice_mass_flow(upstream_pressure_pa=upstream_pressure_pa,
                    downstream_pressure_pa=downstream_pressure_pa,
                    upstream_temperature_k=upstream_temperature_k,
                    discharge_coefficient=discharge_coefficient,area_m2=area_m2,
                    gamma=gamma,specific_gas_constant=specific_gas_constant)]
                branch_results[0]["upstream_temperature_k"]=float(upstream_temperature_k)
                model_status="PRESSURE_GOVERNED_SINGLE_EQUIVALENT_ORIFICE_UNCALIBRATED"
            else:
                if not isinstance(branches,(list,tuple)) or not branches:
                    raise ValueError("network mode requires one or more measured cooling branch definitions")
                branch_results=[]
                for index,branch in enumerate(branches):
                    if not isinstance(branch,dict):
                        raise ValueError(f"Cooling branch {index} must be a mapping")
                    required=("upstream_pressure_pa","downstream_pressure_pa","upstream_temperature_k",
                              "discharge_coefficient","area_m2")
                    if any(k not in branch or branch[k] is None for k in required):
                        raise ValueError(f"Cooling branch {index} missing one of {required}")
                    result=self.orifice_mass_flow(upstream_pressure_pa=branch["upstream_pressure_pa"],
                        downstream_pressure_pa=branch["downstream_pressure_pa"],
                        upstream_temperature_k=branch["upstream_temperature_k"],
                        discharge_coefficient=branch["discharge_coefficient"],area_m2=branch["area_m2"],
                        gamma=branch.get("gamma",gamma),
                        specific_gas_constant=branch.get("specific_gas_constant",specific_gas_constant))
                    result["branch_id"]=str(branch.get("branch_id",f"branch_{index+1}"))
                    result["upstream_temperature_k"]=float(branch["upstream_temperature_k"])
                    branch_results.append(result)
                model_status="PRESSURE_GOVERNED_MULTI_BRANCH_ORIFICE_NETWORK_UNCALIBRATED"
            m_bleed=sum(float(x["mass_flow_kg_s"]) for x in branch_results)
            cooling_enthalpy_rate=sum(float(x["mass_flow_kg_s"])*Thermo.enthalpy_air(x["upstream_temperature_k"]) for x in branch_results)
            effective_cooling_temperature=(Thermo.temp_from_enthalpy_air(cooling_enthalpy_rate/m_bleed)
                                            if m_bleed>0 else None)
            details={"branch_results":branch_results,
                     "branch_count":len(branch_results),
                     "cooling_air_effective_temperature_k":effective_cooling_temperature,
                     "flow_regime":"MULTI_BRANCH" if mode=="network" else branch_results[0]["flow_regime"],
                     "model_status":"IDEAL_GAS_ORIFICE_UNCALIBRATED",
                     "bleed_model_status":model_status}
            if not 0.0 < float(max_bleed_fraction) < 1.0:
                raise ValueError("max_bleed_fraction must be in (0,1)")
            if m_bleed>float(m_air_total)*float(max_bleed_fraction):
                raise ValueError("Calculated cooling bleed exceeds configured maximum fraction of compressor flow")
        else:
            raise ValueError("cooling bleed mode must be fixed_fraction, orifice or network")
        if m_bleed<0 or m_bleed>=m_air_total:
            raise ValueError("Cooling bleed must be non-negative and smaller than compressor air flow")
        m_air_comb=float(m_air_total)-m_bleed
        m_gas_total=m_air_comb+float(m_fuel)+m_bleed
        residual=float(m_air_total)+float(m_fuel)-m_gas_total
        if abs(residual)>max(1e-10,1e-10*m_gas_total):
            raise ArithmeticError("Cooling network mass balance not closed")
        return {'m_air_total_kg_s':float(m_air_total),'m_air_comb':m_air_comb,
                'm_bleed':m_bleed,'m_fuel_kg_s':float(m_fuel),'m_gas_total':m_gas_total,
                'mass_residual_kg_s':residual,**details}
