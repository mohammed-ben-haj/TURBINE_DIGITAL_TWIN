# TURBINE DIGITAL TWIN — Version 7.8-REV6 (CAD Body Integration, Research Prototype)

The generic thermodynamic core remains based on the 7.5.0 API lineage. The H-100 engineering branch remains **7.6.2-H100-COUPLED-REFERENCE**. Release 7.6.4 adds explicit mass-flow closure diagnostics, telemetry-quality checks, seeded uncertainty propagation and a phase-status assurance dossier. Release 7.6.3 public-data benchmarks are retained. Historical component/API identifiers such as `V70EngineeringModel` are compatibility identifiers.

## Engineering scope

- Reduced-order and Cantera combustion paths, with their assumptions and limits
  stated separately.
- Compressor, turbine, cooling-flow and shaft calculations with explicit input
  domains and balance diagnostics.
- Calibration and holdout-validation utilities that keep fitting data separate
  from independent evaluation data.
- Component first-law balances, station-measurement gas-path identification,
  composition-based gas LHV estimation, cross-validated adaptive compressor-map
  interpolation, multivariate uncertainty-aware validation, history-based
  thermomechanical damage screening, and bounded physics-constrained residual ML.
- A Mitsubishi H-100 branch with independent HP/LP rotor balances, station-enthalpy-to-shaft coupling, provenance-aware SCADA CSV ingestion, chronological holdout validation, and a read-only 3D telemetry bridge. It remains uncalibrated because H-100 inertias, OEM maps and synchronized plant data are not supplied.
- UCI microturbine input/output identification utilities. These validate the
  command-to-electrical-power relationship only; they do not validate internal
  gas-turbine states.
- Durability, monitoring and safety-oriented screening utilities. These are not
  certified protection functions.

## Installation and verification

```bash
python -m pip install -r requirements.txt
python -m pip install -r requirements-dev.txt
python -m compileall -q .
python -m pytest -ra
python main.py --help
```

Run the physical audit with `python scripts_run_v74_physical_audit.py` and the
new gas-path identification utility with `python scripts_v75_gas_path_analysis.py measurements.csv`.
See `docs/V75_ENGINEERING_UPGRADES_FR.md` for the generic V7.5 data contracts, `docs/H100_MECHANICAL_DRIVE_REFERENCE_FR.md` for manufacturer source provenance and mechanical scope, and `docs/V762_PLAN_EXECUTION_FR.md` for the coupling, SCADA, validation and 3D workflow.
Other reproducible audit and identification commands are listed in
`docs/ENGINEERING_WORKFLOW.md`.

## Public-data calibration study — V7.6.3

This release includes attributed SMART-GTPP and UCI micro-gas-turbine datasets, reproducible scripts, trained research artifacts, holdout predictions and reports. SMART-GTPP supports a dataset-specific EP surrogate benchmark; UCI supports input-voltage-to-electrical-power dynamic identification. The Ban Shan paper is documented, but its raw records were not obtained. **None of these datasets calibrates H-100 thermodynamic or mechanical parameters.** The datasets represent different machines and are never pooled. See `docs/CALIBRATION_PUBLIQUE_V763_FR.md` and `reports/public_data_calibration/README_FR.md`.

Reproduce the SMART-GTPP benchmark:

```bash
python scripts_calibrate_smart_gtpp.py data/public/SMART-GTPP/GTPP-DATASET.csv
```

Reproduce the UCI fit and untouched official experiment holdout:

```bash
python scripts_evaluate_uci_fopdt_holdout.py data/public/UCI_Micro_Gas_Turbine/combined_train_test.csv
```

Dataset attribution and licences are recorded in `data/public/SOURCES_AND_LICENSES.md`.

## Configuration and provenance

`config/engineering.yaml` is the default engineering configuration. Its `config/engineering.yaml` identifies the generic V7.5 core configuration; the
H-100 branch version and parameters are recorded separately in `VERSION.txt`
and `config/h100_reference.json`. Numerical defaults and illustrative
references are not OEM calibration. Read `docs/ARCHITECTURE_AND_PROVENANCE.md` before changing
model assumptions or interpreting status fields.

## Qualification boundary

Passing software tests or internal equation identities does not demonstrate
accuracy against a physical turbine. No qualified OEM compressor/turbine maps, complete synchronized
plant SCADA measurements, material certificates or component-life test curves
are supplied here. Consequently, this repository is an engineering research and
validation platform, not a qualified industrial digital twin, SIL-certified
safety system, or controller for a real turbine.


## Engineering assurance — V7.6.4

Run the additional diagnostics and generate the current assurance report:

```bash
python scripts_run_v764_assurance.py
```

The H-100 gas-path coupling now returns optional two-section mass-flow closure checks. Fuel, bleed, cooling-injection and extraction flows must be supplied explicitly; absent flows are marked `NOT_EVALUATED`, never silently treated as zero. `validation_v764` also provides SCADA row-quality checks and reproducible Monte Carlo propagation for user-declared independent input uncertainties. See `docs/V764_PHASE_STATUS_FR.md`.

