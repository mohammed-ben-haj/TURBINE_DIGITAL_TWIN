import csv, math, zipfile
import pytest
from physics.compressor import Compressor
from physics.turbine import Turbine
from physics.thermodynamics import FluidThermodynamics as Thermo
from validation_v74.physical_equation_audit import run_v74_physical_audit
from identification.uci_bundle import load_uci_train_test_archives
from identification.fopdt_bundle_validation import identify_and_validate_uci_archives


class OutsideMap:
    def evaluate(self, *args):
        raise ValueError("outside measured map hull")


def _write_zip(path, exp_ids, offset=0.0):
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        for exp_id in exp_ids:
            import io
            stream = io.StringIO()
            w = csv.writer(stream)
            w.writerow(["time", "input_voltage", "el_power"])
            y = 950.0
            for i in range(120):
                u = 3.0 if i < 25 or 75 <= i < 90 else 7.0
                target = 950.0 + 300.0 * (u - 3.0) / 4.0
                y += (1.0 - math.exp(-1.0 / 7.0)) * (target - y)
                w.writerow([i + offset, u, y])
            z.writestr(f"ex_{exp_id}.csv", stream.getvalue())


def test_v74_equation_audit_passes_for_declared_reduced_models():
    report = run_v74_physical_audit()
    assert report["overall_status"] == "INTERNAL_EQUATION_PASS"
    assert report["industrial_qualification"] == "NOT_CLAIMED"


def test_gas_enthalpy_inverse_covers_declared_reference_temperature():
    t = Thermo.T_REF
    assert Thermo.temp_from_enthalpy_gas(Thermo.enthalpy_gas(t)) == pytest.approx(t, abs=1e-6)


def test_map_domain_can_fail_closed_for_compressor_and_turbine():
    c = Compressor(performance_map=OutsideMap())
    with pytest.raises(ValueError, match="Measured compressor map domain failure"):
        c.compute(allow_nominal_fallback=False)
    t = Turbine(performance_map=OutsideMap())
    with pytest.raises(ValueError, match="Measured turbine map domain failure"):
        t.compute(T3=1400.0, pr=12.0, m_gas=30.0, allow_nominal_fallback=False)


def test_stodola_reference_requires_provenance():
    with pytest.raises(ValueError, match="source/provenance"):
        Turbine(flow_reference_source="  ")


def test_balance_rejects_nonfinite_inertia_and_impossible_air_split():
    from validation.balances import BalanceAuditor
    audit = BalanceAuditor()
    args = dict(T_amb=288.15, T2=500, T3_comb=1200, T3_turb=1100, T4=800,
                m_air=10, m_air_comb=8, m_bleed=3, m_fuel=.2, m_gas=10.2,
                fuel_lhv=43e6, eta_comb=.98, heat_loss_fraction=.02,
                P_comp=1e6, P_turb=2e6, load_electric_w=500e3,
                omega=300, domega_dt=0)
    with pytest.raises(ValueError, match="répartition d'air non fermé"):
        audit.compute(**args)
    args["m_bleed"] = 2
    with pytest.raises(ValueError, match="Inertie rotor"):
        audit.compute(**args, rotor_inertia_kgm2=float("nan"))


def test_official_uci_train_test_archives_preserve_experiment_split(tmp_path):
    train = tmp_path / "train.zip"; test = tmp_path / "test.zip"
    _write_zip(train, [1, 9, 20, 21, 23, 24])
    _write_zip(test, [4, 22], offset=1000)
    bundle = load_uci_train_test_archives(train, test)
    assert bundle["train_rows"] == 6 * 120
    assert bundle["test_rows"] == 2 * 120
    assert {x["experience"] for x in bundle["test"]} == {"ex_4", "ex_22"}


def test_uci_bundle_fit_uses_train_and_evaluates_independent_holdout(tmp_path):
    train = tmp_path / "train.zip"; test = tmp_path / "test.zip"
    _write_zip(train, [1, 9, 20, 21, 23, 24])
    _write_zip(test, [4, 22], offset=1000)
    report = identify_and_validate_uci_archives(train, test, max_delay_s=15)
    assert report["split_integrity"]["test_used_for_fit"] is False
    assert set(report["split_integrity"]["test_experiments"]) == {"ex_4", "ex_22"}
    assert report["holdout_validation"]["n"] == 240
    assert report["holdout_validation"]["rmse_w"] >= 0


def test_material_calibration_parameters_are_validated_before_use():
    from materials.durability_models import MaterialDurabilityEvaluator
    with pytest.raises(ValueError, match="Paris calibration C and m"):
        MaterialDurabilityEvaluator("CMSX_4", paris_calibration={"C": -1e-10, "m": 3.0})
    with pytest.raises(ValueError, match="LCF calibration missing"):
        MaterialDurabilityEvaluator("CMSX_4", lcf_calibration={"sigma_f_prime_mpa": 1000.0})


def test_life_consumption_model_rejects_nonfinite_configuration_and_state():
    from diagnostics.life_consumption import LifeConsumptionModel
    with pytest.raises(ValueError, match="non finis"):
        LifeConsumptionModel(design_life_hours=float("nan"))
    model = LifeConsumptionModel()
    with pytest.raises(ValueError, match="non finies"):
        model.compute_damage_rate(float("nan"), 1.0, 3000.0)


def test_balance_auditor_requires_closed_compressor_air_split():
    from validation.balances import BalanceAuditor
    audit = BalanceAuditor()
    args = dict(T_amb=288.15, T2=500, T3_comb=1200, T3_turb=1100, T4=800,
                m_air=10, m_air_comb=7.5, m_bleed=2.0, m_fuel=.2, m_gas=10.2,
                fuel_lhv=43e6, eta_comb=.98, heat_loss_fraction=.02,
                P_comp=1e6, P_turb=2e6, load_electric_w=500e3,
                omega=300, domega_dt=0)
    with pytest.raises(ValueError, match="répartition d'air non fermé"):
        audit.compute(**args)
