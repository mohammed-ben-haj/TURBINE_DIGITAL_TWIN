"""Run a small Cantera/GRI-Mech 3.0 smoke test and print the calculated CRN state."""
import json
from physics.combustion_cantera import CanteraGRI30CRN, CanteraCombustionInput


def main():
    engine=CanteraGRI30CRN("gri30.yaml")
    result=engine.solve(CanteraCombustionInput(
        p_in_pa=5.0*101325.0, t_in_k=750.0,
        mass_flow_fuel_kg_s=0.5, mass_flow_air_kg_s=20.0,
        v_wsr_m3=0.045, v_pfr_m3=0.12, pfr_cells=4,
        primary_air_fraction=0.30,
    ))
    print(json.dumps(result.to_dict(),indent=2,ensure_ascii=False))

if __name__ == "__main__":
    main()
