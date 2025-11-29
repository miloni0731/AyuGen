# base_parser.py
# ---------------------------------------------------------------
# ABSTRACT BASE CLASS FOR ALL VCF / VARIANT PARSERS
# ---------------------------------------------------------------

from abc import ABC, abstractmethod
from typing import Any, Dict


class BaseParser(ABC):
    """
    Abstract base class for all VCF/variant parsers.
    Any parser that converts raw VCF → structured DataFrame or TSV
    should inherit from this class.
    """

    @abstractmethod
    def parse(self, input_vcf: str, output_dir: str) -> Dict[str, Any]:
        """
        Parse a VCF file and save structured output (TSV/CSV/JSON).

        Args:
            input_vcf (str): Path to raw VCF file
            output_dir (str): Directory where parsed results will be stored

        Returns:
            dict with:
                - status: "success" or "error"
                - output_file: path to parsed output file
                - meta: optional metadata (variant count, sample info)
        """
        pass
