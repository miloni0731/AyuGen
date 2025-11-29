# app.py
# -----------------------------------------------------------------------------
# AyuGen Streamlit App
#
# Run from project root:
#   streamlit run app.py
#
# Requirements:
#   - Package layout:
#       AyuGen/
#         app.py  <-- this file
#         ayugen/
#           agents/
#             orchestrator_agent.py
#             annotation_agent.py
#             prediction_agent.py
#             validator_agent.py
#             synthesizer_agent.py
#           parsers/
#           annotators/
#           preprocessing/
#           models/artifacts/...
#   - Java installed and on PATH
#   - dbNSFP database + search_dbNSFP49a.class in data/dbnsfp
#   - .streamlit/secrets.toml with:
#         GEMINI_API_KEY = "your_key_here"
# -----------------------------------------------------------------------------

import os
import time
import uuid
from pathlib import Path
from typing import Optional

import streamlit as st
import pandas as pd

from agents.orchestrator_agent import OrchestrationAgent
from annotators.dbnsfp_annotator import DbNSFPConfig





@st.cache_resource
def get_orchestrator(
    dbnsfp_dir: str,
    work_dir: str,
    genome_version: str,
    java_memory: str,
    hitl_threshold: float,
) -> OrchestrationAgent:
    """
    Cached constructor for OrchestrationAgent.
    Keeps agents in memory across reruns.
    """
    return OrchestrationAgent(
        dbnsfp_dir=dbnsfp_dir,
        work_root=work_dir,
        genome_version=genome_version,
        java_memory=java_memory,
        hitl_threshold=hitl_threshold,
    )

# -----------------------------------------------------------------------------
# PATH / CONFIG HELPERS
# -----------------------------------------------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parent
DEFAULT_DATA_DIR = PROJECT_ROOT / "data"
DEFAULT_DBNSFP_DIR = DEFAULT_DATA_DIR / "dbnsfp"
DEFAULT_WORK_DIR = DEFAULT_DATA_DIR / "work"
DEFAULT_UPLOAD_DIR = DEFAULT_DATA_DIR / "uploads"


def ensure_dir(path: Path) -> Path:
    path.mkdir(parents=True, exist_ok=True)
    return path


# -----------------------------------------------------------------------------
# STREAMLIT PAGE CONFIG
# -----------------------------------------------------------------------------

st.set_page_config(
    page_title="AyuGen – Variant Interpretation",
    page_icon="🧬",
    layout="wide",
)

st.title("🧬 AyuGen – Agentic Genomic Variant Interpretation")
st.caption(
    "End-to-end pipeline: Annotation → ML/DL Prediction → Validation → LLM Report Synthesis"
)

# -----------------------------------------------------------------------------
# SIDEBAR – PIPELINE CONFIG
# -----------------------------------------------------------------------------

st.sidebar.header("⚙️ Pipeline Configuration")

# dbNSFP directory
dbnsfp_dir_str = st.sidebar.text_input(
    "dbNSFP directory (must contain search_dbNSFP49a.class):",
    value=str(DEFAULT_DBNSFP_DIR),
)

dbnsfp_dir = Path(dbnsfp_dir_str).expanduser().resolve()

# Work dir
work_dir_str = st.sidebar.text_input(
    "Work directory (for intermediate outputs):",
    value=str(DEFAULT_WORK_DIR),
)
work_dir = ensure_dir(Path(work_dir_str).expanduser().resolve())

# Genome version
genome_version = st.sidebar.selectbox(
    "Genome version:",
    options=["hg38", "hg19", "hg18"],
    index=0,
)

# Java memory
java_memory = st.sidebar.selectbox(
    "Java memory for dbNSFP:",
    options=["4g", "5g", "6g", "8g"],
    index=1,
)

# HITL threshold
hitl_threshold = st.sidebar.slider(
    "Human-in-the-loop (HITL) confidence threshold:",
    min_value=0.5,
    max_value=0.99,
    value=0.90,
    step=0.01,
)

