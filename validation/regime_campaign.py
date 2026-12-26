"""Multi-regime model campaign. Synthetic inputs are NOT plant validation data."""
from __future__ import annotations
from dataclasses import asdict
import json
from pathlib import Path
from core.engineering_model import V70EngineeringModel, OperatingInputs


def standard_regimes():
    """Declared screening points; operating limits are illustrative, not OEM limits."""
    rows=[]
    for name,load_mw,flow_scale,speed_scale in (
        ("low_load",2.0,0.65,0.70),
        ("part_load_1",3.0,0.80,0.82),
        ("part_load_2",4.0,0.90,0.92),
        ("nominal",5.0,1.00,1.00),
        ("high_load_1",6.0,1.05,1.02),
        ("high_load_2",7.0,1.10,1.05),
        ("high_load_3",8.0,1.15,1.08),
    ):
        rows.append((name, OperatingInputs(
            air_flow_kg_s=32.0*flow_scale,
            fuel_flow_kg_s=0.70*flow_scale,
            shaft_speed_rpm=9800.0*speed_scale,
            electrical_load_w=load_mw*1.0e6)))
    return rows


def run_regime_campaign(*, combustion_mode="reduced", solve_matching=True):
    model=V70EngineeringModel(combustion_mode=combustion_mode)
    results=[]
    for name,inputs in standard_regimes():
        try:
            result=model.run(inputs,solve_matching=solve_matching)
            solver=result.get("matching_solver",{})
            energy_audit=result["validation"]["component_energy_audit"]
            energy_residuals={k:v.get("residual_pct") for k,v in energy_audit.items()
                              if isinstance(v,dict) and v.get("residual_pct") is not None}
            results.append({
                "regime":name,"requested_load_mw":inputs.electrical_load_w/1e6,
                "status":solver.get("status","FIXED_INPUT_EVALUATED"),
                "matched_air_flow_kg_s":solver.get("matched_air_flow_kg_s"),
                "matched_speed_rpm":solver.get("matched_shaft_speed_rpm"),
                "active_search_bounds":solver.get("active_search_bounds",[]),
                "boundary_solution_warning":solver.get("boundary_solution_warning",False),
                "capacity_residual_relative":solver.get("capacity_residual_relative",result["turbine"]["capacity_residual_pct"]/100.0),
                "capacity_residual_kg_s":result["turbine"]["capacity_residual_kg_s"],
                "capacity_residual_pct":result["turbine"]["capacity_residual_pct"],
                "shaft_power_residual_w":solver.get("shaft_power_residual_w",result["validation"]["balance_audit"]["shaft"]["residual_w"]),
                "mass_balance_status":result["validation"]["balance_audit"]["mass"]["status"],
                "shaft_balance_status":result["validation"]["balance_audit"]["shaft"]["status"],
                "combustion_energy_residual_pct":result["validation"]["component_energy_audit"].get("combustor",{}).get("residual_pct"),
                "cooling_energy_residual_pct":result["validation"]["component_energy_audit"].get("cooling_mixing",{}).get("residual_pct"),
                "cooling_bleed_model_status":result["diagnostics"].get("cooling_bleed_model_status"),
                "cooling_bleed_flow_kg_s":result["mass_balance"].get("m_bleed"),
                "component_energy_closure_status":energy_audit.get("numerical_closure_status", "NOT_AVAILABLE"),
                "component_energy_residuals_pct":energy_residuals,
                "max_component_energy_residual_pct":max(energy_residuals.values(), default=None),
                "compressor_map_source":result["compressor"]["map_source"],
                "turbine_map_source":result["turbine"]["map_source"],
                "experimental_validation":"NOT_PERFORMED_NO_PLANT_DATA",
            })
        except Exception as exc:
            results.append({"regime":name,"requested_load_mw":inputs.electrical_load_w/1e6,
                            "status":"MODEL_EVALUATION_ERROR","error_type":type(exc).__name__,
                            "error":str(exc),"experimental_validation":"NOT_PERFORMED_NO_PLANT_DATA"})
    return {
        "version":"7.8-REV6",
        "campaign_type":"SYNTHETIC_MODEL_REGIME_SWEEP_NOT_EXPERIMENTAL_VALIDATION",
        "combustion_mode":combustion_mode,
        "matching_enabled":bool(solve_matching),
        "n_regimes":len(results),
        "n_converged":sum(r.get("status")=="COUPLED_CLOSURE_CONVERGED_NOT_OEM_VALIDATED" for r in results),
        "n_boundary_solutions":sum(bool(r.get("boundary_solution_warning")) for r in results),
        "n_converged_boundary_solutions":sum(r.get("status")=="COUPLED_CLOSURE_CONVERGED_NOT_OEM_VALIDATED" and bool(r.get("boundary_solution_warning")) for r in results),
        "n_nonconverged_boundary_attempts":sum(r.get("status")!="COUPLED_CLOSURE_CONVERGED_NOT_OEM_VALIDATED" and bool(r.get("boundary_solution_warning")) for r in results),
        "n_errors":sum(r.get("status")=="MODEL_EVALUATION_ERROR" for r in results),
        "results":results,
        "limitations":["No OEM maps or plant measurements supplied.",
                        "The low/partial-load matching solver may correctly report no bounded solution.",
                        "Passing model balance checks is not experimental validation."],
    }


def write_campaign(path, *, combustion_mode="reduced", solve_matching=True):
    report=run_regime_campaign(combustion_mode=combustion_mode,solve_matching=solve_matching)
    Path(path).write_text(json.dumps(report,indent=2,ensure_ascii=False),encoding="utf-8")
    return report
