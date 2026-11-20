# SMART-GTPP variable mapping — metadata gate

| CSV field | Description in supplied dataset note | Physical model destination | Status |
|---|---|---|---|
| AT | Ambient temperature | Ambient boundary temperature | Unit/station not verified; do not convert yet |
| AP | Atmospheric pressure | Ambient boundary pressure | Unit/station not verified; do not convert yet |
| DF | Electrical/grid frequency | Electrical operating context | Definition and unit require source data dictionary |
| CH | Humidity-related parameter | Humidity/inlet-air property correction | Exact definition/unit require confirmation |
| GP | Fuel-gas pressure | Fuel supply boundary | Pressure basis/station/unit unknown |
| CPR | Compressor pressure ratio | Compressor pressure ratio comparison | Verify ratio definition and stations |
| CPD | Compressor discharge pressure | Compressor outlet pressure comparison | Unit and pressure basis unknown |
| TTXM | Average turbine exhaust temperature | Exhaust-temperature comparison | Unit and averaging convention unknown |
| EP | Active electrical power | Net electrical power comparison / ML target | Unit and generator boundary require confirmation |

None of these fields provides timestamp, air flow, fuel flow, shaft speed, turbine inlet temperature, cooling bleed flow or vibration. Mapping is for analysis only; it is not a complete `OperatingInputs` mapping.
