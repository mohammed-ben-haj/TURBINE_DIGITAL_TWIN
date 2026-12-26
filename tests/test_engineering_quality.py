import pytest
from validation.engineering_quality import mass_flow_closure, telemetry_quality, propagate_independent_uncertainty


def test_mass_closure_passes_with_explicit_flows():
    r=mass_flow_closure({"air_flow_kg_s":100,"fuel_flow_kg_s":2,"compressor_bleed_kg_s":1,"hp_gas_flow_kg_s":101,"cooling_injection_kg_s":3,"lp_extraction_kg_s":0.5,"lp_gas_flow_kg_s":103.5})
    assert r["overall_status"] == "PASS"


def test_mass_closure_does_not_assume_missing_flows_are_zero():
    r=mass_flow_closure({"air_flow_kg_s":100,"hp_gas_flow_kg_s":101,"lp_gas_flow_kg_s":102})
    assert r["overall_status"] == "PARTIAL_NOT_ALL_FLOWS_AVAILABLE"


def test_mass_closure_detects_bad_balance():
    r=mass_flow_closure({"air_flow_kg_s":100,"fuel_flow_kg_s":2,"compressor_bleed_kg_s":1,"hp_gas_flow_kg_s":110,"cooling_injection_kg_s":3,"lp_extraction_kg_s":0,"lp_gas_flow_kg_s":113})
    assert r["overall_status"] == "FAIL"


def test_telemetry_detects_missing_duplicate_and_order():
    rows=[{"timestamp":"2026-01-02T00:00:00Z","rpm":3000},{"timestamp":"2026-01-02T00:00:00Z","rpm":None},{"timestamp":"2026-01-01T00:00:00Z","rpm":"bad"}]
    r=telemetry_quality(rows,required_fields=("rpm",))
    assert r["timestamp_duplicates"] == 1
    assert r["timestamp_out_of_order"] == 1
    assert r["missing_by_field"]["rpm"] == 1
    assert r["invalid_numeric_by_field"]["rpm"] == 1


def test_uncertainty_is_reproducible():
    f=lambda x: x["a"]*2
    a=propagate_independent_uncertainty(f,{"a":(3,0.1)},samples=2000,seed=42)
    b=propagate_independent_uncertainty(f,{"a":(3,0.1)},samples=2000,seed=42)
    assert a == b
    assert a["status"] == "PROPAGATED_ESTIMATE"
    assert 5.9 < a["mean"] < 6.1
