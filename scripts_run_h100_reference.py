"""Run one reduced-order H-100 dual-rotor mechanical time step.

Example:
python scripts_run_h100_reference.py --variant 60HZ_3600RPM \\
  --hp-inertia 1200 --lp-inertia 900 --dt 0.1 \\
  --hp-turbine-torque 20000 --hp-compressor-torque 10000 \\
  --lp-turbine-torque 30000 --process-compressor-torque 28000

The torque and inertia values in this example are illustrative user inputs,
not Mitsubishi OEM data. Replace them with measured or authorized OEM values.
"""
import argparse
import json
from h100.mechanical_drive import H100MechanicalDriveTwin, H100_VARIANTS


def main():
    parser = argparse.ArgumentParser(description="H-100 reduced-order dual-shaft mechanical reference")
    parser.add_argument("--variant", choices=tuple(H100_VARIANTS), required=True)
    parser.add_argument("--hp-inertia", type=float, required=True, help="HP rotor inertia [kg m2], measured/OEM input")
    parser.add_argument("--lp-inertia", type=float, required=True, help="LP rotor inertia [kg m2], measured/OEM input")
    parser.add_argument("--hp-speed", type=float, default=0.0, help="initial HP speed [rpm]; default stopped")
    parser.add_argument("--lp-speed", type=float, default=None, help="initial LP speed [rpm]; default variant rated speed")
    parser.add_argument("--dt", type=float, required=True, help="time step [s]")
    parser.add_argument("--hp-turbine-torque", type=float, required=True, help="HP turbine torque [N m]")
    parser.add_argument("--hp-compressor-torque", type=float, required=True, help="HP compressor torque [N m]")
    parser.add_argument("--lp-turbine-torque", type=float, required=True, help="LP turbine torque [N m]")
    parser.add_argument("--process-compressor-torque", type=float, required=True, help="process compressor torque [N m]")
    parser.add_argument("--hp-loss-torque", type=float, default=0.0)
    parser.add_argument("--lp-loss-torque", type=float, default=0.0)
    args = parser.parse_args()

    twin = H100MechanicalDriveTwin(
        args.variant,
        hp_inertia_kg_m2=args.hp_inertia,
        lp_inertia_kg_m2=args.lp_inertia,
        initial_hp_speed_rpm=args.hp_speed,
        initial_lp_speed_rpm=args.lp_speed,
    )
    result = {
        "reference_point": twin.reference_point(),
        "step": twin.step(
            args.dt,
            hp_turbine_torque_nm=args.hp_turbine_torque,
            hp_compressor_torque_nm=args.hp_compressor_torque,
            lp_turbine_torque_nm=args.lp_turbine_torque,
            process_compressor_torque_nm=args.process_compressor_torque,
            hp_loss_torque_nm=args.hp_loss_torque,
            lp_loss_torque_nm=args.lp_loss_torque,
        ),
        "input_provenance": "torques_and_inertias_are_user_supplied_not_brochure_calibration",
    }
    print(json.dumps(result, indent=2, ensure_ascii=False, allow_nan=False))


if __name__ == "__main__":
    main()
