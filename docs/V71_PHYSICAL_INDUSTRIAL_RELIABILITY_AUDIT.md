# V7.1 — Physical & Industrial Reliability: audit and implementation record

## Release scope

This release adds a traceable SMART-GTPP data path, a reproducible EP regression benchmark, generic measurement-quality/residual diagnostics, an engineering audit record, and tests. It preserves the V7.0.9 thermodynamic core and the existing 3D/front-end assets (none were present in the supplied archive).

**This is not an OEM-qualified model, an experimentally validated turbine twin, a certified safety system, or a plant-control system.** The supplied SMART-GTPP table is not a timestamped historian export and does not contain enough state variables to identify the full physical model.

## Phase 1 — Physical audit

| Area | Existing implementation / evidence | Audit classification | Required evidence before industrial claim |
|---|---|---|---|
| Air/gas properties | Polynomial Cp(T), integrated h(T), entropy inversion in `physics/thermodynamics.py` | Coherent reduced-order approximation; not a validated property package | Compare against validated property tables / Cantera for stated compositions and full operating envelope |
| Compressor | Corrected speed/flow and analytic fallback map in `physics/compressor.py`; map CSV support exists | Analytic map explicitly illustrative; fallback is not measured performance | OEM or test compressor map, sensor station definitions, surge/choke boundary data |
| Combustor | Reduced model and optional Cantera/CRN modules | Fuel composition, heat loss and pressure recovery require machine-specific identification | Fuel gas chromatography, combustor pressure loss, T3 pattern/average, emissions/test data |
| Turbine | Expansion using reduced gas properties or Cantera; efficiency map interface | Default efficiency/map is illustrative unless supplied from OEM/test data | Turbine flow/efficiency map, inlet/outlet stations, cooling extraction/reinjection data |
| Cooling | Fixed fraction, equivalent orifice, equivalent branch network | Reduced representation; no resolved blade-film/internal heat transfer | OEM cooling schematic, orifice geometry/Cd, branch pressures/temperatures, metal temperatures |
| Shaft | Rigid 0D rotor and power balance | Suitable for lumped energy balance, not lateral/torsional rotor dynamics | Shaft train inertias, torsional modes, bearing stiffness/damping, vibration instrumentation |
| Thermal/material life | Standalone thermal and durability models | Demonstration parameters unless material/component test data supplied | Material certificates, creep/LCF/TMF tests, coating and duty-cycle history |
| Mass/energy balances | `validation/balances.py`; unit tests and synthetic campaign | Internal consistency checks only | Independently measured boundary flows, enthalpies, heat losses and OEM acceptance tolerances |
| Calibration | Stodola/map/material/EnKF frameworks | Framework present; no machine calibration performed | Identifiable training data, calibrated sensor uncertainty, independent untouched holdout |

### Specific code-review notes

- Compressor corrected conditions use 288.15 K and 101325 Pa references. This is a declared reference basis; it must be aligned with the map/OEM convention before using measured maps.
- The compressor's analytic map and default component efficiencies are explicitly illustrative. A successful run using them is not an OEM performance prediction.
- The reduced thermodynamic Cp correlations are internally integrated consistently in the implemented enthalpy/entropy functions, but their accuracy is not established for the actual gas composition and operating range.
- The reduced combustor energy audit assumes a stated fuel-LHV basis; it is not interchangeable with a full reacting-mixture enthalpy balance.
- The cooling network is an equivalent restriction model, not a resolved blade cooling CFD/heat-transfer model.
- The rigid-shaft model does not qualify bearing health or rotor dynamic stability.
- The V7.0.9 report records 68 passed and 1 skipped test in its original environment. The skipped Cantera test means the Cantera path was not demonstrated by that run.

## Phase 2 — SMART-GTPP data integration

Implemented `scada/smart_gtpp.py` with strict schema validation and audit output. Original CSV is preserved. Seven exact duplicate rows are reported; the ML workflow removes exact duplicates only from its modelling copy. No IQR outlier is automatically deleted.

**Critical metadata gate:** units and exact sensor definitions are not confirmed from the supplied CSV alone. In particular, do not assume AT is Celsius, AP is kPa/bar/inHg, GP is bar/MPa, TTXM is Celsius/Kelvin, or EP is MW without the source data dictionary. No conversions into `OperatingInputs` are performed.

The table has 7,893 rows and nine numeric columns (AT, AP, DF, CH, GP, CPR, CPD, TTXM, EP), no missing values, and no timestamp. It cannot be passed directly to `validation/scada_validation.py`, which requires timestamped measurements and air/fuel flows, shaft speed and electrical load.

## Phase 3 — Physical calibration

**Not performed.** SMART-GTPP can support an EP response-surface/ML benchmark but cannot identify compressor/turbine maps, mass flows, fuel flow, shaft speed, turbine inlet temperature, cooling flows or material parameters. Do not fit physical parameters from EP alone and claim component calibration. Need machine-specific synchronized channels, units, sensor accuracy and a separate holdout.

## Phase 4 — Hybrid intelligence

Implemented a reproducible benchmark in `ml/train_smart_gtpp.py`:
- target: EP; predictors: the eight supplied columns;
- exact duplicates removed in modelling copy;
- deterministic 75/25 random IID split, seed 42;
- ExtraTrees, RandomForest and HistGradientBoosting benchmark;
- permutation importance computed on the test partition;
- model and JSON metrics exported.

Results are recorded in `reports/ml/smart_gtpp_ml_benchmark.json`. The random split is not chronological validation. Scores describe this dataset split only and cannot establish transfer to another turbine or thermodynamic correctness. No physics/ML correction is fed back into the physical solver.

## Phase 5 — Industrial reliability diagnostics

Implemented generic finite-value, IQR screening and measured-vs-predicted residual summaries in `reliability/measurement_quality.py`. IQR is a statistical screening aid, never an engineering alarm/trip threshold. Residuals are not fault labels. SMART-GTPP has no time series, vibration, bearing, start/stop or maintenance labels, so true predictive maintenance and degradation monitoring remain unavailable.

## Phase 6 — Verification and qualification

Run:

```bash
python -m compileall -q .
python -m pytest -q
python -m scada.audit_smart_gtpp data/GTPP-DATASET.csv
python -m ml.train_smart_gtpp data/GTPP-DATASET.csv --outdir reports/ml
```

Software tests and a random-split ML benchmark are not experimental qualification. Industrial acceptance requires OEM-defined tolerances, synchronized sensor mapping, uncertainty budgets, operating-envelope coverage, independent test campaigns and review by qualified turbine engineers. No SIL, protection, control or real-time certification is claimed.

## Reproducibility / provenance

- Dataset file: `data/GTPP-DATASET.csv` (original values retained).
- Original supplied archive: `data/SMART-GTPP_Dataset_original.zip`.
- Data audit: `reports/smart_gtpp_data_audit.json`.
- ML benchmark: `reports/ml/smart_gtpp_ml_benchmark.json`.
- Trained research model: `reports/ml/smart_gtpp_best_model.joblib`.
- Model seed: 42; random test fraction: 0.25.
