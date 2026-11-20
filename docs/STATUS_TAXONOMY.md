# Status taxonomy

Status codes are retained as precise diagnostic values. Do not normalize distinct
engineering states into a single label. Register new codes here before exposing
them in JSON or CLI output.

| Status | Category | Interpretation |
|---|---|---|
| `ILLUSTRATIVE_ANALYTIC` | Provenance | Analytic map/relationship is illustrative, not OEM-derived. |
| `FALLBACK_NOMINAL_NO_MAP_EXTRAPOLATION` | Domain handling | Nominal fallback used; map extrapolation intentionally avoided. |
| `FALLBACK_CONSTANT_EFFICIENCY_NO_MAP_EXTRAPOLATION` | Domain handling | Constant-efficiency fallback used outside map coverage. |
| `TRAIN_FIT_ONLY_HOLDOUT_NOT_PROVIDED` | Calibration | Fit completed without independent holdout evaluation. |
| `TRAIN_FIT_WITH_SEPARATE_HOLDOUT_METRICS_REVIEW_REQUIRED` | Calibration | Holdout metrics exist but require engineering acceptance. |
| `INTERNAL_EQUATION_PASS` | Verification | Selected internal identities passed; not experimental validation. |
| `UNAVAILABLE_NO_SURGE_MAP` | Evidence gap | Surge margin cannot be calculated without a surge map. |
| `UNCALIBRATED_ESTIMATE` | Evidence gap | Exploratory estimate has no calibration basis. |

A status should answer one question only. If multiple conditions apply, expose
separate fields (for example `map_source`, `domain_status`, `calibration_status`)
instead of concatenating unrelated facts into a new compound string.
