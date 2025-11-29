# agents/orchestrator_agent.py
# ------------------------------------------------------------------
# OrchestrationAgent for Streamlit AyuGen app
#
# Stages (current build):
#   1) Annotation  (AnnotationAgent.run → creates ml_ready_output.csv)
#   2) Validation  (ValidatorAgent.run_validation → HITL routing)
#   3) LLM report  (SynthesizerAgent.generate_report)
# ------------------------------------------------------------------

import os
from datetime import datetime
from typing import Optional, Dict, Any, List

import pandas as pd

from agents.annotation_agent import AnnotationAgent
from agents.validator_agent import ValidatorAgent
from agents.synthesizer_agent import SynthesizerAgent


class OrchestrationAgent:
    def __init__(
        self,
        dbnsfp_dir: str,
        work_dir: str,
        genome_version: str = "hg38",
        java_memory: str = "5g",
        hitl_threshold: float = 0.90,
    ) -> None:
        """
        dbnsfp_dir : folder with dbNSFP + search_dbNSFP49a.class
        work_dir   : base folder for per-run subdirectories
        """
        self.dbnsfp_dir = os.path.abspath(dbnsfp_dir)
        self.work_root = os.path.abspath(work_dir)
        self.genome_version = genome_version
        self.java_memory = java_memory
        self.hitl_threshold = hitl_threshold

        os.makedirs(self.work_root, exist_ok=True)

        # --- Agents ---------------------------------------------------
        self.annotation = AnnotationAgent(
            dbnsfp_dir=self.dbnsfp_dir,
            work_dir=self.work_root,
            genome_version=self.genome_version,
            java_memory=self.java_memory,
        )

        self.validator = ValidatorAgent(hitl_threshold=self.hitl_threshold)
        self.synthesizer = SynthesizerAgent()

    # ------------------------------------------------------------------
    # MAIN ENTRYPOINT FOR STREAMLIT
    # ------------------------------------------------------------------
    def run(
        self,
        input_path: str,
        target_col: Optional[str] = None,
        max_variants: Optional[int] = None,
    ) -> Dict[str, Any]:
        """
        Executes the pipeline on the uploaded file.

        Returns:
            {
              "status": "success" | "error",
              "run_dir": ...,
              "ml_ready_csv": ...,
              "high_confidence_reports": [...],
              "low_confidence_variants": [...],
              "annotation": {...},
              "validation": {...},
              "report": {...}
            }
        """
        ts = datetime.now().strftime("%Y%m%d_%H%M%S")
        # Just for bookkeeping; AnnotationAgent will create its own run_dir
        orchestrator_run_dir = os.path.join(self.work_root, f"orchestrator_run_{ts}")
        os.makedirs(orchestrator_run_dir, exist_ok=True)

        # ----------------- 1) Annotation ------------------------------
        ann_result = self.annotation.run(
            input_path=input_path,
            target_col=target_col,
        )

        if ann_result.get("status") != "success":
            return {
                "status": "error",
                "stage": "annotation",
                **ann_result,
            }

        ann_run_dir = ann_result["run_dir"]
        ml_ready_csv = ann_result["ml_ready_csv"]

        # ----------------- 2) Validation ------------------------------
        val_result = self.validator.run_validation(
            ml_ready_csv_path=ml_ready_csv,
            max_variants=max_variants,
        )

        if val_result.get("status") != "success":
            return {
                "status": "error",
                "stage": "validation",
                **val_result,
            }

        high_conf: List[Dict[str, Any]] = val_result.get("high_confidence_reports", [])
        low_conf: List[Dict[str, Any]] = val_result.get("low_confidence_variants", [])
        ml_ready_csv_final = val_result.get("ml_ready_csv", ml_ready_csv)

        # ----------------- 3) LLM Synthesis ---------------------------
        report_result = self.synthesizer.generate_report(val_result)

        # ----------------- 4) Final payload ---------------------------
        return {
            "status": "success",
            "run_dir": ann_run_dir,
            "annotation": ann_result,
            "validation": val_result,
            "report": report_result,
            "ml_ready_csv": ml_ready_csv_final,
            "high_confidence_reports": high_conf,
            "low_confidence_variants": low_conf,
        }
