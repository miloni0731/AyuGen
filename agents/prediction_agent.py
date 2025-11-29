# prediction_agent.py
# ---------------------------------------------------------------
# Loads AyuGen ML & DL models and runs per-variant predictions.
#
#  - Input:  1 row from ml_ready_output.csv (pandas Series)
#  - Output: np.ndarray of shape (5,) → class probabilities for
#            [Benign, Likely Benign, Pathogenic, Likely Pathogenic, Unknown]
#
# Internally:
#   1) Reconstructs training-time preprocessing:
#        - label encoders for categorical columns
#        - StandardScaler for numerical/float columns
#        - feature selection (selected_features)
#   2) Feeds selected features to:
#        - XGB model (final_model.pkl)
#        - DL model (TRIAL_best_model.h5 / TRIAL_model_final.h5)
#   3) Combines them with weighted average.
#
#  If DL model fails to load or predict (Lambda issues etc.),
#  it AUTOMATICALLY falls back to XGB-only instead of crashing.
# ---------------------------------------------------------------

from __future__ import annotations

import os
from typing import List, Dict, Any, Optional

import numpy as np
import pandas as pd
import joblib
import tensorflow as tf
from tensorflow import keras

# We trust our own saved model; allow Lambda deserialization
keras.config.enable_unsafe_deserialization()


