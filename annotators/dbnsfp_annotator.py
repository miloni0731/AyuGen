# dbnsfp_annotator.py
# ---------------------------------------------------------------
# CLEAN, FINAL VERSION FOR AYUGEN PIPELINE
# ---------------------------------------------------------------

import os
import subprocess
import logging
from datetime import datetime
from .base_annotator import BaseAnnotator


class DbNSFPAnnotator(BaseAnnotator):
    """
    Wrapper around search_dbNSFP49a Java tool.
    Converts VCF → dbNSFP annotated TSV.
    """

    def __init__(self, dbnsfp_dir=None, genome_version="hg38", memory="5g"):
        """
        Args:
            dbnsfp_dir (str): Path to dbNSFP directory
            genome_version (str): hg18/hg19/hg38
            memory (str): Java heap memory allocation (e.g., "5g")
        """

        # If user doesn't pass a path → use ./data/dbnsfp
        self.dbnsfp_dir = (
            dbnsfp_dir or os.path.join(os.getcwd(), 'data', 'dbnsfp')
        )
        self.genome_version = genome_version
        self.memory = memory

        self.logger = None
        self._setup_logging()

    # ---------------------------------------------------------------
    # LOGGING
    # ---------------------------------------------------------------
    def _setup_logging(self):
        """Set up logging once per annotator instance."""

        log_dir = "logs"
        os.makedirs(log_dir, exist_ok=True)

        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        log_file = os.path.join(log_dir, f"dbnsfp_annotation_{timestamp}.log")

        self.logger = logging.getLogger(f"DbNSFPAnnotator_{timestamp}")
        self.logger.setLevel(logging.INFO)

        # Handlers
        file_handler = logging.FileHandler(log_file)
        stream_handler = logging.StreamHandler()

        formatter = logging.Formatter(
            "%(asctime)s - %(levelname)s - %(message)s"
        )
        file_handler.setFormatter(formatter)
        stream_handler.setFormatter(formatter)

        self.logger.addHandler(file_handler)
        self.logger.addHandler(stream_handler)

    # ---------------------------------------------------------------
    # SETUP
    # ---------------------------------------------------------------
    def setup(self):
        """Validate environment: Java installation + dbNSFP class file."""

        self.logger.info("Setting up DbNSFP annotator...")

        # 1. Check Java
        try:
            subprocess.run(
                ["java", "-version"],
                capture_output=True,
                text=True,
                check=True
            )
            self.logger.info("Java installation verified.")
        except subprocess.CalledProcessError:
            raise RuntimeError("Java not found. Install Java 1.8 or later.")

        # 2. Check dbNSFP class file
        required = "search_dbNSFP49a.class"
        class_path = os.path.join(self.dbnsfp_dir, required)

        if not os.path.exists(class_path):
            raise FileNotFoundError(
                f"Missing required file: {class_path}"
            )

        self.logger.info("DbNSFP directory and class file verified.")

    # ---------------------------------------------------------------
    # ANNOTATE
    # ---------------------------------------------------------------
    def annotate(self, input_file, output_file):
        """
        Run search_dbNSFP49a Java tool.

        Args:
            input_file (str): Input VCF path
            output_file (str): Output TSV path

        Returns:
            dict: status, stdout, stderr, output_file
        """

        self.logger.info(f"Running dbNSFP annotation: {input_file} → {output_file}")

        # Ensure output directory exists
        out_dir = os.path.dirname(output_file)
        if out_dir:
            os.makedirs(out_dir, exist_ok=True)

        original_dir = os.getcwd()

        try:
            # Switch into dbNSFP folder (Java tool requires this)
            os.chdir(self.dbnsfp_dir)

            cmd = [
                "java",
                f"-Xmx{self.memory}",
                "search_dbNSFP49a",
                "-i", input_file,
                "-o", output_file,
                "-v", self.genome_version,
                "-p"      # Preserve VCF columns
            ]

            self.logger.info("Executing command: " + " ".join(cmd))

            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                check=True
            )

            self.logger.info("dbNSFP annotation completed successfully.")

            return {
                "status": "success",
                "output_file": output_file,
                "stdout": result.stdout,
                "stderr": result.stderr
            }

        except subprocess.CalledProcessError as e:
            self.logger.error(f"dbNSFP annotation failed: {e.stderr}")
            raise RuntimeError(f"DbNSFP annotation failed:\n{e.stderr}")

        finally:
            os.chdir(original_dir)

    # ---------------------------------------------------------------
    # CLEANUP
    # ---------------------------------------------------------------
    def cleanup(self):
        """Dispose logging handlers cleanly."""
        if not self.logger:
            return

        for handler in list(self.logger.handlers):
            handler.close()
            self.logger.removeHandler(handler)


# ---------------------------------------------------------------
# CONFIG CLASS
# ---------------------------------------------------------------
class DbNSFPConfig:
    """
    Central config class so your app.py can do:
        DbNSFPConfig.DBNSFP_DIR
        DbNSFPConfig.GENOME_VERSION
        DbNSFPConfig.JAVA_MEMORY
    """

    DBNSFP_DIR = os.path.join(os.getcwd(), "data", "dbnsfp")
    GENOME_VERSION = "hg38"
    JAVA_MEMORY = "5g"

    @classmethod
    def validate_config(cls):
        """Check directory + class file existence."""

        if not os.path.exists(cls.DBNSFP_DIR):
            raise FileNotFoundError(
                f"DbNSFP directory not found: {cls.DBNSFP_DIR}"
            )

        class_file = os.path.join(cls.DBNSFP_DIR, "search_dbNSFP49a.class")
        if not os.path.exists(class_file):
            raise FileNotFoundError(
                f"DbNSFP Java program missing: {class_file}"
            )