# Max variants (for demo speed)
max_variants: Optional[int] = st.sidebar.number_input(
    "Max variants to process (0 = no limit):",
    min_value=0,
    max_value=5000,
    value=50,
    step=10,
)
if max_variants == 0:
    max_variants = None

st.sidebar.markdown("---")
st.sidebar.markdown("**Note:** Gemini API key must be set in `.streamlit/secrets.toml`.")


# -----------------------------------------------------------------------------
# MAIN – FILE UPLOAD + RUN
# -----------------------------------------------------------------------------

st.subheader("1️⃣ Upload VCF or CSV")

uploaded_file = st.file_uploader(
    "Upload a VCF or CSV file with variants",
    type=["vcf", "csv"],
    help="The file will be annotated using dbNSFP, cleaned, scored by ML/DL models, validated, and summarized.",
)

target_col = st.text_input(
    "Optional: target / ClinVar column name in dbNSFP TSV (if present)",
    value="",
    help="If your dbNSFP TSV contains a pathogenicity label column (e.g., 'clinvar_clnsig'), "
         "enter its exact name here. Leave blank if not applicable.",
)

run_button = st.button("🚀 Run AyuGen Pipeline", type="primary", use_container_width=True)

# -----------------------------------------------------------------------------
# VALIDATE BASIC CONDITIONS
# -----------------------------------------------------------------------------

