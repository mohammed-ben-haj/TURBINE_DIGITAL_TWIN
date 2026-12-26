import argparse
from validation.regime_campaign import write_campaign

if __name__ == "__main__":
    parser=argparse.ArgumentParser(description="Run multi-regime numerical campaign")
    parser.add_argument("--combustion-mode",choices=("reduced","cantera"),default="reduced")
    parser.add_argument("--no-matching",action="store_true")
    parser.add_argument("--output",default="reports/diagnostics/regime_campaign.json")
    args=parser.parse_args()
    report=write_campaign(args.output,combustion_mode=args.combustion_mode,solve_matching=not args.no_matching)
    print(f"Campaign: {report['n_regimes']} regimes; {report['n_converged']} matching converged; {report['n_errors']} errors")
    print(f"Scope: {report['campaign_type']}")
    print(f"Report: {args.output}")
