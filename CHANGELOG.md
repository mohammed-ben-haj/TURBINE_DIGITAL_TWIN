# Changelog

## 7.6.1-H100-MECHANICAL-REFERENCE

- Corrected the H-100 reference dataset to include only values explicitly supported by the supplied Mechanical Drive brochure.
- Removed unsupported HP rated speed, exhaust mass flow and exhaust temperature defaults.
- Corrected the turbine architecture description: HP first/second stages are air-cooled; third nozzle is identified as air-cooled in the LP section. No unsupported LP stage count is asserted.
- Added explicit ISO reference conditions, natural-gas basis, shaft-end output basis and published NOx reference.
- Retained separate HP/LP mechanical rotor balances with mandatory rotor inertias and externally supplied torques.
- Added rotor kinetic-energy/work closure diagnostics and stop-without-reversal handling.
- Added tests for brochure provenance, architecture, energy balance and invalid-input atomicity.
- No OEM maps, control laws, SCADA calibration or industrial qualification are claimed.


## 7.6.2-H100-COUPLED-REFERENCE

- Added H-100 HP rated speed 4,580 rpm from MHI Technical Review Vol.54 No.3 (2017), separately sourced from the Mechanical Drive brochure.
- Added the manufacturer-published four-stage turbine split: two HP stages and two LP stages, with source provenance kept explicit.
- Added a station-enthalpy coupling layer: compressor, HP turbine and LP turbine powers are calculated from mass flow and enthalpy changes; process-compressor power remains a measured/identified input.
- Converted component powers to shaft torques using the current HP/LP angular speeds and passed them to the existing mechanical rotor solver. The original rotor balance equations and integration routine were not changed.
- Added mandatory provenance labels for every gas-path input; generic Cp(T) property correlations are explicitly marked uncalibrated for H-100.
- Added a read-only SCADA CSV adapter, a chronological one-step holdout validation command, and a localhost-only JSON bridge for the retained 3D body.
- The 3D frontend switches to telemetry-only updates when a V7.6.2 state is received; unsupported quantities are displayed as n.d. and local demo physics is no longer advanced in that mode.
- No H-100 plant SCADA data, OEM maps, rotor inertias, process-compressor map, fuel-control laws, or independent validation results were supplied. The validation framework is implemented, but experimental validation remains NOT PERFORMED.

## V7.6.3 — public-data calibration study

- Added attributed SMART-GTPP and UCI micro-gas-turbine public datasets.
- Added SMART-GTPP benchmark with train-only cross-validation, locked random IID holdout, baseline, permutation importance and prediction residual export.
- Added UCI FOPDT identification using the six official training experiments and evaluation on untouched official test experiments 4 and 22.
- Added Ban Shan literature access note; no raw dataset was available, and the paper's GE 9FA is not H-100.
- Added French calibration report and source/licence attribution.
- Explicitly no H-100 parameter transfer, no physical calibration claim, and no industrial qualification.

## 7.6.4 — Engineering assurance (research prototype)
- Added explicit two-section mass-flow closure diagnostics; missing fuel/bleed/cooling/extraction streams are reported as NOT_EVALUATED, never silently set to zero.
- Integrated mass-flow closure status into H100 thermodynamic coupling output.
- Added SCADA row-quality audit for missing/invalid values and timestamp duplicates/order.
- Added seeded Monte Carlo uncertainty propagation for user-declared independent Gaussian input uncertainties.
- Added a reproducible assurance report generator and explicit validation boundaries.
- No H-100 OEM maps, SCADA calibration, independent experimental validation, or industrial qualification were fabricated or claimed.

## V7.7 — CALIBRATION USING AVAILABLE DATA
- Added reproducible calibration campaign for SMART-GTPP and UCI Micro Gas Turbine datasets, with strict source boundaries.
- Added SMART holdout bootstrap diagnostics and output-quartile error stratification.
- Added UCI FOPDT refit and independent experiment 4/22 holdout metrics, including delay-bound warning.
- Added H-100 rated LP shaft-end torque as a DERIVED reference from published output and speed; no fabricated OEM inertias or component maps.
- Added a six-phase calibration status report; H-100 thermodynamic calibration remains explicitly pending SCADA/OEM maps.

## 7.8 — Public-data integration and H-100 reference performance

- Added MHI H-100 LP speed/load reference curves manually digitized from the
  official Mechanical Drive brochure, with explicit approximate provenance.
- Added bounded interpolation; outside-chart extrapolation is rejected.
- Added environmental correction interface that refuses to invent a correction
  when no OEM correction surface is supplied.
- Added SCADA inspection/quality/correlation/regime adapters for the Mendeley
  5.68 MW workbook set.
- Added UCI CO/NOx chronological emission benchmark adapter.
- Added strict component-map interpolation, NASA C-MAPSS grouped RUL benchmark,
  generic degradation indicators and SMART-GTPP error stratification.
- Added source registry, public-data download script and V7.8 integration report.
- No external-machine coefficients or parameters are transferred to H-100.


## V7.8-REV6 — intégration du body CAO dans la simulation 3D

- Remplacement du body procédural principal par la géométrie REV6 issue des 135 STEP B-rep, convertie en GLB d'affichage.
- Conservation des huit groupes fonctionnels et des identifiants de composants pour l'inspection 3D.
- Animation séparée des rotors HP/LP pilotée par les RPM présents dans l'état du modèle ou de la télémétrie en lecture seule.
- Vues coupe, extérieure et éclatée raccordées aux groupes CAO REV6.
- Solveur thermodynamique, équations, contrat JSON SCADA et entrées/sorties non modifiés.
- Ajout d'un lanceur local Windows et d'un rapport de limites géométriques.
- Le GLB est un maillage d'affichage; les STEP restent les références B-rep. Les dimensions REV6 restent des estimations, sans validation OEM/CFD/FEA.
