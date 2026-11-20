# Architecture, version policy and model provenance

## Canonical version policy

The deliverable uses one product version: **7.5.0**. It is declared in
`VERSION.txt` and `config/engineering.yaml`. Internal historical identifiers
(`V70EngineeringModel`, `V70` calibration artifacts, and V72/V73 validation
modules) are retained only where they identify existing Python APIs, data formats,
or historical verification evidence. They must not be presented as the release
version. New modules and reports use the 7.5 naming policy.

The V44-to-V70 integration note is historical provenance, not a runtime
dependency. The current runtime imports are the authoritative dependency record.
The public class name `V70EngineeringModel` is deliberately not renamed in this
release because doing so would break scripts and external users. A future major
release may introduce a neutral facade and a deprecation period.

## Layer responsibilities

- `physics/`: component-level thermodynamic, flow, combustion and shaft models.
- `core/`: operating-input validation, configuration and model orchestration.
- `calibration/`: parameter fitting and map ingestion; fitting is not validation.
- `validation/`, `validation_v72/`, `validation_v73/`, `validation_v74/`:
  independent numerical, experimental and data-quality checks retained by
  validation campaign. Historical directories are not interchangeable.
- `diagnostics/`, `materials/`, `reliability/`, `safety/`: monitoring and
  screening functions with explicit qualification limits.
- `scada/`: dataset audit and telemetry-oriented interfaces; a CSV benchmark is
  not live plant SCADA.
- `frontend_reference/`: standalone HTML reference. It is not connected to the
  Python solver and must not be described as a live 3D digital-twin interface.

## Numerical validation policy

`core/numeric_validation.py` centralizes finite-number checks only. Physical
domain constraints (positive absolute temperature, pressure ordering, bounded
efficiencies, nonnegative flows, etc.) remain in the model that owns the relevant
physics. Do not collapse those checks into a generic validator: the physical
meaning and error context must remain local.

## Status vocabulary

Status strings are machine-readable evidence and are not interchangeable. They
fall into these categories:

| Category | Examples | Meaning |
|---|---|---|
| Data/model provenance | `ILLUSTRATIVE_ANALYTIC`, `OEM_OR_TEST_CSV` | Origin of a map or parameter |
| Operating-domain handling | `FALLBACK_NOMINAL_NO_MAP_EXTRAPOLATION` | A fallback was used outside a map domain |
| Calibration state | `TRAIN_FIT_ONLY_HOLDOUT_NOT_PROVIDED` | Parameters fitted; independent holdout absent |
| Validation result | `INTERNAL_EQUATION_PASS` | Selected internal identities passed; not plant validation |
| Model limitation | `COOLING_NETWORK_MASS_BALANCE_NOT_CLOSED` | A requested closure was not established |

Do not replace these with one generic PASS/FAIL. New status values must be
registered in `docs/STATUS_TAXONOMY.md`, include a stable category, and state
whether they describe provenance, domain, calibration, validation or limitation.

## Optional and legacy helpers

`MechanicalShaft.estimate_starter_torque` is an opt-in extension point and is not
called by the current steady-state CLI path. Its defaults are illustrative.
`estimate_emissions_placeholder` is retained for compatibility but is not an
emissions calculation and is not connected to the model output. Neither function
is silently represented as a validated subsystem.

## Evidence hierarchy

1. Source equations and units.
2. Automated unit/boundary tests.
3. Independent equation and balance audits.
4. Calibration on identified training measurements.
5. Evaluation on a separate, untouched holdout campaign.
6. Comparison with OEM maps and synchronized plant measurements.

Evidence at one level does not imply completion of the next.
