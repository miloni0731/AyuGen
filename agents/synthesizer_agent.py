# synthesizer_agent.py
# ---------------------------------------------------------------
# SynthesizerAgent using Hugging Face InferenceClient
# ---------------------------------------------------------------

import os
import time
from functools import lru_cache
from typing import Dict, Any, Optional

try:
    import streamlit as st
except Exception:  # pragma: no cover
    st = None

try:
    from huggingface_hub import InferenceClient
except ImportError:
    InferenceClient = None   # will be handled gracefully


SYSTEM_PROMPT = """
You are **AyuGen Synthesizer**, a clinical genetics reporting agent.
Your task is to convert structured variant data into a concise,
clinically useful genetic report in Markdown.

Follow EXACTLY this structure:

I. Variant & Patient Context
II. Pathogenicity Classification
III. Evidence Summary
IV. Clinical Interpretation & Recommendation
V. Limitations & Next Steps

No extra sections. No disclaimers. No internal agent details.
"""


# -------------------------------------------------------------------
# Helpers: token, model, task
# -------------------------------------------------------------------
def _load_api_token() -> Optional[str]:
    token = None
    if st is not None:
        try:
            token = st.secrets.get("HF_TOKEN", None)
        except Exception:
            token = None

    if not token:
        token = os.getenv("HF_TOKEN")

    return token


def _load_model_name(default: str = "Falconsai/text_summarization") -> str:
    """
    You can override via:
      - st.secrets["HF_MODEL"]
      - env var HF_MODEL
    """
    model = default
    if st is not None:
        try:
            model = st.secrets.get("HF_MODEL", model)
        except Exception:
            pass

    model = os.getenv("HF_MODEL", model)
    return model


def _load_task(default: str = "text-generation") -> str:
    """
    Optional task override:
      - st.secrets["HF_TASK"]
      - env var HF_TASK

    Examples:
      HF_TASK="text-generation"       # for chat / instruct models
      HF_TASK="summarization"         # for models like Falconsai/text_summarization
    """
    task = default
    if st is not None:
        try:
            task = st.secrets.get("HF_TASK", task)
        except Exception:
            pass

    task = os.getenv("HF_TASK", task)
    return task


@lru_cache(maxsize=1)
def get_hf_client(api_token: str, model_name: str) -> InferenceClient:
    if InferenceClient is None:
        raise ImportError(
            "huggingface_hub is not installed or InferenceClient not available. "
            "Install it with: pip install huggingface_hub"
        )

    return InferenceClient(
        model=model_name,
        token=api_token,
    )


# -------------------------------------------------------------------
# SynthesizerAgent
# -------------------------------------------------------------------
class SynthesizerAgent:
    def __init__(
        self,
        max_attempts: int = 3,
        timeout: int = 30,
        api_token: Optional[str] = None,
        model_name: Optional[str] = None,
        task: Optional[str] = None,
    ) -> None:
        self.api_key = api_token or _load_api_token()
        if not self.api_key:
            raise RuntimeError(
                "HF_TOKEN is not set. Add it to .streamlit/secrets.toml "
                "or as an environment variable HF_TOKEN."
            )

        self.model_name = model_name or _load_model_name()
        self.task = task or _load_task()  # <--- NEW
        self.max_attempts = max_attempts
        self.timeout = timeout

        self.client = get_hf_client(self.api_key, self.model_name)

    # ---------------------------------------------------------------
    # Prompt construction
    # ---------------------------------------------------------------
    @staticmethod
    def _build_prompt(data: Dict[str, Any]) -> str:
        return f"""{SYSTEM_PROMPT}

Variant details:
- Variant: {data.get('chrom', 'NA')}:{data.get('pos', 'NA')} {data.get('ref', 'N')}>{data.get('alt', 'N')}
- Gene: {data.get('gene', 'NA')}
- Condition: {data.get('disease', 'NA')}
- Predicted Classification: {data.get('prediction', 'Unknown')}
- Model Confidence: {data.get('confidence', 0):.2f}%
- Key Features: {data.get('topFeatures', 'Not available')}

Write the final report in Markdown using the exact 5-section structure.
"""

    # ---------------------------------------------------------------
    # Core LLM call via HF InferenceClient
    # ---------------------------------------------------------------
    def _call_llm(self, prompt: str) -> str:
        """
        Unified HF model caller that supports:
          - text-generation
          - summarization
          - fallback __call__
        """
        last_error = None
        task = (self.task or "text-generation").lower()

        for attempt in range(self.max_attempts):
            try:
                # --------------------------------------------------
                # 1) Summarization models (NO extra parameters allowed)
                # --------------------------------------------------
                if task == "summarization" and hasattr(self.client, "summarization"):
                    resp = self.client.summarization(prompt)
                    # Summarization returns { "summary_text": "..." }
                    if isinstance(resp, dict) and "summary_text" in resp:
                        return resp["summary_text"].strip()
                    return str(resp).strip()

                # --------------------------------------------------
                # 2) Text-generation models (supports extra params)
                # --------------------------------------------------
                if hasattr(self.client, "text_generation"):
                    resp = self.client.text_generation(
                        prompt,
                        max_new_tokens=800,
                        temperature=0.4,
                        top_p=0.9,
                    )
                    if isinstance(resp, str):
                        return resp.strip()

                    text = getattr(resp, "generated_text", None)
                    return (text or str(resp)).strip()

                # --------------------------------------------------
                # 3) Fallback (__call__) for unknown models
                # --------------------------------------------------
                resp = self.client(
                    prompt,
                    max_new_tokens=800,
                    temperature=0.4,
                    top_p=0.9,
                )

                if isinstance(resp, str):
                    return resp.strip()

                text = getattr(resp, "generated_text", None)
                return (text or str(resp)).strip()

            except Exception as e:
                last_error = e
                if attempt == self.max_attempts - 1:
                    break
                time.sleep(2 ** attempt)

        raise RuntimeError(f"InferenceClient call failed: {last_error}")

    # ---------------------------------------------------------------
    # Public: main synthesis API
    # ---------------------------------------------------------------
    def synthesize(self, data: Dict[str, Any]) -> str:
        prompt = self._build_prompt(data)
        return self._call_llm(prompt)

    # ---------------------------------------------------------------
    # Public: Orchestrator API
    # ---------------------------------------------------------------
    def generate_report(self, validation_result: dict) -> dict:
        if isinstance(validation_result, dict):
            data = validation_result.get("data_for_synthesizer", validation_result)
        else:
            data = validation_result

        report_md = self.synthesize(data)

        return {
            "report_markdown": report_md,
            "raw_input": data,
        }


if __name__ == "__main__":  # pragma: no cover
    example = {
        "chrom": "chr11",
        "pos": "5226767",
        "ref": "A",
        "alt": "G",
        "gene": "GJB2",
        "disease": "Hearing Loss, GJB2-related",
        "prediction": "Likely Pathogenic",
        "confidence": 98.5,
        "topFeatures": "Ultra-rare AF; damaging SIFT; damaging PolyPhen",
    }
    agent = SynthesizerAgent()
    print(agent.synthesize(example))
