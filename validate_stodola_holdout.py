#!/usr/bin/env python3

def main():
    """Usage: python validate_stodola_holdout.py measured_turbine_points.csv"""
    import argparse, json
    from pathlib import Path
    from calibration.holdout_validation import validate_stodola_holdout

    parser = argparse.ArgumentParser(description="Validate Stodola capacity law on held-out measured points")
    parser.add_argument("csv_path")
    parser.add_argument("--holdout", type=float, default=0.20)
    parser.add_argument("--seed", type=int, default=2026)
    parser.add_argument("--output", default="reports/validation/stodola_holdout_report.json")
    args = parser.parse_args()
    report = validate_stodola_holdout(args.csv_path, holdout_fraction=args.holdout, seed=args.seed)
    Path(args.output).parent.mkdir(parents=True, exist_ok=True)
    with open(args.output, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2, ensure_ascii=False)
    print(json.dumps(report, indent=2, ensure_ascii=False))

if __name__ == "__main__":
    main()