These additions improve traceability and verification readiness; they do not create H-100 SCADA measurements, OEM component maps, experimental calibration or industrial qualification.


## V7.7 calibration campaign
Run `python scripts_run_v77_calibration.py` to reproduce the SMART-GTPP dataset-specific power surrogate benchmark, UCI microturbine FOPDT identification/independent holdout, H-100 published-reference torque derivation, and French calibration report in `reports/v77/`. These external datasets are not transferred to H-100. See `reports/v77/RAPPORT_CALIBRATION_V77_FR.md`.

## V7.8 public-data integration (research adapters; no machine transfer)

V7.8 adds an MHI H-100 brochure reference-performance layer and independent
public-data adapters. The H-100 LP speed/load curves in
`data/public/MHI_H100/h100_lp_performance_curves_digitized.csv` are manually
read from the manufacturer's plotted charts at 15 °C. They are approximate
graph digitizations, not OEM tabulated points; they carry no quantified OEM
uncertainty and must not be treated as measured SCADA. The exact published
ratings remain in `h100/mechanical_drive.py` and `config/h100_reference.json`.

New independent-machine research adapters:

- `scada_data_engineering/`: generic SCADA workbook/CSV inspection, quality,
  robust outlier flags, correlation and descriptive quantile regimes.
- `combustion_emissions/uci_co_nox.py`: UCI CO/NOx dataset loader and strict
  chronological benchmark (2011–2013 train, 2014–2015 test).
- `component_maps/`: strict interpolation of explicitly normalized 2-D map
  tables; no extrapolation. DaRUS `.map` files must be format-inspected before
  their variables/units can be mapped; no assumptions are made about their
  exergy-anergy columns.
- `prognostics_engine/cmapss.py`: NASA C-MAPSS loader and engine-wise grouped
  RUL benchmark; it is a turbofan method benchmark, not H-100 life calibration.
- `degradation_analysis/`: generic rolling robust-drift indicators.
- `energy_performance_validation/`: SMART-GTPP holdout error stratification.

Dataset download attempt:

```bash
python scripts_download_v78_public_data.py --source all
```

This downloads UCI CO/NOx, Mendeley 5.68 MW and DaRUS HPC/HPT when network
access is available. The current build environment had DNS/network access
unavailable, so those three raw datasets were **not** silently fabricated or
claimed as integrated. After downloading, run:

```bash
python scripts_run_v78_public_integration.py
python -m pytest -q -ra
```

The Mendeley workbook importer reports sheets/columns first; tag semantics
must be verified before fitting a power model. MHI also publishes typical H-100 correction graphs for compressor-inlet temperature and barometric pressure on its official product page. Their image URLs are registered in `config/h100_reference.json`; they were not retrievable in the build environment, so no numerical correction has been digitized or applied. Environmental H-100 corrections are only applied when an OEM/user correction surface is supplied; otherwise
status is `NOT_EVALUATED_NO_H100_CORRECTION_TABLE`. External machine model
coefficients, maps, efficiencies, inertias, time constants and RUL thresholds
are never transferred to H-100.

- `flow_validation/piv_validation.py`: compares spatially registered measured/model velocity vectors after the user supplies a normalized PIV/CFD CSV; this is a field-comparison utility, not a PIV image-processing pipeline.
- `degradation_analysis/inspect_dataset.py`: inventory of external degradation dataset files before semantic mapping.

### V7.8 3D body — REV3 Detail

La visualisation 3D conserve l’enveloppe et l’implantation générale de la REV2, avec aubages 3D loftés, détails de disques/moyeux, chambres de combustion enrichies, brides, raidisseurs, paliers et boulonnerie schématique. Voir `reports/v78/RAPPORT_VISUALISATION_3D_HYBRIDE_REV3_DETAIL_FR.md`. Ces géométries restent des approximations visuelles et ne constituent pas une CAO OEM.


## Visualisation H-100 avec body CAO REV6

Le body CAO REV6 est intégré à la page `frontend_reference/gas_turbine_3d_reference.html`. Sous Windows, lancer `start_h100_twin_windows.bat`; sinon exécuter `python scripts_serve_h100_3d.py --port 8765`, puis ouvrir `http://127.0.0.1:8765/gas_turbine_3d_reference.html`. Voir `README_REV6_INTEGRATION_FR.md` pour le détail du mapping HP/LP, la provenance géométrique et les limites de validation.

## License

This project's source code is distributed under the MIT License — see
`LICENSE`. Third-party public datasets bundled under `data/public/` remain
under their own licenses (CC BY 4.0 in all current cases) — see
`data/public/SOURCES_AND_LICENSES.md` for full attribution. Manufacturer
material referenced (e.g. the Mitsubishi H-100 brochure) is not covered by
the MIT License and remains the property of its original publisher.
