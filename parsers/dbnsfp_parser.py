# dbnsfp_parser.py
# ------------------------------------------------------------------
# FINAL PRODUCTION VERSION FOR AYUGEN PIPELINE
# ------------------------------------------------------------------

import os
from typing import Dict, Any
from datetime import datetime

from .base_parser import BaseParser
from .csv_converter import CSVConverter


class DbNSFPParser(BaseParser):
    """
    Parser that prepares VCF files for dbNSFP Java annotation.
    Handles:
      - Direct VCF input (filters metadata lines)
      - CSV → VCF conversion via CSVConverter
    """

    def __init__(self, dbnsfp_dir: str = None):
        """
        Args:
            dbnsfp_dir: Path to dbNSFP folder
        """
        self.dbnsfp_dir = dbnsfp_dir or os.path.join(os.getcwd(), "data", "dbnsfp")
        self.csv_converter = CSVConverter()

    # ---------------------------------------------------------------
    # MAIN PARSE METHOD
    # ---------------------------------------------------------------
    def parse(self, input_vcf: str, output_dir: str) -> Dict[str, Any]:
        """
        Parse and prepare input file for dbNSFP annotation.

        Args:
            input_vcf: Path to input (.vcf or .csv)
            output_dir: Folder where processed files will be saved

        Returns:
            dict containing:
                - status: "success"
                - parsed_file: path to cleaned/prepared VCF
                - output_folder: folder where files were written
                - meta: { "timestamp": ..., "file_type": ... }
        """

        os.makedirs(output_dir, exist_ok=True)
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

        # Determine extension
        ext = os.path.splitext(input_vcf)[1].lower()

        # -----------------------------------------------------------
        # CASE 1: CSV → Convert to VCF
        # -----------------------------------------------------------
        if ext == ".csv":
            result = self.csv_converter.convert_to_vcf(input_vcf, output_dir)

            return {
                "status": "success",
                "parsed_file": result["vcf_path"],
                "output_folder": output_dir,
                "meta": {
                    "timestamp": timestamp,
                    "file_type": "csv_to_vcf",
                }
            }

        # -----------------------------------------------------------
        # CASE 2: VCF → Clean it for dbNSFP
        # -----------------------------------------------------------
        elif ext == ".vcf":
            cleaned_vcf = os.path.join(output_dir, "dbnsfp_input.vcf")

            try:
                with open(input_vcf, "r") as infile, open(cleaned_vcf, "w") as outfile:
                    for line in infile:
                        # Keep only CHROM header + data rows
                        if line.startswith("#CHROM") or not line.startswith("#"):
                            outfile.write(line)

            except Exception as e:
                raise RuntimeError(f"Failed while preparing VCF for dbNSFP: {e}")

            return {
                "status": "success",
                "parsed_file": cleaned_vcf,
                "output_folder": output_dir,
                "meta": {
                    "timestamp": timestamp,
                    "file_type": "vcf",
                }
            }

        # -----------------------------------------------------------
        # CASE 3: Unsupported format
        # -----------------------------------------------------------
        else:
            raise ValueError(
                f"Unsupported input file format: {ext}. "
                "Only .vcf and .csv are supported."
            )