if run_button:
    if uploaded_file is None:
        st.error("Please upload a VCF or CSV file first.")
        st.stop()

    if not dbnsfp_dir.exists():
        st.error(f"dbNSFP directory not found: `{dbnsfp_dir}`. "
                 "Please check the path in the sidebar.")
        st.stop()

    search_class = dbnsfp_dir / "search_dbNSFP49a.class"
    if not search_class.exists():
        st.error(
            f"`search_dbNSFP49a.class` not found in `{dbnsfp_dir}`.\n\n"
            "Make sure you have extracted the dbNSFP bundle correctly."
        )
        st.stop()

    # -------------------------------------------------------------------------
    # SAVE UPLOADED FILE TO DISK
    # -------------------------------------------------------------------------
    upload_dir = ensure_dir(DEFAULT_UPLOAD_DIR)
    file_ext = uploaded_file.name.split(".")[-1].lower()
    file_suffix = ".vcf" if file_ext == "vcf" else ".csv"

    unique_id = uuid.uuid4().hex[:8]
    stored_path = upload_dir / f"input_{unique_id}{file_suffix}"

    with open(stored_path, "wb") as f:
        f.write(uploaded_file.read())

    st.success(f"Uploaded file saved to `{stored_path}`")

    # -------------------------------------------------------------------------
    # RUN ORCHESTRATOR
    # -------------------------------------------------------------------------
    st.subheader("2️⃣ Running AyuGen Agentic Pipeline")
    progress_placeholder = st.empty()
    log_placeholder = st.empty()

    try:
        progress_placeholder.info("Initializing OrchestrationAgent...")

        orchestrator = OrchestrationAgent(
            dbnsfp_dir=str(dbnsfp_dir),
            work_dir=str(work_dir),
            genome_version=genome_version,
            java_memory=java_memory,
            hitl_threshold=hitl_threshold,
         )
        #orchestrator = get_orchestrator(str(work_dir))

        progress_placeholder.info("Running full pipeline (annotation → prediction → validation → synthesis)...")

        t0 = time.time()
        # result = orchestrator.run(
        #     uploaded_file_path=str(stored_path),
        #     genome_version=genome_version,
        #     java_mem=java_memory,
        #     target_column=target_col if target_col.strip() else None,
        # )
        result = orchestrator.run(
            input_path=str(stored_path),
            target_col=target_col if target_col.strip() else None,
            max_variants=max_variants,
          )

        elapsed = time.time() - t0

    except Exception as e:
        st.error(f"Pipeline failed: {e}")
        st.stop()

    if result.get("status") != "success":
        st.error(
            f"Pipeline returned error at stage `{result.get('stage', 'unknown')}`:\n\n"
            f"{result.get('error', 'Unknown error')}"
        )
        st.stop()

    run_dir = result["run_dir"]
    ml_ready_csv = result["ml_ready_csv"]
    high_confidence = result.get("high_confidence_reports", [])
    low_confidence = result.get("low_confidence_variants", [])

    progress_placeholder.success(
        f"Pipeline completed in {elapsed:.1f} seconds. "
        f"Work directory: `{run_dir}`"
    )

    # -------------------------------------------------------------------------
    # SUMMARY SECTION
    # -------------------------------------------------------------------------
    st.subheader("3️⃣ Summary")

    col1, col2, col3 = st.columns(3)

    total_variants = len(high_confidence) + len(low_confidence)

    col1.metric("Total variants processed", total_variants)
    col2.metric("High-confidence reports", len(high_confidence))
    col3.metric("Low-confidence (HITL) variants", len(low_confidence))

    st.markdown(
        f"- **ML-ready CSV:** `{ml_ready_csv}`  \n"
        f"- **Run directory:** `{run_dir}`"
    )

    # -------------------------------------------------------------------------
    # HIGH-CONFIDENCE REPORTS
    # -------------------------------------------------------------------------
    st.subheader("4️⃣ High-Confidence Variant Reports")

    if not high_confidence:
        st.info("No high-confidence variants. All variants require human review.")
    else:
        for i, item in enumerate(high_confidence, start=1):
            with st.expander(
                f"Variant #{i} – {item.get('prediction', 'Unknown')} "
                f"(Confidence: {item.get('confidence_score', 0)*100:.1f}%)",
                expanded=(i == 1),
            ):
                # Clinical report (Markdown from SynthesizerAgent)
                report_md = item.get("report_markdown", "")
                st.markdown(report_md)

                # Optional details
                with st.expander("🔬 Raw features (debug)", expanded=False):
                    raw_features = item.get("raw_features", {})
                    st.json(raw_features)

    # -------------------------------------------------------------------------
    # LOW-CONFIDENCE / HITL VARIANTS
    # -------------------------------------------------------------------------
    st.subheader("5️⃣ Low-Confidence Variants (Human-in-the-Loop)")

    if not low_confidence:
        st.success("No low-confidence variants – all high-confidence.")
    else:
        # Build a compact dataframe view
        rows = []
        for item in low_confidence:
            rf = item.get("raw_features", {})
            rows.append(
                {
                    "Variant_Index": item.get("variant_index"),
                    "Prediction": item.get("prediction"),
                    "Confidence_Score": item.get("confidence_score"),
                    "Reason": item.get("reason"),
                    "Chrom": rf.get("chrom") or rf.get("#CHROM") or "",
                    "Pos": rf.get("pos") or rf.get("POS") or "",
                    "Gene": rf.get("Gene") or rf.get("gene") or "",
                }
            )

        df_low = pd.DataFrame(rows)
        st.dataframe(df_low, use_container_width=True)

        with st.expander("🔍 Inspect full raw records", expanded=False):
            st.write("Each record includes the original cleaned feature row from `ml_ready_output.csv`.")
            for i, item in enumerate(low_confidence, start=1):
                st.markdown(f"**Variant #{i}**")
                st.json(item.get("raw_features", {}))
                st.markdown("---")

    st.success("✅ AyuGen pipeline run complete.")


# -----------------------------------------------------------------------------
# FOOTER
# -----------------------------------------------------------------------------

st.markdown("---")
st.caption(
    "AyuGen • Agentic AI for genomic variant interpretation • "
    "Annotation (dbNSFP) → ML/DL models → Validation → Gemini-based report synthesis."
)
