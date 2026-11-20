# V7.2 — Experimental & Physical Validation

## Purpose and status
V7.2 adds validation tools and traceable evidence registers. It does **not** claim OEM calibration, plant validation or industrial qualification. No SMART-GTPP columns are silently converted into unavailable internal gas-path states.

## 1. Thermodynamic reference comparison
`validation_v72/thermo_reference.py` compares the project's dry-air Cp and relative enthalpy correlations with an independently coded NASA-7 ideal-gas mixture (79 mol% N2 / 21 mol% O2), over 200–1000 K. This is a transparent property cross-check, not a real-gas, combustion-products or OEM reference. A discrepancy is reported, not auto-corrected.

## 2. Compressor and turbine maps
Existing `calibration/map_calibration.py` accepts measured/OEM CSV maps and refuses interpolation outside the convex hull. Use the templates under `templates/experimental_data/` only after replacing every placeholder with traceable source data. Preserve the map's reference conditions, units, corrected-coordinate convention, test ID, uncertainty and provenance. Split training and holdout points by test campaign / speed line where possible; do not randomly split neighboring interpolated points.

Compressor columns: `corrected_speed_rel, corrected_flow_rel, pressure_ratio, efficiency`.
Turbine columns: `corrected_speed_rel, expansion_pressure_ratio, corrected_flow_rel, efficiency`.

## 3. Independent balance validation
`validation_v72/experimental_validation.py` computes independent holdout prediction metrics and row-wise mass/energy residuals. Acceptance limits must be defined before evaluation from measurement uncertainty, OEM tolerances and the engineering use case. A residual calculation alone is not proof of closure.

## 4. Multi-regime validation
The existing `scripts_run_regime_campaign.py` is a synthetic numerical screening campaign. It is useful for solver robustness only. Plant multi-regime validation requires measured points covering start-up, steady-state loads, ramps and ambient conditions, with operating state labels and synchronized channels. SMART-GTPP has no timestamp and cannot provide chronological or transient validation.

## 5. Uncertainty budget
`validation_v72/uncertainty.py` supplies Monte-Carlo propagation for user-declared input distributions and central-difference local sensitivity. The current implementation assumes independent normal input uncertainties. Correlations, calibration certificates, drift, resolution, bias and model-form uncertainty must be added when known. Never interpret defaults as sensor specifications.

## 6. Component traceability
`validation_v72/component_record.py` creates a per-component register with SHA-256 hashes for supplied evidence. Evidence attachment does not set a component to validated. Reviewer, date, acceptance criteria and limitations must be completed by a competent engineer.

## 7. Run

```bash
python -m pip install -r requirements.txt
python scripts_run_v72_validation.py
python -m pytest -q
```

Optional validation calls from Python:

```python
from validation_v72.experimental_validation import validate_prediction_holdout, validate_balance_csv
from validation_v72.uncertainty import propagate_uncertainty, local_sensitivity
```

## Required external evidence before industrial claims
- Official SMART-GTPP data dictionary and sensor locations/units.
- OEM compressor/turbine maps and design/reference conditions.
- Independent measured component states and mass/energy flows.
- Timestamped synchronized SCADA covering multiple stable regimes and transients.
- Sensor calibration certificates, accuracy, range, resolution, drift and uncertainty correlations.
- Independent review and documented acceptance criteria.

**Safety boundary:** research/simulation only. Not for turbine control, protection, trip logic, safety instrumented functions or operational decisions.
