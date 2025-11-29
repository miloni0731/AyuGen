# base_annotator.py
# ---------------------------------------------------------------
# ABSTRACT BASE CLASS FOR ALL ANNOTATORS
# ---------------------------------------------------------------

from abc import ABC, abstractmethod
from typing import Any, Dict


class BaseAnnotator(ABC):
    """
    Abstract base class for all annotators (dbNSFP, VEP, etc.)
    Defines the interface required by the Annotation Agent.
    """

    @abstractmethod
    def setup(self) -> None:
        """
        Prepare environment, validate dependencies,
        load models/resources if needed.
        """
        pass

    @abstractmethod
    def annotate(self, input_file: str, output_file: str) -> Dict[str, Any]:
        """
        Run the annotation process.

        Args:
            input_file: path to input file (VCF or TSV)
            output_file: path to the final annotated file

        Returns:
            dict with:
                - status: "success" or "error"
                - output_file: path to the annotated file
                - stdout: any Java/tool stdout
                - stderr: any Java/tool stderr
        """
        pass

    @abstractmethod
    def cleanup(self) -> None:
        """
        Cleanup log handlers / temporary resources.
        Called automatically by AnnotationAgent after annotation.
        """
        pass
