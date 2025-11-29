# annotation_agent.py
# -------------------------------------------------------------------
# High-level Annotation Agent for AyuGen
# Uses:
#   - DbNSFPParser (VCF/CSV → cleaned VCF)
#   - DbNSFPAnnotator (Java search_dbNSFP49a)
#   - preprocess_tsv_to_csv (your delimiter + missing-value logic)
# -------------------------------------------------------------------

import os
from datetime import datetime
from typing import Optional, Dict, Any

from parsers.dbnsfp_parser import DbNSFPParser
from annotators.dbnsfp_annotator import DbNSFPAnnotator
from preprocessing.delimiter_preprocessing import preprocess_tsv_to_csv # <-- this is your logic
import pandas as pd

class AnnotationAgent:
    """
    Full annotation pipeline:

    Input:
        - Raw VCF file OR CSV file with variant information

    Steps:
        1. Parse input:
            - If CSV → convert to minimal VCF
            - If VCF → clean (strip extra meta lines, keep #CHROM + records)
        2. Run dbNSFP annotation via Java:
            - search_dbNSFP49a
        3. Run preprocessing:
            - delimiter cleaning (/, ;, :, |)
            - comma removal
            - drop special symbol columns
            - handle_missing_values (your median/mode + exponent/special drop)
        4. Produce ML-ready CSV:
            - This CSV is what you feed to your ML/DL models.

    Output:
        - Dictionary with paths to:
            - parsed_vcf
            - dbnsfp_tsv
            - ml_ready_csv
            - run_dir
    """

    def __init__(
        self,
        dbnsfp_dir: Optional[str] = None,
        work_dir: str = "data/work",
        genome_version: str = "hg38",
        java_memory: str = "5g",
    ) -> None:
        """
        Args:
            dbnsfp_dir: Folder that contains search_dbNSFP49a.class and dbNSFP data.
            work_dir: Base directory where per-run folders are created.
            genome_version: hg18 / hg19 / hg38 (used by dbNSFP).
            java_memory: Java heap size, e.g. "5g".
        """

        self.work_dir = work_dir
        os.makedirs(self.work_dir, exist_ok=True)

        # Parser and annotator
        self.parser = DbNSFPParser(dbnsfp_dir=dbnsfp_dir)
        self.annotator = DbNSFPAnnotator(
            dbnsfp_dir=dbnsfp_dir,
            genome_version=genome_version,
            memory=java_memory,
        )

    # ------------------------------------------------------------------
    # MAIN ENTRY POINT
    # ------------------------------------------------------------------
    def run(
        self,
        input_path: str,
        target_col: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        Run the full annotation + preprocessing pipeline.

        Args:
            input_path:
                - Path to input .vcf file, OR
                - Path to input .csv file (will be converted to VCF).
            target_col:
                - Name of target column IF present in the dbNSFP TSV
                  (e.g. 'clinvar_clnsig'). If not applicable, pass None.

        Returns:
            dict with:
                - status: "success" or "error"
                - run_dir: folder containing all intermediate & final outputs
                - parsed_vcf: path to VCF prepared for dbNSFP
                - dbnsfp_tsv: path to dbNSFP-annotated TSV
                - ml_ready_csv: path to final cleaned CSV
        """

        # Create a unique per-run directory
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        run_dir = os.path.join(self.work_dir, f"run_{timestamp}")
        os.makedirs(run_dir, exist_ok=True)

        try:
            # ----------------------------------------------------------
            # 1) PARSE INPUT (VCF/CSV → cleaned VCF)
            # ----------------------------------------------------------
            parse_result = self.parser.parse(input_path, run_dir)

            parsed_vcf = parse_result["parsed_file"]
            # output_folder = parse_result["output_folder"]
            # meta = parse_result.get("meta", {})

            # ----------------------------------------------------------
            # 2) RUN dbNSFP ANNOTATION (Java)
            # ----------------------------------------------------------
            dbnsfp_tsv = os.path.join(run_dir, "dbnsfp_annotated_variants.tsv")

            # Setup Java & dbNSFP environment
            self.annotator.setup()

            # Annotate
            ann_result = self.annotator.annotate(
                input_file=parsed_vcf,
                output_file=dbnsfp_tsv,
            )

            # Clean up logger handlers
            self.annotator.cleanup()

            # ----------------------------------------------------------
            # 3) PREPROCESS TSV → ML-READY CSV (your delimiter + missing logic)
            # ----------------------------------------------------------
            ml_ready_csv = os.path.join(run_dir, "ml_ready_output.csv")

            preprocess_tsv_to_csv(
                tsv_path=dbnsfp_tsv,
                output_csv_path=ml_ready_csv,
                target_col=target_col,  # None for pure annotation, or set name if present
            )

            # ----------------------------------------------------------
            # 4) RETURN SUMMARY
            # ----------------------------------------------------------
            return {
                "status": "success",
                "run_dir": run_dir,
                "parsed_vcf": parsed_vcf,
                "dbnsfp_tsv": dbnsfp_tsv,
                "ml_ready_csv": ml_ready_csv,
                "dbnsfp_stdout": ann_result.get("stdout", ""),
                "dbnsfp_stderr": ann_result.get("stderr", ""),
            }

        except Exception as e:
            return {
                "status": "error",
                "run_dir": run_dir,
                "error": str(e),
            }
