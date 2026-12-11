"""MediCore Streamlit ETL & Data Operations Console (Modern Light Theme)."""

import sys
from pathlib import Path
import pandas as pd
import streamlit as st

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.append(str(PROJECT_ROOT))

from etl.pipeline import run_pipeline
from etl.validate import detect_duplicates, validate_entity

st.set_page_config(
    page_title="MediCore — ETL & Data Ops",
    page_icon="🩺",
    layout="wide",
)

st.markdown(
    """
    <style>
      .stApp { background-color: #F5F8FC; color: #0F172A; }
      div[data-testid="stMetric"] {
        background: #FFFFFF;
        border: 1px solid #E2E8F0;
        border-radius: 12px;
        padding: 14px 18px;
      }
    </style>
    """,
    unsafe_allow_html=True,
)

ENTITY_MAP = {
    "patients": ("patients.csv", "csv", ["email"]),
    "providers": ("providers.json", "json", ["email"]),
    "departments": ("departments.csv", "csv", ["name"]),
    "appointments": ("appointments.json", "json", ["patient_id", "provider_id", "appointment_date", "start_time"]),
    "encounters": ("encounters.csv", "csv", []),
    "diagnoses": ("diagnoses.csv", "csv", ["diagnosis_code"]),
    "medications": ("medications.csv", "csv", ["medication_name"]),
    "prescriptions": ("prescriptions.csv", "csv", []),
    "invoices": ("invoices.csv", "csv", ["invoice_id"]),
    "payments": ("payments.csv", "csv", ["transaction_id"]),
}

st.title("🩺 MediCore — Data Upload & ETL Operations")
st.caption("Upload source CSV/JSON datasets, inspect validation diagnostics, or run the full ETL pipeline.")

entity = st.selectbox("Select target entity", list(ENTITY_MAP.keys()))
filename, expected_fmt, natural_keys = ENTITY_MAP[entity]

uploaded_file = st.file_uploader(
    f"Upload a .{expected_fmt} file for {entity}",
    type=[expected_fmt],
    help="Validates schema rules, saves to data/source/, and optionally triggers ETL loading.",
)

if uploaded_file is not None:
    try:
        df = (
            pd.read_csv(uploaded_file)
            if expected_fmt == "csv"
            else pd.read_json(uploaded_file, orient="records")
        )
    except Exception as exc:
        st.error(f"Failed to parse uploaded file: {exc}")
        st.stop()

    dup_errs = (
        detect_duplicates(df, natural_keys)
        if natural_keys and all(k in df.columns for k in natural_keys)
        else []
    )
    cleaned_df, val_errs = validate_entity(df, entity)
    all_errs = dup_errs + val_errs

    c1, c2, c3 = st.columns(3)
    c1.metric("Extracted Rows", len(df))
    c2.metric("Valid Rows", len(cleaned_df))
    c3.metric("Rejected Rows", len(df) - len(cleaned_df))

    if all_errs:
        with st.expander(f"Validation Diagnostics ({len(all_errs)})", expanded=True):
            for err in all_errs[:50]:
                st.warning(err)

    st.subheader("Data Preview (First 15 Rows)")
    st.dataframe(cleaned_df.head(15), use_container_width=True)

    source_dir = PROJECT_ROOT / "data" / "source"
    source_dir.mkdir(parents=True, exist_ok=True)
    target_path = source_dir / filename
    uploaded_file.seek(0)
    target_path.write_bytes(uploaded_file.getbuffer())
    st.success(f"Saved source dataset to `{target_path}`")

    if st.button("Run Full ETL Pipeline", type="primary"):
        with st.spinner("Running ETL pipeline…"):
            try:
                stats = run_pipeline()
                st.success("ETL pipeline completed!")
                st.json(
                    {
                        "extracted": stats.extracted,
                        "rejected": stats.rejected,
                        "transformed": stats.transformed,
                        "loaded": stats.loaded,
                        "entities": stats.entity_counts,
                    }
                )
            except Exception as exc:
                st.error(f"ETL pipeline failed: {exc}")
else:
    st.info("Upload a CSV or JSON file above to validate and preview before loading.")
