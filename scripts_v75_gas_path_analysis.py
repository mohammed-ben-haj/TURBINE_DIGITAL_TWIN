#!/usr/bin/env python3
"""Run station-measurement gas-path parameter estimation."""
import argparse, json
from identification.gas_path_analysis import analyze_gas_path_csv

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("measurements_csv")
    p.add_argument("--output", default="gas_path_analysis_v75.json")
    args=p.parse_args()
    result=analyze_gas_path_csv(args.measurements_csv)
    with open(args.output,"w",encoding="utf-8") as f: json.dump(result,f,indent=2,ensure_ascii=False)
    print(json.dumps(result,indent=2,ensure_ascii=False))

if __name__ == "__main__": main()
