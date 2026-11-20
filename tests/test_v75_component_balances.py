import pytest
from validation.component_energy_balances import compressor_balance, combustor_balance, turbine_balance

def test_component_first_law_balances_close_when_inputs_are_consistent():
    c=compressor_balance(m_air_in_kg_s=2,h_air_in_j_kg=100,m_air_out_kg_s=2,h_air_out_j_kg=500,shaft_power_in_w=800,heat_loss_out_w=0)
    assert c["residual_w"] == pytest.approx(0)
    b=combustor_balance(m_air_kg_s=2,h_air_j_kg=500,m_fuel_kg_s=.1,h_fuel_sensible_j_kg=0,
                        fuel_lhv_j_kg=40000,m_products_kg_s=2.1,h_products_j_kg=5000/2.1,heat_loss_out_w=0)
    assert b["residual_w"] == pytest.approx(0)
    t=turbine_balance(m_gas_in_kg_s=2.1,h_gas_in_j_kg=4000,m_gas_out_kg_s=2.1,
                      h_gas_out_j_kg=2000,shaft_power_out_w=4200,heat_loss_out_w=0)
    assert t["residual_w"] == pytest.approx(0)

def test_component_balance_rejects_invalid_flow():
    with pytest.raises(ValueError):
        compressor_balance(m_air_in_kg_s=-1,h_air_in_j_kg=0,m_air_out_kg_s=1,h_air_out_j_kg=1,shaft_power_in_w=1)
