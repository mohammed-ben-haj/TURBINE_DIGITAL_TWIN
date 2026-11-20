"""Command-line entry point for the V7.5 generic thermodynamic core."""
import argparse, json
from core.configuration import load_configuration
from core.engineering_model import V70EngineeringModel, OperatingInputs

def main():
    parser=argparse.ArgumentParser(description="TURBINE DIGITAL TWIN V7.5 generic core (separate H-100 reference branch: V7.6.1)")
    parser.add_argument("--config",default=None,help="YAML engineering configuration (default: config/engineering.yaml)")
    parser.add_argument("--combustion-mode",choices=("cantera","reduced"),default=None,
        help="Optional override of combustion.mode in YAML")
    parser.add_argument("--solve-matching",action="store_true",help="solve turbine capacity and steady shaft power simultaneously")
    parser.add_argument("--compressor-map",default=None,help="OEM/test CSV compressor performance map")
    parser.add_argument("--turbine-map",default=None,help="OEM/test CSV turbine efficiency map")
    parser.add_argument("--compressor-map-method",choices=("linear","adaptive"),default="linear",
        help="Interpolation method for a supplied compressor map; adaptive selects by leave-one-out error")
    parser.add_argument("--stodola-calibration-csv",default=None,help="training CSV: mass_flow_kg_s,t3_k,p3_pa,p4_pa")
    parser.add_argument("--stodola-holdout-csv",default=None,help="separate untouched holdout CSV for Stodola validation")
    parser.add_argument("--power-accessories-w",type=float,default=0.0)
    args=parser.parse_args()
    cfg=load_configuration(args.config)
    model=V70EngineeringModel.from_config(args.config,combustion_mode=args.combustion_mode,
        compressor_map_csv=args.compressor_map,turbine_map_csv=args.turbine_map,
        compressor_map_method=args.compressor_map_method)
    if args.stodola_calibration_csv:
        print("Stodola calibration:",json.dumps(model.calibrate_stodola_from_csv(
            args.stodola_calibration_csv,holdout_csv_path=args.stodola_holdout_csv),indent=2))
    inputs=OperatingInputs(**cfg.operating_inputs_kwargs())
    result=model.run(inputs,solve_matching=args.solve_matching,power_accessories_w=args.power_accessories_w)
    result["software_configuration"]={"source":args.config or "config/engineering.yaml",
        "version":cfg.version,"loaded":True,"combustion_mode":args.combustion_mode or cfg.combustion_mode,
        "compressor_map_method":args.compressor_map_method}
    print(json.dumps(result,indent=2,ensure_ascii=False,allow_nan=False))
if __name__=="__main__": main()
