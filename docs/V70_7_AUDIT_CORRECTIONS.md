# V70.7 — Engineering audit corrections

This release applies corrective software/engineering controls to V70.6 without adding OEM data or claiming plant validation.

## Corrections
- Turbine map coordinates now use relative corrected speed and corrected flow, referenced to the explicitly declared turbine map reference state. Confirm OEM map convention before loading vendor maps. For a different OEM reference state, configure the turbine reference mass flow, inlet temperature and inlet pressure from the map metadata; defaults are demonstration references only.
- External map/Stodola holdouts reject identical paths, byte-identical files, duplicate canonical records and cross-file record overlap. SHA-256 provenance is returned. Random split validation is labelled internal, not external.
- Reduced CRN NOx is unavailable (`null`) because the previous rate/volume/residence-time expression was dimensionally inconsistent and did not solve a species balance. Reduced CO remains an empirical, unvalidated indicator.
- Life-consumption config defaults to repository `config/engineering.yaml`; material parameters remain illustrative and uncalibrated.
- Energy closure is labelled internal consistency, not experimental validation. Cantera elemental C/H/O/N closure (relative tolerance 1e-6) is required for its component audit to pass.
- Cantera PFR cells and solver steps are bounded (2–200 and 100–200000).
- EnKF process noise scales with sqrt(dt); dt=0 is a no-op.
- Thermal radiation constant must be positive.
- Fault-rule evaluator is named `PrototypeFaultRuleEvaluator`; legacy name remains as compatibility alias only. Flame signal is constrained to [0,1]. No SIL claim is made.
- Validation scripts execute only when invoked as scripts, not on import. Solver documentation updated to least-squares.

## Known limitations intentionally not fabricated away
No OEM compressor/turbine maps, validated surge line, machine-specific cooling model, measured calibration dataset, independent campaign holdout, material test data, certified protection logic, or cybersecurity certification is included. Thermal/life/EnKF/FMEA modules remain standalone optional models, not silently coupled into the primary cycle.