class PredictionAgent:
    """
    PredictionAgent bridges preprocessing + ML + DL.

    Assumes artifact files exist under:
        ayugen/models/artifacts/

    Required artifacts:
        - final_model.pkl                (XGBoost model)
        - categorical_encoders.pkl       (dict[col] = LabelEncoder)
        - numerical_scaler.pkl           (StandardScaler, fit on scale_cols)
        - pipeline_config.pkl            (dict with selected_features, categorical_cols,
                                          numerical_cols, float_cols, target_col, ...)
        - TRIAL_best_model.h5 or TRIAL_model_final.h5 (Keras DL model, OPTIONAL)
        - TRIAL_feature_scaler.joblib    (StandardScaler for DL input features, OPTIONAL)
    """

    # Ensemble weights
    W_XGB = 0.6
    W_DL = 0.4

    def __init__(self, artifacts_dir: Optional[str] = None) -> None:
        # Resolve artifacts directory relative to this file if not provided
        if artifacts_dir is None:
            here = os.path.dirname(os.path.abspath(__file__))
            artifacts_dir = os.path.join(here, "..", "models", "artifacts")

        artifacts_dir = os.path.abspath(artifacts_dir)
        if not os.path.isdir(artifacts_dir):
            raise FileNotFoundError(f"Artifacts directory not found: {artifacts_dir}")

        self.artifacts_dir = artifacts_dir

        # These will be set in loaders
        self.pipeline_config: Dict[str, Any] = {}
        self.selected_features: List[str] = []
        self.categorical_cols: List[str] = []
        self.numerical_cols: List[str] = []
        self.float_cols: List[str] = []
        self.target_col: Optional[str] = None
        self.scale_cols: List[str] = []

        self.xgb_model = None
        self.categorical_encoders: Dict[str, Any] = {}
        self.numerical_scaler = None

        self.dl_scaler = None
        self.dl_model = None
        self.dl_enabled = False

        # Load all artifacts
        self._load_pipeline_config()
        self._load_ml_artifacts()
        self._load_dl_artifacts()

    # -----------------------------------------------------------
    # Artifact loading
    # -----------------------------------------------------------
    def _artifact_path(self, name: str) -> str:
        return os.path.join(self.artifacts_dir, name)

    def _load_pipeline_config(self) -> None:
        cfg_path = self._artifact_path("pipeline_config.pkl")
        if not os.path.exists(cfg_path):
            raise FileNotFoundError(f"pipeline_config.pkl not found in {self.artifacts_dir}")

        self.pipeline_config = joblib.load(cfg_path)

        self.selected_features = list(self.pipeline_config.get("selected_features", []))
        self.categorical_cols = list(self.pipeline_config.get("categorical_cols", []))
        self.numerical_cols = list(self.pipeline_config.get("numerical_cols", []))
        self.float_cols = list(self.pipeline_config.get("float_cols", []))
        self.target_col = self.pipeline_config.get("target_col")

        self.scale_cols = self.numerical_cols + self.float_cols

        if not self.selected_features:
            raise ValueError("pipeline_config.pkl does not contain 'selected_features'.")

    def _load_ml_artifacts(self) -> None:
        # XGB model
        xgb_path = self._artifact_path("final_model.pkl")
        if not os.path.exists(xgb_path):
            raise FileNotFoundError(f"final_model.pkl not found in {self.artifacts_dir}")
        self.xgb_model = joblib.load(xgb_path)

        # Categorical encoders
        enc_path = self._artifact_path("categorical_encoders.pkl")
        if not os.path.exists(enc_path):
            raise FileNotFoundError(f"categorical_encoders.pkl not found in {self.artifacts_dir}")
        self.categorical_encoders = joblib.load(enc_path)

        # Numerical scaler
        scaler_path = self._artifact_path("numerical_scaler.pkl")
        if not os.path.exists(scaler_path):
            raise FileNotFoundError(f"numerical_scaler.pkl not found in {self.artifacts_dir}")
        self.numerical_scaler = joblib.load(scaler_path)

    def _load_dl_artifacts(self) -> None:
        """
        Load DL scaler + model, but NEVER crash the pipeline.
        If anything fails, DL is disabled and XGB-only is used.
        """
        # Default: DL off
        self.dl_scaler = None
        self.dl_model = None
        self.dl_enabled = False

        # ---- DL feature scaler ----
        dl_scaler_path = self._artifact_path("TRIAL_feature_scaler.joblib")
        if not os.path.exists(dl_scaler_path):
            print(f"[WARN] TRIAL_feature_scaler.joblib not found in {self.artifacts_dir}. "
                  f"Deep model will be disabled; XGB-only predictions will be used.")
            return

        self.dl_scaler = joblib.load(dl_scaler_path)

        # ---- DL model (.h5) ----
        possible_models = ["TRIAL_best_model.h5", "TRIAL_model_final.h5"]
        dl_model_path = None

        for name in possible_models:
            candidate = self._artifact_path(name)
            if os.path.exists(candidate):
                dl_model_path = candidate
                break

        if dl_model_path is None:
            print(f"[WARN] No DL .h5 model found in {self.artifacts_dir}. "
                  f"Expected one of: {possible_models}. DL branch disabled.")
            return

        try:
            # safe_mode=False because the model contains a Lambda layer
            self.dl_model = keras.models.load_model(dl_model_path, safe_mode=False)
            self.dl_enabled = True
            print(f"[INFO] Loaded DL model: {os.path.basename(dl_model_path)}")
        except Exception as e:
            # This is where your Lambda shape / deserialization issues show up.
            print(f"[WARN] Failed to load DL model from {dl_model_path}: {e}")
            print("[WARN] Continuing with XGB-only predictions.")
            self.dl_model = None
            self.dl_enabled = False

    # -----------------------------------------------------------
    # Public property used by OrchestrationAgent
    # -----------------------------------------------------------
    @property
    def required_features(self) -> List[str]:
        """Features the orchestrator must supply from ml_ready_output.csv."""
        return self.selected_features

    # -----------------------------------------------------------
    # Internal preprocessing for a single row
    # -----------------------------------------------------------
    def _normalize_category_value(self, val: Any) -> str:
        """
        Normalization step that matches your training code:
        - cast to str
        - lowercase
        - replace '_' with ' '
        """
        return str(val).lower().replace("_", " ")

    def _safe_label_encode(self, encoder, value: Any) -> int:
        """
        Encode a single categorical value using a pre-fitted LabelEncoder.

        If the value was unseen in training:
            - if 'unknown' exists among classes_, map to it
            - else map to the first class.
        """
        norm_val = self._normalize_category_value(value)
        classes = list(encoder.classes_)
        if norm_val not in classes:
            if "unknown" in classes:
                norm_val = "unknown"
            else:
                norm_val = classes[0]
        return int(encoder.transform([norm_val])[0])

    def _preprocess_row_for_models(self, row: pd.Series) -> np.ndarray:
        """
        Reconstruct training-time preprocessing on a single row from ml_ready_output.csv.

        Steps:
            1) Wrap into DataFrame with one row.
            2) Categorical encoders (label encoding).
            3) Numerical scaler (StandardScaler) on scale_cols.
            4) Select 'selected_features' in the correct order.

        Returns:
            numpy array of shape (1, n_features)
        """
        df = row.to_frame().T.copy()  # shape (1, n_cols)

        # 1) Categorical encoding
        for col in self.categorical_cols:
            if col not in df.columns:
                df[col] = ["unknown"]
            encoder = self.categorical_encoders.get(col)
            if encoder is None:
                continue
            df[col] = df[col].apply(lambda v: self._safe_label_encode(encoder, v))

        # 2) Ensure all scale_cols exist
        for col in self.scale_cols:
            if col not in df.columns:
                df[col] = 0.0

        # 3) Apply StandardScaler on scale_cols
        if self.scale_cols:
            df[self.scale_cols] = self.numerical_scaler.transform(df[self.scale_cols])

        # 4) Ensure all selected_features exist
        for col in self.selected_features:
            if col not in df.columns:
                df[col] = 0.0

        X = df[self.selected_features].astype(float).values  # shape (1, n_features)
        return X

    # -----------------------------------------------------------
    # Public: main API used by OrchestrationAgent
    # -----------------------------------------------------------
    def predict_proba_row(self, row: pd.Series) -> np.ndarray:
        """
        Main entrypoint.

        Args:
            row: single row from ml_ready_output.csv (Series)

        Returns:
            np.ndarray of shape (5,) with class probabilities.
            - If DL branch works: weighted XGB + DL ensemble
            - If DL branch is disabled: XGB-only (normalized)
        """
        # Preprocess row into features
        X = self._preprocess_row_for_models(row)  # shape (1, n_features)

        # ----------------- XGB branch (always) -----------------
        proba_xgb = self.xgb_model.predict_proba(X)[0]  # (5,)
        proba_xgb = np.clip(proba_xgb, 0.0, 1.0)
        if proba_xgb.sum() > 0:
            proba_xgb /= proba_xgb.sum()

        # ----------------- DL branch (optional) ----------------
        if self.dl_enabled and self.dl_model is not None and self.dl_scaler is not None:
            try:
                X_dl = self.dl_scaler.transform(X)
                proba_dl = self.dl_model.predict(X_dl, verbose=0)[0]  # (5,)
                proba_dl = np.clip(proba_dl, 0.0, 1.0)
                if proba_dl.sum() > 0:
                    proba_dl /= proba_dl.sum()

                # Ensemble
                final_proba = self.W_XGB * proba_xgb + self.W_DL * proba_dl
                final_proba = final_proba / final_proba.sum()
                return final_proba.astype(float)
            except Exception as e:
                print(f"[WARN] DL model prediction failed: {e}")
                print("[WARN] Falling back to XGB-only probabilities.")
                self.dl_enabled = False  # disable to avoid repeated errors

        # ----------------- Fallback: XGB-only ------------------
        return proba_xgb.astype(float)


# Optional manual CLI test (doesn't run inside Streamlit)
if __name__ == "__main__":  # pragma: no cover
    here = os.path.dirname(os.path.abspath(__file__))
    root = os.path.abspath(os.path.join(here, "..", ".."))
    sample_csv = os.path.join(root, "data", "work", "sample_inputs", "ml_ready_output.csv")

    if os.path.exists(sample_csv):
        df_sample = pd.read_csv(sample_csv)
        row0 = df_sample.iloc[0]

        agent = PredictionAgent()
        proba = agent.predict_proba_row(row0)
        print("Predicted probabilities:", proba)
        print("Sum:", proba.sum())
    else:
        print("Sample ml_ready_output.csv not found – manual test skipped.")
