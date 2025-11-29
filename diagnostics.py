import os
import traceback
import pandas as pd

from ayugen.agents.prediction_agent import PredictionAgent
from ayugen.annotators.dbnsfp_annotator import DbNSFPAnnotator
from ayugen.parsers.dbnsfp_parser import DbNSFPParser


def run_all_checks() -> dict:
    """
    Run a series of sanity checks and return a dict with statuses.
    Does NOT crash; everything is wrapped in try/except.
    """
    results = {}

    root = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
    artifacts_dir = os.path.join(root, "ayugen", "models", "artifacts")
    work_dir = os.path.join(root, "data", "work")
    sample_ml = os.path.join(work_dir, "sample_inputs", "ml_ready_output.csv")
    sample_vcf = os.path.join(root, "data", "sample_inputs", "sample.vcf")

    # 1) Artifacts presence
    try:
        needed = [
            "final_model.pkl",
            "categorical_encoders.pkl",
            "numerical_scaler.pkl",
            "pipeline_config.pkl",
        ]
        missing = [f for f in needed if not os.path.exists(os.path.join(artifacts_dir, f))]
        results["artifacts_ok"] = (len(missing) == 0)
        results["artifacts_missing"] = missing
    except Exception as e:
        results["artifacts_ok"] = False
        results["artifacts_error"] = repr(e)

    # 2) PredictionAgent construction
    try:
        agent = PredictionAgent(artifacts_dir=artifacts_dir)
        results["prediction_agent_ok"] = True
        results["dl_enabled"] = agent.dl_enabled
    except Exception as e:
        results["prediction_agent_ok"] = False
        results["prediction_agent_error"] = traceback.format_exc()
        return results  # no point continuing

    # 3) Sample ML row prediction (if sample file exists)
    if os.path.exists(sample_ml):
        try:
            df = pd.read_csv(sample_ml)
            row = df.iloc[0]
            proba = agent.predict_proba_row(row)
            results["predict_row_ok"] = True
            results["predict_row_proba_sum"] = float(proba.sum())
        except Exception as e:
            results["predict_row_ok"] = False
            results["predict_row_error"] = traceback.format_exc()
    else:
        results["predict_row_ok"] = False
        results["predict_row_error"] = f"Sample ML CSV not found: {sample_ml}"

    # 4) dbNSFP setup sanity check (if directory exists)
    dbnsfp_dir = os.path.join(root, "data", "dbnsfp")
    if os.path.isdir(dbnsfp_dir):
        try:
            annotator = DbNSFPAnnotator(dbnsfp_dir=dbnsfp_dir)
            annotator.setup()
            results["dbnsfp_setup_ok"] = True
        except Exception:
            results["dbnsfp_setup_ok"] = False
            results["dbnsfp_setup_error"] = traceback.format_exc()
    else:
        results["dbnsfp_setup_ok"] = False
        results["dbnsfp_setup_error"] = f"dbnsfp dir not found: {dbnsfp_dir}"

    # 5) Optional: parser check (VCF -> dbnsfp_input.vcf) if sample exists
    if os.path.exists(sample_vcf):
        try:
            parser = DbNSFPParser(dbnsfp_dir=dbnsfp_dir)
            out = parser.parse(sample_vcf, os.path.join(work_dir, "diag_parser"))
            results["parser_ok"] = True
            results["parser_output"] = out
        except Exception:
            results["parser_ok"] = False
            results["parser_error"] = traceback.format_exc()
    else:
        results["parser_ok"] = False
        results["parser_error"] = f"Sample VCF not found: {sample_vcf}"

    return results


if __name__ == "__main__":
    import json
    res = run_all_checks()
    print(json.dumps(res, indent=2))
