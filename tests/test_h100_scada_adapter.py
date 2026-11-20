import csv
import json
from pathlib import Path
import pytest
from h100.scada_adapter import run_scada_csv, validate_independent_holdout

FIELDS = ["timestamp_utc","dt_s","air_flow_kg_s","hp_gas_flow_kg_s","lp_gas_flow_kg_s",
          "t1_k","t2_k","t3_hp_in_k","t4_hp_out_k","t5_lp_out_k",
          "process_compressor_power_w","measured_hp_speed_rpm","measured_lp_speed_rpm",
          "source_air_flow_kg_s","source_hp_gas_flow_kg_s","source_lp_gas_flow_kg_s",
          "source_t1_k","source_t2_k","source_t3_hp_in_k","source_t4_hp_out_k",
          "source_t5_lp_out_k","source_process_compressor_power_w"]


def write_csv(path: Path, start: str, n=3, offset=0):
    from datetime import datetime, timedelta, timezone
    t0=datetime.fromisoformat(start.replace("Z","+00:00"))
    with path.open("w",newline="",encoding="utf-8") as f:
        w=csv.DictWriter(f,fieldnames=FIELDS); w.writeheader()
        for i in range(n):
            t=t0+timedelta(seconds=i)
            row={"timestamp_utc":t.isoformat().replace("+00:00","Z"),"dt_s":1.0,
                 "air_flow_kg_s":300+offset+i,"hp_gas_flow_kg_s":310+offset+i,
                 "lp_gas_flow_kg_s":315+offset+i,"t1_k":288.15,"t2_k":650.0,
                 "t3_hp_in_k":1400.0,"t4_hp_out_k":1050.0,"t5_lp_out_k":750.0,
                 "process_compressor_power_w":45e6+offset*1e5+i*1e4,
                 "measured_hp_speed_rpm":4580.0,"measured_lp_speed_rpm":3600.0}
            for key in FIELDS:
                if key.startswith("source_"): row[key]="MEASURED"
            w.writerow(row)


def test_read_only_scada_playback_writes_frontend_state(tmp_path):
    csv_path=tmp_path/"scada.csv"; out=tmp_path/"latest_state.json"
    write_csv(csv_path,"2026-01-01T00:00:00Z",n=3)
    result=run_scada_csv(csv_path,variant="60HZ_3600RPM",hp_inertia_kg_m2=1200,
                         lp_inertia_kg_m2=900,initial_hp_speed_rpm=4580,
                         initial_lp_speed_rpm=3600,output_json=out)
    assert result["rows_processed"]==3
    payload=json.loads(out.read_text())
    assert payload["model_id"]=="H100_V7.6.2_COUPLED_REFERENCE"
    assert payload["hp_speed_rpm"]>0 and payload["lp_speed_rpm"]>0
    assert payload["data_mode"].startswith("READ_ONLY")


def test_independent_chronological_holdout_metrics(tmp_path):
    train=tmp_path/"train.csv"; hold=tmp_path/"hold.csv"
    write_csv(train,"2026-01-01T00:00:00Z",n=3,offset=0)
    write_csv(hold,"2026-01-02T00:00:00Z",n=3,offset=10)
    report=validate_independent_holdout(train,hold,variant="60HZ_3600RPM",
                                        hp_inertia_kg_m2=1200,lp_inertia_kg_m2=900)
    assert report["calibration_performed"] is False
    assert report["holdout_intervals"]==2
    assert report["metrics"]["hp"]["n"]==2
    assert report["metrics"]["lp"]["rmse_rpm"]>=0


def test_holdout_rejects_same_train_file(tmp_path):
    train=tmp_path/"same.csv"
    write_csv(train,"2026-01-01T00:00:00Z",n=3)
    with pytest.raises(ValueError):
        validate_independent_holdout(train,train,variant="60HZ_3600RPM",
                                     hp_inertia_kg_m2=1200,lp_inertia_kg_m2=900)
