"""Common corrected-coordinate convention for compressor/turbine maps.

Coordinates are relative to explicitly declared map reference conditions:
Ncorr/Nref = (N/Nref)*sqrt(Tref/Tin)
Wcorr/Wref = (W/Wref)*sqrt(Tin/Tref)*(Pref/Pin).
OEM map documentation takes precedence if it uses another convention.
"""
import math

def corrected_map_coordinates(*, speed_rpm, speed_reference_rpm, inlet_temperature_k,
                               reference_temperature_k, mass_flow_kg_s,
                               reference_mass_flow_kg_s, inlet_pressure_pa,
                               reference_pressure_pa):
    vals=(speed_rpm,speed_reference_rpm,inlet_temperature_k,reference_temperature_k,
          mass_flow_kg_s,reference_mass_flow_kg_s,inlet_pressure_pa,reference_pressure_pa)
    if not all(math.isfinite(float(v)) for v in vals):
        raise ValueError("Corrected-map inputs must be finite")
    if min(float(speed_reference_rpm),float(inlet_temperature_k),float(reference_temperature_k),
           float(reference_mass_flow_kg_s),float(inlet_pressure_pa),float(reference_pressure_pa))<=0 or mass_flow_kg_s<0 or speed_rpm<0:
        raise ValueError("Corrected-map reference conditions and absolute states must be positive")
    theta=float(inlet_temperature_k)/float(reference_temperature_k)
    n_rel=(float(speed_rpm)/float(speed_reference_rpm))/math.sqrt(theta)
    flow_rel=(float(mass_flow_kg_s)/float(reference_mass_flow_kg_s))*math.sqrt(theta)*(float(reference_pressure_pa)/float(inlet_pressure_pa))
    return {"speed_corr_rel":n_rel,"flow_corr_rel":flow_rel}
