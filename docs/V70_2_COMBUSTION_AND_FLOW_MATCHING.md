# V70.2 — combustion kinetics and compressor/turbine flow matching

## 1. Combustion: actual Cantera / GRI-Mech 3.0 path

`physics/combustion_cantera.py` is a real Cantera implementation. It loads `gri30.yaml`, checks for CH4, CO and NO species, computes the stoichiometric air/fuel ratio from the configured natural-gas and oxidizer compositions, and derives the equivalence ratio from the supplied mass flows.

The combustor is represented as:

1. A constant-pressure, adiabatic WSR (`IdealGasConstPressureReactor`) for the primary zone.
2. A hot-started reacting branch. The HP equilibrium state is used only as a numerical ignition seed; it is not an external continuous heat source. The open reactor is then integrated to steady state.
3. A PFR approximation made of 20 constant-pressure CSTR cells. Dilution air is injected progressively across these cells. Residence times are computed from reactor inventory divided by actual mass flow, not from a fixed empirical formula.
4. Cooling bleed air is mixed downstream with the combustion products using Cantera mass fractions and enthalpy conservation before turbine expansion.
5. CO, NO and NO2 are extracted from Cantera species mole fractions on a dry basis. The 15% dry-O2 correction uses the calculated dry exhaust O2. No empirical CO/NOx correlation or fixed temperature drop is used in this mode.

`ReducedOrderCRNEngine` remains available only with `combustion_mode='reduced'` for fast screening and legacy comparison. It is not named or aliased as a Cantera engine.

### Important scientific limits

- GRI-Mech 3.0 is an actual detailed gas-phase mechanism, but it is not a universal gas-turbine mechanism. Cantera's mechanism example warns that it should be used with caution. The V70 demo pressure is about 11.7 atm, above the commonly cited 10 atm upper range. The implementation emits a warning instead of hiding this extrapolation.
- A WSR + CSTR cascade is a reduced reactor-network model, not a 3D combustor CFD model. The result depends on the primary-air split, volumes, number of cells, heat-loss assumptions, pressure losses and inlet boundary conditions.
- No wall heat loss, liner cooling distribution, flame stabilization hardware, nonuniform mixing, radiation model or residence-time distribution is currently calibrated. These must be identified from combustor geometry/test data.
- GRI-Mech NOx/CO predictions are mechanism- and operating-range-dependent; they are not emissions certification values.

## 2. Flow continuity and cooling-air accounting

The mass accounting is now explicit:

- compressor air: `m_air_total`
- combustor primary air: `m_air_comb * primary_air_fraction`
- combustor dilution air: `m_air_comb * (1 - primary_air_fraction)`
- combustor products before turbine cooling: `m_air_comb + m_fuel`
- compressor bleed: `m_bleed`
- turbine inlet after bleed reinjection: `m_air_comb + m_fuel + m_bleed = m_air_total + m_fuel`

The cooling bleed is no longer simply counted in mass while its temperature is ignored. It is mixed at its compressor-discharge temperature with hot products through a Cantera enthalpy balance in Cantera mode. Reduced mode uses the project's documented reduced Cp correlations and is labelled accordingly.

## 3. Stodola reference correction

The old turbine capacity coefficient was hard-coded from a 120 kg/s reference point. That reference was inconsistent with the V70 demonstration point (32 kg/s air + 0.7 kg/s fuel). This caused the reported capacity of approximately 96.4 kg/s versus approximately 32.7 kg/s actual flow.

The coefficient is now derived from an explicit Stodola reference point:

`m_ref, T3_ref, P3_ref, P4_ref`

The default reference is 32.7 kg/s at 1400 K and the V70 demonstration pressure conditions. This removes the unrelated 120 kg/s assumption and produces a capacity check near the V70 design demonstration point.

**This is a demo normalization, not OEM calibration.** It is intentionally marked `V70_DEMO_DESIGN_POINT_NOT_OEM`. A real match requires a measured or OEM turbine swallowing-capacity reference (or throat area/discharge coefficient plus a validated flow model), plus compressor maps and operating measurements.

## 4. Matching solver

`V70EngineeringModel.run(inputs, solve_matching=True)` uses `scipy.optimize.least_squares` to vary compressor air flow within [0.65, 1.35] times the supplied flow while preserving the specified fuel/air ratio. For each trial it recalculates compressor performance, combustion, cooling mixing and turbine capacity. It returns a matched flow only if a root is bracketed. The bounded nonlinear least-squares solver checks the coupled flow/speed residuals; convergence is a numerical matching result, not independent physical validation.

The matching residual is:

`R_m = m_turbine_actual - m_turbine_swallowing_capacity`

The current model still uses an illustrative analytic compressor map and a demo-normalized Stodola reference unless measured/OEM data are supplied. Therefore a converged numerical root is a model-level closure, not experimental validation.

## 5. Runtime and verification status

Install dependencies:

```bash
python -m pip install -r requirements.txt
```

Run actual GRI-Mech 3.0 combustion and fixed-flow model:

```bash
python main.py --combustion-mode cantera
```

Run the optional flow-matching solve:

```bash
python main.py --combustion-mode cantera --solve-matching
```

Run the legacy reduced model for fast regression tests only:

```bash
python main.py --combustion-mode reduced --solve-matching
pytest
```

Cantera is a required dependency for the default mode. If it is missing, the program fails with a clear installation error and does not silently fall back to empirical emissions. In the development container used to assemble this revision, package installation was blocked by unavailable network access; consequently, the Cantera reactor network has been implemented against the documented Cantera API but could not be executed in this environment. The reduced-order regression suite can still be executed locally. A dedicated Cantera run is mandatory before treating the detailed chemistry path as runtime-verified.
