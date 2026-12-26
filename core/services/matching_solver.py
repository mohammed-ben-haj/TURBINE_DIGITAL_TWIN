"""Coupled operating-point solver extracted from the model facade.

Algorithm, bounds, residual scaling and acceptance criteria intentionally
mirror the reference solver to preserve numerical behavior.
"""
from dataclasses import asdict
import math

def solve_coupled_operating_point(model, inputs, power_accessories_w=0.0):
    try:
        from scipy.optimize import least_squares
    except ImportError as exc:
        raise ImportError("scipy is required for coupled solve_matching=True") from exc
    base_air=float(inputs.air_flow_kg_s)
    fuel_air_ratio=float(inputs.fuel_flow_kg_s)/base_air
    scale_mass=max(base_air+inputs.fuel_flow_kg_s,1.0)
    scale_power=max(float(inputs.electrical_load_w),1.0e6)
    cache={}
    def evaluate_xy(x):
        key=(float(x[0]),float(x[1]))
        if key not in cache:
            from core.engineering_model import OperatingInputs
            trial=OperatingInputs(**{**asdict(inputs),"air_flow_kg_s":key[0],
              "fuel_flow_kg_s":key[0]*fuel_air_ratio,"shaft_speed_rpm":key[1]})
            cache[key]=model._evaluate(trial,power_accessories_w)
        return cache[key]
    def residuals(x):
        r=evaluate_xy(x)
        return [float(r["turbine"]["capacity_residual_kg_s"])/scale_mass,
                float(r["shaft"]["rotor_storage_rate_w"])/scale_power]
    x0=[base_air,float(inputs.shaft_speed_rpm)]
    lower=[0.50*base_air,0.50*model.shaft.nominal_speed]
    upper=[1.50*base_air,1.20*model.shaft.nominal_speed]
    opt=least_squares(residuals,x0,bounds=(lower,upper),x_scale="jac",
      ftol=1e-9,xtol=1e-9,gtol=1e-9,max_nfev=150)
    result=evaluate_xy(opt.x)
    mass_abs=abs(float(result["turbine"]["capacity_residual_kg_s"]))
    power_abs=abs(float(result["shaft"]["rotor_storage_rate_w"]))
    mass_rel=mass_abs/max(float(result["mass_balance"]["m_gas_kg_s"]),1e-12)
    power_rel=power_abs/max(float(inputs.electrical_load_w),1e6)
    audit_pass=result["validation"]["balance_audit"]["overall_status"]=="INTERNAL_CONSISTENCY_PASS"
    converged=bool(opt.success and mass_rel<=0.005 and power_rel<=0.01 and audit_pass)
    bound_tol=1e-4; active_bounds=[]
    for name,value,lo,hi in zip(("air_flow_kg_s","shaft_speed_rpm"),opt.x,lower,upper):
        if abs(float(value)-lo)<=bound_tol*max(abs(lo),1.0): active_bounds.append(name+":LOWER")
        if abs(float(value)-hi)<=bound_tol*max(abs(hi),1.0): active_bounds.append(name+":UPPER")
    result["matching_solver"]={
      "method":"SCIPY_LEAST_SQUARES_COUPLED_FLOW_AND_SHAFT_SPEED",
      "unknowns":["air_flow_kg_s","shaft_speed_rpm"],
      "constraints":["turbine_swallowing_capacity","steady_shaft_power_balance"],
      "fixed_conditions":["electrical_load_w","fuel_air_ratio","ambient_conditions"],
      "pressure_and_efficiency":"evaluated_from_component_models_or_loaded_maps_at_each_iteration",
      "bounds_air_flow_kg_s":[lower[0],upper[0]],"bounds_shaft_speed_rpm":[lower[1],upper[1]],
      "matched_air_flow_kg_s":float(opt.x[0]),"matched_fuel_flow_kg_s":float(opt.x[0]*fuel_air_ratio),
      "matched_shaft_speed_rpm":float(opt.x[1]),"capacity_residual_kg_s":mass_abs,
      "shaft_power_residual_w":power_abs,"capacity_residual_relative":mass_rel,
      "shaft_power_residual_relative_to_load":power_rel,"optimizer_success":bool(opt.success),
      "integrated_balance_audit_status":result["validation"]["balance_audit"]["overall_status"],
      "active_search_bounds":active_bounds,"boundary_solution_warning":bool(active_bounds),
      "optimizer_message":str(opt.message),"evaluations":int(opt.nfev),
      "status":"COUPLED_CLOSURE_CONVERGED_NOT_OEM_VALIDATED" if converged else "NO_ACCEPTABLE_COUPLED_CLOSURE",
      "calibration_warning":"Default Stodola reference and analytic component maps remain provisional until independent OEM/test data are supplied."}
    result["diagnostics"]["turbine_flow_matching_status"]=result["matching_solver"]["status"]
    return result
