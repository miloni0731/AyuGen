import numpy as np
from typing import Dict, Any, Tuple
import os
import pandas as pd

# ---------------------------------------------------------------------
# Configuration & Thresholds
# ---------------------------------------------------------------------

# Weights for composite Agent Confidence Score (C_A); should sum to 1
W_MODEL = 0.50       # Importance of model softmax probability C_M
W_EVIDENCE = 0.40    # Biological evidence consistency C_E
W_CONSISTENCY = 0.10 # Data integrity / imputation C_C

# If C_A < HITL_THRESHOLD, route to human-in-the-loop (HITL)
HITL_THRESHOLD = 0.90

# Must match your ML labels
PATHOGENICITY_LABELS = {
    0: "Benign",
    1: "Likely Benign",
    2: "Pathogenic",
    3: "Likely Pathogenic",
    4: "Unknown",
}


class ValidatorAgent:
    """
    Quality-assurance / routing agent.

    Inputs:
        - features: dict of cleaned, annotated feature values for a single variant
        - y_proba:  np.ndarray of shape (5,) = model softmax probs for classes 0..4

    Outputs:
        - dict with:
            status: "HIGH_CONFIDENCE" or "LOW_CONFIDENCE"
            confidence_score: C_A (0–1)
            predicted_class: string label
            data_for_synthesizer: (only for HIGH_CONFIDENCE)
                merged dict of features + {prediction, confidence, topFeatures}
    """

    def __init__(self, hitl_threshold: float = HITL_THRESHOLD) -> None:
        self.hitl_threshold = hitl_threshold
        self.weights = {
            "model": W_MODEL,
            "evidence": W_EVIDENCE,
            "consistency": W_CONSISTENCY,
        }

    # --------------------------------------------------------------
    # 1. Model classification and raw confidence C_M
    # --------------------------------------------------------------
    @staticmethod
    def _get_classification(y_proba: np.ndarray) -> Tuple[int, float]:
        """
        Returns:
            predicted_index, model_confidence (C_M)
        """
        if y_proba.ndim != 1:
            raise ValueError("y_proba must be 1D array of class probabilities.")
        if not np.isclose(y_proba.sum(), 1.0, atol=1e-3):
            # Soft warning only – don't enforce strict normalization at runtime.
            y_proba = y_proba / y_proba.sum()

        idx = int(np.argmax(y_proba))
        return idx, float(y_proba[idx])

    # --------------------------------------------------------------
    # 2. Biological evidence consistency C_E (AF + SIFT/PolyPhen)
    # --------------------------------------------------------------
    def _calculate_evidence_consistency(
        self, features: Dict[str, Any], predicted_class_index: int
    ) -> Tuple[float, float, float]:
        """
        Weighted evidence score combining:
            - C_E_AF:   allele frequency consistency
            - C_E_FUNC: functional prediction consistency (SIFT/PolyPhen)

        Returns:
            C_E, C_E_AF, C_E_FUNC
        """
        W_AF = 0.6
        W_FUNC = 0.4

        af_value = float(features.get("Allele_Frequency", 0.0) or 0.0)
        is_pathogenic = predicted_class_index in (2, 3)

        # --- AF consistency ---
        # For pathogenic predictions: must be rare.
        if af_value > 0.01:            # >1% → strongly against pathogenic
            C_E_AF = 0.0
        elif af_value < 0.0001:        # ultra-rare
            C_E_AF = 1.0
        else:
            C_E_AF = 0.5               # weak/neutral

        # For benign predictions: common AF supports benign.
        if not is_pathogenic and af_value > 0.05:
            C_E_AF = 1.0

        # --- Functional scores ---
        sift = float(features.get("SIFT_Score", 0.5) or 0.5)
        polyphen = float(features.get("PolyPhen_Score", 0.5) or 0.5)

        # SIFT → lower is more damaging; PolyPhen → higher is more damaging
        functional_consensus = (1.0 - sift) + polyphen  # ~0–2 range

        if is_pathogenic and functional_consensus > 1.2:
            C_E_FUNC = 1.0
        elif (not is_pathogenic) and functional_consensus < 0.8:
            C_E_FUNC = 1.0
        else:
            C_E_FUNC = 0.5

        C_E = (W_AF * C_E_AF) + (W_FUNC * C_E_FUNC)
        return float(C_E), float(C_E_AF), float(C_E_FUNC)

    # --------------------------------------------------------------
    # 3. Data integrity consistency C_C (imputation flags)
    # --------------------------------------------------------------
    @staticmethod
    def _calculate_consistency_score(features: Dict[str, Any]) -> float:
        """
        Penalize if critical features (AF, SIFT) were imputed.
        Expect boolean flags:
            - Imputed_Allele_Frequency
            - Imputed_SIFT_Score
        """
        is_af_imputed = bool(features.get("Imputed_Allele_Frequency", False))
        is_sift_imputed = bool(features.get("Imputed_SIFT_Score", False))

        if is_af_imputed or is_sift_imputed:
            return 0.5  # degraded integrity
        return 1.0      # fully trusted

    # --------------------------------------------------------------
    # 4. Main routing logic
    # --------------------------------------------------------------
    def validate_variant(
        self, features: Dict[str, Any], y_proba: np.ndarray
    ) -> Dict[str, Any]:
        """
        Compute composite Agent Confidence Score C_A and:
            - route to Synthesizer (HIGH_CONFIDENCE) or
            - route to HITL (LOW_CONFIDENCE).
        """
        # 1) Model classification
        predicted_idx, C_M = self._get_classification(y_proba)
        predicted_class = PATHOGENICITY_LABELS.get(predicted_idx, "Unknown")

        # 2) Biological evidence
        C_E, C_E_AF, C_E_FUNC = self._calculate_evidence_consistency(
            features, predicted_idx
        )

        # 3) Data integrity
        C_C = self._calculate_consistency_score(features)

        # 4) Composite score
        C_A = (
            self.weights["model"] * C_M
            + self.weights["evidence"] * C_E
            + self.weights["consistency"] * C_C
        )

        C_A = float(C_A)

        # 5) Routing
        if C_A >= self.hitl_threshold:
            # Route to Synthesizer Agent (Step 6a)
            data_for_synth = {
                "prediction": predicted_class,
                "confidence": C_A * 100.0,  # Synthesizer expects percentage
                "topFeatures": (
                    f"AF Consistency: {C_E_AF:.2f}; "
                    f"Functional Consistency: {C_E_FUNC:.2f}"
                ),
                **features,
            }
            return {
                "status": "HIGH_CONFIDENCE",
                "confidence_score": round(C_A, 4),
                "predicted_class": predicted_class,
                "data_for_synthesizer": data_for_synth,
            }

        # Route to Human-in-the-loop escalation (Step 6b)
        return {
            "status": "LOW_CONFIDENCE",
            "confidence_score": round(C_A, 4),
            "predicted_class": predicted_class,
            "reason": (
                f"Composite score {C_A:.4f} below HITL threshold {self.hitl_threshold:.2f}. "
                f"Model confidence: {C_M:.2f}, Evidence consistency: {C_E:.2f}, "
                f"Data integrity: {C_C:.2f}."
            ),
        }

    def run_validation(
        self,
        ml_ready_csv_path: str,
        max_variants: int | None = None,
    ) -> Dict[str, Any]:
        """
        Streamlit-facing batch validator.

        Since you REMOVED the ML/DL prediction agent, we don't have y_proba.
        So for now this:
          - loads ml_ready_output.csv
          - treats ALL variants as LOW_CONFIDENCE that need manual review
          - returns empty high_confidence_reports and a list of low_confidence_variants
        """

        if not os.path.exists(ml_ready_csv_path):
            return {
                "status": "error",
                "stage": "validation",
                "error": f"ml_ready CSV not found: {ml_ready_csv_path}",
            }

        df = pd.read_csv(ml_ready_csv_path)

        # Optional row cap
        if max_variants is not None and max_variants > 0:
            df = df.head(max_variants)

        low_conf: List[Dict[str, Any]] = []

        for idx, row in df.iterrows():
            features = row.to_dict()

            low_conf.append(
                {
                    "variant_index": int(idx),
                    "prediction": "Unknown",
                    "confidence_score": 0.0,
                    "reason": (
                        "ML/DL prediction is disabled in this build; "
                        "variant routed to manual review."
                    ),
                    "raw_features": features,
                }
            )

        return {
            "status": "success",
            "ml_ready_csv": ml_ready_csv_path,
            "high_confidence_reports": [],     # none since no ML
            "low_confidence_variants": low_conf,
        }

# Optional quick demo
if __name__ == "__main__":  # pragma: no cover
    validator = ValidatorAgent()

    # High-confidence pathogenic example
    y1 = np.array([0.01, 0.02, 0.90, 0.05, 0.02])
    f1 = {
        "chrom": "chr11",
        "pos": "5226767",
        "gene": "GJB2",
        "Allele_Frequency": 0.00005,
        "SIFT_Score": 0.01,
        "PolyPhen_Score": 0.95,
        "Imputed_Allele_Frequency": False,
        "Imputed_SIFT_Score": False,
        "disease": "Hearing Loss, GJB2-related",
    }
    print("SCENARIO 1:", validator.validate_variant(f1, y1))
