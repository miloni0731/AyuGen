# csv_converter.py
# ---------------------------------------------------------------
# FINAL VERSION FOR AYUGEN PIPELINE
# ---------------------------------------------------------------

import os
import logging
from datetime import datetime
from typing import Dict, Any

import pandas as pd


class CSVConverter:
    """
    Converts CSV files to a minimal VCF format compatible with dbNSFP annotation.

    Input:
        CSV with columns describing variants.
    Output:
        VCF with columns: CHROM, POS, ID, REF, ALT, QUAL, FILTER, INFO
    """

    def __init__(self) -> None:
        """Initialize the CSV converter and set up logging."""
        self.logger = None
        self._setup_logging()

    # -----------------------------------------------------------
    # LOGGING
    # -----------------------------------------------------------
    def _setup_logging(self) -> None:
        """Set up logging configuration for the converter."""
        log_dir = "logs"
        os.makedirs(log_dir, exist_ok=True)

        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        log_file = os.path.join(log_dir, f"csv_converter_{timestamp}.log")

        self.logger = logging.getLogger(f"CSVConverter_{timestamp}")
        self.logger.setLevel(logging.INFO)

        file_handler = logging.FileHandler(log_file)
        stream_handler = logging.StreamHandler()

        formatter = logging.Formatter(
            "%(asctime)s - %(levelname)s - %(message)s"
        )
        file_handler.setFormatter(formatter)
        stream_handler.setFormatter(formatter)

        self.logger.addHandler(file_handler)
        self.logger.addHandler(stream_handler)

    # -----------------------------------------------------------
    # MAIN CONVERSION METHOD
    # -----------------------------------------------------------
    def convert_to_vcf(self, csv_file: str, output_dir: str) -> Dict[str, Any]:
        """
        Convert a CSV file to VCF format for dbNSFP annotation.

        Args:
            csv_file: Path to input CSV file
            output_dir: Directory to save the converted VCF file

        Returns:
            dict with:
                - status: "success"
                - vcf_path: path to generated VCF
                - output_folder: output_dir
                - meta: { "timestamp": ..., "file_type": "csv_to_vcf" }
        """
        os.makedirs(output_dir, exist_ok=True)
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

        self.logger.info(f"Converting CSV file to VCF: {csv_file}")

        # Define output VCF file path
        output_vcf = os.path.join(output_dir, "dbnsfp_input.vcf")

        try:
            # Read the CSV file
            df = pd.read_csv(csv_file)

            # Identify required columns
            required_cols = self._identify_required_columns(df)
            if not required_cols:
                raise ValueError(
                    "CSV file is missing required columns for VCF conversion "
                    "(chromosome, position, reference allele, alternate allele)."
                )

            # Create VCF file
            with open(output_vcf, "w") as vcf_file:
                # Minimal header (dbNSFP only needs these columns)
                vcf_file.write("#CHROM\tPOS\tID\tREF\tALT\tQUAL\tFILTER\tINFO\n")

                # Write data rows
                for _, row in df.iterrows():
                    chrom = str(row[required_cols["chrom"]])
                    pos = str(row[required_cols["pos"]])
                    ref = str(row[required_cols["ref"]])
                    alt = str(row[required_cols["alt"]])

                    vcf_line = f"{chrom}\t{pos}\t.\t{ref}\t{alt}\t.\t.\t.\n"
                    vcf_file.write(vcf_line)

            self.logger.info(f"CSV successfully converted to VCF: {output_vcf}")

            return {
                "status": "success",
                "vcf_path": output_vcf,
                "output_folder": output_dir,
                "meta": {
                    "timestamp": timestamp,
                    "file_type": "csv_to_vcf",
                },
            }

        except Exception as e:
            self.logger.error(f"Error converting CSV to VCF: {str(e)}")
            raise RuntimeError(f"Failed to convert CSV to VCF: {e}") from e

    # -----------------------------------------------------------
    # COLUMN DETECTION
    # -----------------------------------------------------------
    def _identify_required_columns(self, df: pd.DataFrame) -> Dict[str, str] | None:
        """
        Identify required columns in the CSV file:
        chromosome, position, reference, alternate.

        Returns:
            dict mapping 'chrom', 'pos', 'ref', 'alt' → column names
            or None if detection fails.
        """
        columns = df.columns
        result: Dict[str, str] = {}

        # CHROM
        chrom_candidates = [
            col for col in columns
            if col.lower() in ["chrom", "chromosome", "chr", "#chrom", "#chromosome"]
        ]
        if chrom_candidates:
            result["chrom"] = chrom_candidates[0]

        # POS
        pos_candidates = [
            col for col in columns
            if col.lower() in ["pos", "position", "start", "pos_hg38", "pos_hg19"]
        ]
        if pos_candidates:
            result["pos"] = pos_candidates[0]

        # REF
        ref_candidates = [
            col for col in columns
            if col.lower() in ["ref", "reference", "ref_allele"]
        ]
        if ref_candidates:
            result["ref"] = ref_candidates[0]

        # ALT
        alt_candidates = [
            col for col in columns
            if col.lower() in ["alt", "alternate", "alt_allele"]
        ]
        if alt_candidates:
            result["alt"] = alt_candidates[0]

        # Ensure all 4 were found
        if len(result) == 4:
            return result

        self.logger.warning("Could not identify all required columns in CSV file.")
        self.logger.warning(f"Found columns: {', '.join(columns)}")
        self.logger.warning(
            "Required: chromosome, position, reference allele, alternate allele."
        )

        return None
