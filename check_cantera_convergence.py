"""PFR cell-count sensitivity study; requires a working Cantera installation."""
import json
from physics.combustion_cantera import CanteraGRI30CRN, CanteraCombustionInput

def main():
    engine=CanteraGRI30CRN("gri30.yaml")
    base=dict(p_in_pa=5*101325,t_in_k=750,mass_flow_fuel_kg_s=0.5,mass_flow_air_kg_s=20,
              v_wsr_m3=0.045,v_pfr_m3=0.12,primary_air_fraction=0.30)
    results=[]
    for n in (8,16,32,64):
        r=engine.solve(CanteraCombustionInput(**base,pfr_cells=n))
        results.append({"cells":n,"T_wsr_K":r.t_wsr_k,"T_out_K":r.t_pfr_out_k,
                        "NOx_ppm_dry":r.nox_ppm_dry,"CO_ppm_dry":r.co_ppm_dry,
                        "tau_pfr_s":r.residence_time_pfr_s,
                        "element_balance_relative_error":r.element_balance_relative_error})
    print(json.dumps(results,indent=2))

if __name__ == "__main__":
    main()
