# Reproducible engineering workflow

1. Install the pinned dependency ranges in `requirements.txt`.
2. Run `python -m compileall -q .` and `python -m pytest -ra`.
3. Run `python scripts_run_v74_physical_audit.py` and archive its JSON output.
4. Run the component/map validation scripts only with source data whose units,
   station definitions, timestamps and provenance have been reviewed.
5. Fit parameters on training campaigns only; reserve a campaign/day/regime as an
   untouched holdout and report RMSE, bias and maximum error separately.
6. Record configuration hash, software version, data source, units and test
   result for every calibration/validation run.
7. Do not promote illustrative defaults to calibrated values without independent
   evidence and documented engineering acceptance.

The commands above verify software behavior. Physical qualification requires
additional measurements and OEM/component evidence listed in `RAPPORT_V74_FR.md`.
