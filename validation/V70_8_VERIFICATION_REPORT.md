# V70.8 — Verification report

## Executed checks
- `python -m compileall -q .`: PASS
- `pytest -q`: 60 passed, 1 skipped
- Skipped test: Cantera runtime test; Cantera is not installed in this execution environment.
- Reduced-mode CLI smoke test: PASS; JSON output parsed successfully.
- Compressor map out-of-hull regression: PASS; explicit nominal fallback and reason returned.
- Turbine map out-of-hull regression: PASS; explicit constant-efficiency fallback and reason returned.
- Compressible orifice regression: PASS for choked and subcritical cases; invalid discharge coefficient rejected.

## Important observed operating-point status
The default reduced-mode smoke run reported `FLOW_CAPACITY_MISMATCH` for the declared demonstration point (residual about 1.319 kg/s). This is intentionally not hidden by the software fixes. The demo point and Stodola reference require machine-specific calibration before being treated as matched operation.

## Interpretation and limits
These checks establish software behavior and selected numerical consistency only. They do not establish OEM map accuracy, cooling-network accuracy, rotor-dynamic fidelity, real-time performance, experimental validation, SIL certification, or safety suitability. Cantera chemistry and elemental-balance acceptance were not executed because Cantera is absent. The V70.8 limitations document lists the measurements and identification work required before activating optional models.
