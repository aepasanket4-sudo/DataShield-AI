import hashlib
import plotly.express as px
import streamlit as st
import pandas as pd
import plotly.graph_objects as go
from modules.export_security import dataframe_to_safe_csv
from modules.excel_reporter import build_comprehensive_excel_report
from modules.disclosure_analyzer import analyze_sensitive_disclosure
from modules.t_closeness import evaluate_t_closeness
from modules.l_diversity import evaluate_l_diversity
from modules.privacy_analyzer import analyze_column_privacy
from modules.file_handler import load_dataset, validate_upload
from modules.data_profiler import (
    build_column_profile,
    get_dataset_summary,
    get_numeric_summary,
    get_categorical_summary,
)
from modules.pii_detector import detect_pii
from modules.privacy_risk import assess_privacy_risk
from modules.anonymizer import apply_anonymization
from modules.generalizer import (
    apply_generalization,
    get_generalization_support,
    identify_generalization_column,
)
from modules.utility_evaluator import evaluate_utility
from modules.k_anonymity import evaluate_k_anonymity
from modules.optimization_engine import (
    generate_strategies,
    evaluate_generated_strategies,
)
from modules.privacy_compliance import evaluate_privacy_compliance

st.set_page_config(
    page_title="DataShield AI",
    page_icon="🛡️",
    layout="wide",
    initial_sidebar_state="expanded"
)

st.markdown("""
<style>

.stApp {
    background-color: var(--background-color);
}

[data-testid="stSidebar"] {
    border-right: 1px solid rgba(148, 163, 184, 0.25);
}

[data-testid="stSidebar"] [role="radiogroup"] label {
    padding: 4px 6px;
    border-radius: 6px;
}

[data-testid="stMetric"] {
    background-color: var(--secondary-background-color);
    padding: 14px 16px;
    border-radius: 10px;
    border: 1px solid rgba(148, 163, 184, 0.25);
}

.stButton > button,
.stDownloadButton > button {
    border-radius: 8px;
    font-weight: 600;
}

.stButton > button[kind="primary"] {
    background-color: #059669;
    color: #FFFFFF;
    border: none;
}

.stButton > button[kind="primary"]:hover {
    background-color: #047857;
    color: #FFFFFF;
}

[data-testid="stDataFrame"] {
    border: 1px solid rgba(148, 163, 184, 0.25);
    border-radius: 8px;
    overflow-x: auto;
}

.block-container {
    padding-top: 2rem;
    padding-bottom: 2rem;
}

@media (max-width: 768px) {
    .block-container {
        padding-left: 1rem;
        padding-right: 1rem;
        padding-top: 1.25rem;
    }

    [data-testid="stMetric"] {
        padding: 10px 12px;
    }
}

</style>
""", unsafe_allow_html=True)


# --------------------------------------------------
# HEADER
# --------------------------------------------------

st.title("🛡️ DataShield AI")
st.caption(
    "Intelligent Data Privacy Risk Detection and Privacy-Utility Optimization"
)


# --------------------------------------------------
# SESSION STATE
# --------------------------------------------------

if "dataset" not in st.session_state:
    st.session_state.dataset = None

if "dataset_name" not in st.session_state:
    st.session_state.dataset_name = None

if "pii_results" not in st.session_state:
    st.session_state.pii_results = None

if "risk_results" not in st.session_state:
    st.session_state.risk_results = None
    
if "protected_dataset" not in st.session_state:
    st.session_state.protected_dataset = None

if "utility_results" not in st.session_state:
    st.session_state.utility_results = None

if "k_results" not in st.session_state:
    st.session_state.k_results = None

if "optimization_results" not in st.session_state:
    st.session_state.optimization_results = None

if "optimization_ranking" not in st.session_state:
    st.session_state.optimization_ranking = None

if "optimization_datasets" not in st.session_state:
    st.session_state.optimization_datasets = None

if "optimization_applied" not in st.session_state:
    st.session_state.optimization_applied = False

if "ld_result" not in st.session_state:
    st.session_state.ld_result = None

if "tc_result" not in st.session_state:
    st.session_state.tc_result = None

if "disclosure_result" not in st.session_state:
    st.session_state.disclosure_result = None

if "compliance_result" not in st.session_state:
    st.session_state.compliance_result = None

if "comprehensive_report" not in st.session_state:
    st.session_state.comprehensive_report = None

if "uploaded_file_signature" not in st.session_state:
    st.session_state.uploaded_file_signature = None

if "anonymization_actions" not in st.session_state:
    st.session_state.anonymization_actions = None

if "anonymization_city_level" not in st.session_state:
    st.session_state.anonymization_city_level = None

if "applied_strategy_name" not in st.session_state:
    st.session_state.applied_strategy_name = None
    
# --------------------------------------------------
# NAVIGATION
# --------------------------------------------------

# DataShield AI Sidebar Branding

with st.sidebar:

    st.markdown(
        '<div style="text-align:center; padding:12px 4px 8px;">'
        '<div style="font-size:42px; line-height:1.1;">🛡️</div>'
        '<h2 style="color:#10B981; margin:6px 0 4px; font-size:22px; font-weight:700;">DataShield AI</h2>'
        '<p style="opacity:0.75; font-size:12px; margin:0;">Intelligent Data Privacy Platform</p>'
        '<hr style="border:none; border-top:1px solid rgba(148,163,184,0.3); margin:16px 0 8px;">'
        '</div>',
        unsafe_allow_html=True
    )

page = st.sidebar.radio(
    "Navigation",
    [
        "Overview",
        "Upload Dataset",
        "Data Profiler",
        "PII Detection",
        "Privacy Risk Analyzer",
        "Anonymization",
        "Privacy-Utility Evaluation",
        "Privacy-Utility Optimization",
        "k-Anonymity Analysis",
        "l-Diversity Analysis",
        "t-Closeness Analysis",
        "Sensitive Disclosure Analysis",
        "Advanced Privacy Analysis",
        "Privacy Compliance Dashboard",
    ],
)
with st.sidebar:

    st.markdown(
        '<div style="margin-top:24px; padding:12px; border-radius:10px; '
        'background:rgba(16,185,129,0.08); border:1px solid rgba(16,185,129,0.28); text-align:center;">'
        '<p style="color:#10B981; font-weight:600; margin:0; font-size:13px;">🛡️ Data Protection</p>'
        '<p style="opacity:0.75; font-size:11px; margin:4px 0 0;">Privacy • Security • Utility</p>'
        '</div>',
        unsafe_allow_html=True
    )


# --------------------------------------------------
# SHARED HELPERS
# --------------------------------------------------

def _select_analysis_dataset(page_prefix, default_to_protected=False):
    """
    Allow users to choose between Original Dataset and Protected Dataset when
    both are available, and always display the active analysis source.
    """
    original_df = st.session_state.dataset
    protected_df = st.session_state.protected_dataset

    if protected_df is not None:
        options = ["Original Dataset", "Protected Dataset"]
        default_index = 1 if default_to_protected else 0
        source = st.radio(
            "Dataset to analyze",
            options=options,
            index=default_index,
            horizontal=True,
            key=f"{page_prefix}_dataset_source",
        )
        selected_df = protected_df if source == "Protected Dataset" else original_df
    else:
        source = "Original Dataset"
        selected_df = original_df

    st.caption(f"Analyzing: **{source}** ({st.session_state.dataset_name})")
    return selected_df, source


# --------------------------------------------------
# OVERVIEW PAGE
# --------------------------------------------------

if page == "Overview":

    st.subheader("Welcome to DataShield AI")

    st.write(
        "Inspect datasets, understand their quality, detect personal "
        "information, and progressively prepare them for privacy-aware analysis."
    )

    st.info(
        "Workflow: Upload Dataset → Profile & Detect PII → Assess Risk → "
        "Anonymize or Optimize → Evaluate k-Anonymity, l-Diversity, "
        "t-Closeness & Disclosure → Unified Compliance Report."
    )

    if st.session_state.dataset is not None:

        df = st.session_state.dataset

        st.success(
            f"Loaded dataset: {st.session_state.dataset_name}"
        )

        c1, c2, c3 = st.columns(3)

        c1.metric("Rows", f"{len(df):,}")
        c2.metric("Columns", f"{len(df.columns):,}")
        c3.metric(
            "Duplicate rows",
            f"{int(df.duplicated().sum()):,}"
        )

    else:
        st.write("Upload a CSV or Excel file to begin.")
        

elif page == "l-Diversity Analysis":

    st.header("l-Diversity Analysis")

    st.write(
        "Evaluate whether each group of records "
        "contains sufficient diversity in sensitive attributes."
    )

    if st.session_state.dataset is None:

        st.warning("Please upload a dataset first.")

    else:

        df, source_label = _select_analysis_dataset("ld", default_to_protected=False)

        st.subheader("Analysis Configuration")

        quasi_columns = st.multiselect(
            "Select Quasi-Identifier Columns",
            options=list(df.columns),
            key="ld_quasi_columns"
        )

        sensitive_column = st.selectbox(
            "Select Sensitive Attribute",
            options=list(df.columns),
            key="ld_sensitive_column"
        )

        l_value = st.slider(
            "Minimum Diversity (l)",
            min_value=2,
            max_value=10,
            value=2,
            key="ld_value"
        )

        if st.button(
            "Run l-Diversity Analysis",
            type="primary"
        ):

            try:

                result = evaluate_l_diversity(
                    df,
                    quasi_columns,
                    sensitive_column,
                    l=l_value
                )
                result["analyzed_source"] = source_label

                st.session_state.ld_result = result

                st.success("l-Diversity analysis completed!")

            except ValueError as error:

                st.session_state.ld_result = None

                st.error(str(error))

            except Exception as exc:

                st.session_state.ld_result = None

                st.error("l-Diversity analysis failed.")
                st.caption(f"Technical detail: {type(exc).__name__}")

        if st.session_state.get("ld_result") is not None:

            result = st.session_state.ld_result

            st.divider()

            st.subheader("Analysis Results")

            analyzed_source = result.get("analyzed_source", "Original Dataset")
            if analyzed_source != source_label:
                st.warning(
                    f"Displayed results are from **{analyzed_source}**. "
                    f"Click **Run l-Diversity Analysis** to evaluate **{source_label}**."
                )
            else:
                st.caption(f"Results computed on: **{analyzed_source}**")

            col1, col2, col3 = st.columns(3)

            col1.metric(
                "Total Groups",
                result["total_groups"]
            )

            col2.metric(
                "Compliant Groups",
                result["compliant_groups"]
            )

            col3.metric(
                "Non-Compliant Groups",
                result["non_compliant_groups"]
            )

            if result.get("missing_sensitive_count", 0) > 0:
                st.info(
                    f"{result['missing_sensitive_count']} missing sensitive value(s) "
                    "were excluded from distinct-value diversity counts."
                )

            if result["is_l_diverse"]:

                st.success(
                    f"Dataset satisfies {result['l']}-Diversity."
                )

            else:

                st.error(
                    f"Dataset does not satisfy {result['l']}-Diversity."
                )

            st.subheader("Group-Level Analysis")

            st.dataframe(
                result["group_report"],
                width="stretch"
            )

            report_csv = dataframe_to_safe_csv(result["group_report"])

            st.download_button(
                "Download l-Diversity Report",
                data=report_csv,
                file_name="datashield_l_diversity_report.csv",
                mime="text/csv"
            )



# --------------------------------------------------
# UPLOAD DATASET PAGE
# --------------------------------------------------

elif page == "Upload Dataset":

    st.subheader("Upload a dataset")

    st.write(
        "Supported formats: CSV (.csv) and Excel (.xlsx, .xls)."
    )

    uploaded_file = st.file_uploader(
        "Choose a dataset",
        type=["csv", "xlsx", "xls"],
        help="Use synthetic or non-sensitive sample data during development.",
    )

    if uploaded_file is not None:

        valid, message = validate_upload(uploaded_file)

        if not valid:
            st.error(message)

        else:

            try:

                df = load_dataset(uploaded_file)

                if df.empty:

                    st.warning(
                        "The file was read, but it contains no data rows."
                    )

                else:

                    file_signature = (
                        uploaded_file.name,
                        uploaded_file.size,
                        hashlib.sha256(uploaded_file.getvalue()).hexdigest(),
                    )

                    if file_signature != st.session_state.uploaded_file_signature:
                        st.session_state.dataset = df
                        st.session_state.dataset_name = uploaded_file.name
                        st.session_state.uploaded_file_signature = file_signature

                        # Clear previous analysis results
                        st.session_state.pii_results = None
                        st.session_state.risk_results = None
                        st.session_state.protected_dataset = None
                        st.session_state.utility_results = None
                        st.session_state.k_results = None
                        st.session_state.optimization_results = None
                        st.session_state.optimization_ranking = None
                        st.session_state.optimization_datasets = None
                        st.session_state.optimization_applied = False
                        st.session_state.ld_result = None
                        st.session_state.tc_result = None
                        st.session_state.disclosure_result = None
                        st.session_state.compliance_result = None
                        st.session_state.comprehensive_report = None
                        st.session_state.anonymization_actions = None
                        st.session_state.anonymization_city_level = None
                        st.session_state.applied_strategy_name = None

                        # Reset stale widget selections from previous dataset
                        stale_widget_keys = [
                            "ld_quasi_columns",
                            "ld_sensitive_column",
                            "ld_value",
                            "tc_quasi_columns",
                            "tc_sensitive_column",
                            "tc_value",
                            "disclosure_quasi_columns",
                            "disclosure_sensitive_column",
                            "compliance_quasi_columns",
                            "compliance_sensitive_column",
                            "anonymize_city_level",
                            "anonymize_age_interval",
                            "optimization_selected_strategy",
                            "ld_dataset_source",
                            "tc_dataset_source",
                            "disclosure_dataset_source",
                            "compliance_dataset_source",
                            "k_dataset_source",
                        ]
                        stale_widget_keys.extend(
                            key for key in list(st.session_state.keys())
                            if key.startswith("anonymize_")
                        )
                        for key in set(stale_widget_keys):
                            st.session_state.pop(key, None)

                    st.success("Dataset loaded successfully.")

                    c1, c2, c3 = st.columns(3)

                    c1.metric("Rows", f"{len(df):,}")
                    c2.metric("Columns", f"{len(df.columns):,}")
                    c3.metric(
                        "Missing values",
                        f"{int(df.isna().sum().sum()):,}"
                    )

                    st.markdown("### Dataset preview")

                    st.dataframe(
                        df.head(20),
                        width="stretch",
                    )

                    st.info(
                        "Open Data Profiler or PII Detection "
                        "from the sidebar."
                    )

            except ValueError as exc:

                st.error(str(exc))

            except Exception as exc:

                st.error(
                    "The file could not be read. Check that it is a valid "
                    "CSV or Excel file."
                )

                st.caption(
                    f"Technical detail: {type(exc).__name__}"
                )


# --------------------------------------------------
# DATA PROFILER PAGE
# --------------------------------------------------

elif page == "Data Profiler":

    st.subheader("Data Profiler")

    df = st.session_state.dataset

    if df is None:

        st.warning("Upload a CSV or Excel dataset first.")
        st.stop()

    st.caption(
        f"Analyzing: {st.session_state.dataset_name}"
    )

    summary = get_dataset_summary(df)

    c1, c2, c3, c4 = st.columns(4)

    c1.metric("Rows", f"{summary['rows']:,}")
    c2.metric("Columns", f"{summary['columns']:,}")
    c3.metric("Missing cells", f"{summary['missing_cells']:,}")
    c4.metric(
        "Duplicate rows",
        f"{summary['duplicate_rows']:,}"
    )

    st.markdown("### Dataset quality overview")

    left, right = st.columns(2)

    with left:

        st.markdown("**Missing values by column**")

        missing = build_column_profile(df)

        missing_chart = (
            missing[missing["Missing"] > 0]
            .set_index("Column")["Missing"]
        )

        if missing_chart.empty:

            st.success("No missing values found.")

        else:

            st.bar_chart(missing_chart)

    with right:

        st.markdown("**Column data types**")

        dtype_counts = (
            df.dtypes.astype(str)
            .value_counts()
            .rename_axis("Data type")
            .to_frame("Columns")
        )

        st.bar_chart(dtype_counts)

    st.markdown("### Column profile")

    st.dataframe(
        build_column_profile(df),
        width="stretch",
        hide_index=True,
    )

    numeric_tab, categorical_tab = st.tabs(
        ["Numerical analysis", "Categorical analysis"]
    )

    with numeric_tab:

        numeric = get_numeric_summary(df)

        if numeric.empty:

            st.info("No numerical columns were detected.")

        else:

            st.dataframe(
                numeric,
                width="stretch",
                hide_index=True,
            )

    with categorical_tab:

        categorical = get_categorical_summary(df)

        if categorical.empty:

            st.info(
                "No categorical or text columns were detected."
            )

        else:

            selected_column = st.selectbox(
                "Choose a column to inspect",
                categorical["Column"].tolist(),
            )

            series = df[selected_column].dropna().astype(str)

            counts = series.value_counts().head(10)

            st.write(
                f"Top values in **{selected_column}**"
            )

            st.dataframe(
                counts.rename_axis("Value")
                .reset_index(name="Count"),
                width="stretch",
                hide_index=True,
            )


# --------------------------------------------------
# PII DETECTION PAGE
# --------------------------------------------------

elif page == "PII Detection":

    st.subheader("PII Detection Engine")

    st.write(
        "Identify possible personally identifiable information "
        "and sensitive columns in your dataset."
    )

    df = st.session_state.dataset

    if df is None:

        st.warning("Upload a CSV or Excel dataset first.")
        st.stop()

    st.caption(
        f"Analyzing: {st.session_state.dataset_name}"
    )

    st.info(
        "Detection uses pattern matching and column-name analysis. "
        "Results are preliminary and should be reviewed."
    )

    if st.button(
        "🔍 Run PII Detection",
        type="primary",
        width="stretch",
    ):

        with st.spinner("Scanning dataset for possible PII..."):

            try:

                st.session_state.pii_results = detect_pii(df)

                st.success("PII detection completed successfully.")

            except Exception as exc:

                st.session_state.pii_results = None

                st.error("PII detection failed.")

                st.caption(
                    f"Technical detail: {type(exc).__name__}"
                )

    results = st.session_state.pii_results

    if results is not None:

        st.markdown("### Detection Summary")

        if results.empty:

            st.success(
                "No PII patterns or recognized sensitive column names "
                "were detected."
            )

            st.warning(
                "This does not prove that the dataset contains no "
                "personal or sensitive information."
            )

        else:

            pattern_results = results[
                results["Detection Method"] == "Pattern Matching"
            ]

            column_results = results[
                results["Detection Method"] == "Column Name Analysis"
            ]

            detected_types = results[
                "Detected Type"
            ].nunique()

            c1, c2, c3 = st.columns(3)

            c1.metric(
                "Detection findings",
                f"{len(results):,}"
            )

            c2.metric(
                "Pattern matches",
                f"{len(pattern_results):,}"
            )

            c3.metric(
                "Column classifications",
                f"{len(column_results):,}"
            )

            st.markdown("### Detected Information")

            st.dataframe(
                results,
                width="stretch",
                hide_index=True,
            )

            st.markdown("### Detection by category")

            category_counts = (
                results["Detected Type"]
                .value_counts()
                .rename_axis("Category")
                .to_frame("Findings")
            )

            st.bar_chart(category_counts)

            st.markdown("### Download Detection Report")

            report_csv = dataframe_to_safe_csv(results)

            st.download_button(
                label="📥 Download PII Detection Report",
                data=report_csv,
                file_name="pii_detection_report.csv",
                mime="text/csv",
                width="stretch",
            )

            st.caption(
                "Examples in the report are masked. "
                "Column classifications are suggestions, not verified "
                "identities or formal privacy guarantees."
            )

    else:

        st.write(
            "Click **Run PII Detection** to scan your uploaded dataset."
        )

# --------------------------------------------------
# PRIVACY RISK ANALYZER PAGE
# --------------------------------------------------

elif page == "Privacy Risk Analyzer":

    st.subheader("Privacy Risk Analyzer")

    df = st.session_state.dataset

    if df is None:
        st.warning("Upload a CSV or Excel dataset first.")
        st.stop()

    st.caption(
        f"Analyzing: {st.session_state.dataset_name}"
    )

    st.write(
        "Evaluate privacy risks based on direct identifiers, "
        "quasi-identifiers, sensitive attributes and uniqueness."
    )

    if st.button(
        "Analyze Privacy Risk",
        type="primary",
        width="stretch",
    ):

        with st.spinner("Analyzing privacy risks..."):

            try:
                pii_results = detect_pii(df)

                risk = assess_privacy_risk(
                    df,
                    pii_results
                )

                st.session_state.risk_results = risk

            except Exception as exc:

                st.session_state.risk_results = None

                st.error("Privacy risk analysis failed.")

                st.caption(
                    f"Technical detail: {type(exc).__name__}"
                )

    risk = st.session_state.get("risk_results")

    if risk is not None:

        st.markdown("### Privacy Risk Assessment")

        score = risk["score"]
        level = risk["level"]

        c1, c2 = st.columns(2)

        c1.metric(
            "Privacy Risk Score",
            f"{score}/100"
        )

        c2.metric(
            "Risk Level",
            level
        )

        st.progress(score / 100)

        if level == "Critical":
            st.error("Critical privacy risk detected.")

        elif level == "High":
            st.warning("High privacy risk detected.")

        elif level == "Moderate":
            st.info("Moderate privacy risk detected.")

        else:
            st.success("Low estimated privacy risk.")

        st.markdown("### Risk Factor Breakdown")

        st.dataframe(
            risk["factors"],
            width="stretch",
            hide_index=True,
        )

        st.markdown("### Risk Explanation")

        st.write(
            f"**Direct identifiers:** "
            f"{len(risk['direct_columns'])} columns detected."
        )

        st.write(
            f"**Quasi-identifiers:** "
            f"{len(risk['quasi_columns'])} columns detected."
        )

        st.write(
            f"**Sensitive attributes:** "
            f"{len(risk['sensitive_columns'])} columns detected."
        )

        st.write(
            f"**Unique quasi-identifier combinations:** "
            f"{risk['unique_percentage']}% of records."
        )

        st.markdown("### Risk Distribution")

        chart_data = risk["factors"].set_index(
            "Risk Factor"
        )[["Score", "Maximum Score"]]

        st.bar_chart(chart_data)

        st.info(
            "This score is a preliminary, explainable risk indicator. "
            "It is not a formal privacy guarantee or a validated "
            "probability of re-identification."
        )

    else:

        st.write(
            "Click Analyze Privacy Risk to evaluate your dataset."
        )


# --------------------------------------------------
# ANONYMIZATION PAGE
# --------------------------------------------------

elif page == "Anonymization":

    st.subheader("Dataset Anonymization")

    df = st.session_state.dataset

    if df is None:
        st.warning("Upload a CSV or Excel dataset first.")
        st.stop()

    st.caption(
        f"Protecting: {st.session_state.dataset_name}"
    )

    st.write(
        "Choose how DataShield AI should protect each detected "
        "column. The original dataset will remain unchanged."
    )

    # Obtain PII findings
    if st.session_state.pii_results is None:
        st.session_state.pii_results = detect_pii(df)

    pii_results = st.session_state.pii_results

    if pii_results.empty:

        st.warning(
            "No recognized PII columns were detected. "
            "You can still upload a dataset with identifiable columns "
            "or review the detection results."
        )
        st.stop()

    # Get one finding per column
    column_info = pii_results.drop_duplicates(
        subset=["Column"],
        keep="first"
    )

    st.markdown("### Choose protection methods")

    actions = {}

    for _, row in column_info.iterrows():

        column = row["Column"]
        detected_type = row["Detected Type"]
        classification = row["Classification"]

        st.markdown(f"**{column}**")

        st.caption(
            f"Detected type: {detected_type} | "
            f"Classification: {classification}"
        )

        actions[column] = st.selectbox(
            f"Protection method for {column}",
            ["Mask", "Suppress", "Keep","Generalize"],
            index=0,
            key=f"anonymize_{column}",
        )

        st.divider()

    generalize_columns = [
        column for column, action in actions.items()
        if action == "Generalize"
    ]

    city_level = "state"
    age_interval = 10

    if generalize_columns:
        support = get_generalization_support(generalize_columns)
        supported_targets = set(support["supported"].values())
        unsupported_or_ambiguous = support["ambiguous"] + support["unsupported"]

        if unsupported_or_ambiguous:
            st.warning(
                "Generalization is not supported for: "
                f"{', '.join(unsupported_or_ambiguous)}. "
                "These columns will remain unchanged."
            )

        if "age" in supported_targets:
            age_interval = int(
                st.number_input(
                    "Age Interval Width (years)",
                    min_value=2,
                    max_value=50,
                    value=10,
                    step=1,
                    key="anonymize_age_interval",
                )
            )

        if supported_targets & {"city", "state"}:
            city_level = st.selectbox(
                "Geographic Generalization Level",
                ["state", "region", "exact"],
                format_func=lambda x: (
                    "State Level" if x == "state"
                    else ("Region Level" if x == "region" else "Exact (Normalized)")
                ),
                key="anonymize_city_level",
            )

    if st.button(
        "🛡️ Apply Anonymization",
        type="primary",
        width="stretch",
    ):

        try:

            protected_df = apply_anonymization(
                df,
                pii_results,
                actions
            )

            # Apply generalization to selected columns
            if generalize_columns:

                protected_df = apply_generalization(
                    protected_df,
                    generalize_columns,
                    interval=age_interval,
                    city_level=city_level,
                )

            st.session_state.protected_dataset = protected_df
            st.session_state.anonymization_actions = dict(actions)
            st.session_state.anonymization_city_level = (
                city_level if generalize_columns else None
            )
            st.session_state.applied_strategy_name = None
            st.session_state.utility_results = None
            st.session_state.k_results = None
            st.session_state.comprehensive_report = None

            st.success(
                "Anonymization completed successfully."
            )

        except Exception as exc:

            st.session_state.protected_dataset = None
            st.session_state.anonymization_actions = None
            st.session_state.anonymization_city_level = None
            st.session_state.applied_strategy_name = None
            st.session_state.utility_results = None
            st.session_state.k_results = None
            st.session_state.comprehensive_report = None

            st.error("Anonymization failed.")

            st.caption(
                f"Technical detail: {type(exc).__name__}"
            )

    protected_df = st.session_state.protected_dataset

    if protected_df is not None:

        st.markdown("### Protected Dataset Preview")

        st.dataframe(
            protected_df.head(20),
            width="stretch",
            hide_index=True,
        )

        st.markdown("### Download Protected Dataset")

        protected_csv = dataframe_to_safe_csv(protected_df)

        st.download_button(
            label="📥 Download Protected Dataset",
            data=protected_csv,
            file_name="protected_dataset.csv",
            mime="text/csv",
            width="stretch",
        )

        st.info(
            "Review the protected dataset before sharing it. "
            "Masking and suppression reduce exposure but do not "
            "provide formal anonymization or guarantee protection "
            "against re-identification."
        )

    else:

        st.write(
            "Choose protection methods and click "
            "**Apply Anonymization**."
        )


# --------------------------------------------------
# PRIVACY-UTILITY EVALUATION PAGE
# --------------------------------------------------

elif page == "Privacy-Utility Evaluation":

    st.subheader("Privacy-Utility Evaluation")

    original_df = st.session_state.dataset
    protected_df = st.session_state.protected_dataset

    if original_df is None:
        st.warning("Upload a dataset first.")
        st.stop()

    if protected_df is None:
        st.warning(
            "Please apply anonymization first before evaluating utility."
        )
        st.info(
            "Open the Anonymization page and create a protected dataset."
        )
        st.stop()

    st.write(
        "Compare your original dataset with the protected dataset "
        "to understand how much analytical information is retained."
    )

    st.caption(
        f"Original dataset: {st.session_state.dataset_name}"
    )

    if st.button(
        "📊 Evaluate Privacy-Utility",
        type="primary",
        width="stretch",
    ):

        with st.spinner("Evaluating dataset utility..."):

            try:

                utility = evaluate_utility(
                    original_df,
                    protected_df
                )

                st.session_state.utility_results = utility

                st.success("Utility evaluation completed.")

            except Exception as exc:

                st.session_state.utility_results = None

                st.error("Utility evaluation failed.")

                st.caption(
                    f"Technical detail: {type(exc).__name__}"
                )

    utility = st.session_state.utility_results

    if utility is not None:

        st.markdown("### Utility Assessment")

        c1, c2, c3 = st.columns(3)

        c1.metric(
            "Overall Utility",
            f"{utility['overall_score']}%"
        )

        c2.metric(
            "Structure Score",
            f"{utility['structure_score']}%"
        )

        c3.metric(
            "Column Utility",
            f"{utility['column_score']}%"
        )

        st.progress(
            utility["overall_score"] / 100
        )

        st.markdown("### Dataset Structure Comparison")

        comparison = pd.DataFrame({
            "Metric": ["Rows", "Columns"],
            "Original Dataset": [
                utility["row_count_original"],
                utility["column_count_original"],
            ],
            "Protected Dataset": [
                utility["row_count_protected"],
                utility["column_count_protected"],
            ],
        })

        st.dataframe(
            comparison,
            width="stretch",
            hide_index=True,
        )

        st.markdown("### Column-wise Utility Analysis")

        st.dataframe(
            utility["column_report"],
            width="stretch",
            hide_index=True,
        )

        st.markdown("### Utility Visualization")

        chart_data = (
            utility["column_report"]
            .set_index("Column")["Utility Score (%)"]
        )

        if chart_data.empty:
            st.info("No common columns are available for comparison.")
        else:
            st.bar_chart(chart_data)

        st.markdown("### Download Evaluation Report")

        report_csv = dataframe_to_safe_csv(utility["column_report"])

        st.download_button(
            label="📥 Download Utility Report",
            data=report_csv,
            file_name="privacy_utility_report.csv",
            mime="text/csv",
            width="stretch",
        )

        st.info(
            "Utility measures statistical similarity and dataset "
            "structure. It does not measure privacy protection or "
            "guarantee that individuals cannot be re-identified."
        )

    else:

        st.write(
            "Click Evaluate Privacy-Utility to compare both datasets."
        )


# --------------------------------------------------
# K-ANONYMITY ANALYSIS PAGE
# --------------------------------------------------

elif page == "k-Anonymity Analysis":

    st.subheader("k-Anonymity Analysis")

    original_df = st.session_state.dataset
    protected_df = st.session_state.protected_dataset

    if original_df is None:
        st.warning("Upload a dataset first.")
        st.stop()

    if protected_df is None:
        st.warning(
            "Apply anonymization before performing k-anonymity analysis."
        )
        st.info(
            "Open the Anonymization page and generate a protected dataset."
        )
        st.stop()

    st.write(
        "Evaluate whether records in your dataset "
        "are distinguishable using selected quasi-identifiers."
    )

    analysis_df, k_source_label = _select_analysis_dataset("k", default_to_protected=True)

    # Get suggested quasi-identifiers from PII detection
    pii_results = st.session_state.pii_results

    if pii_results is None:
        pii_results = detect_pii(original_df)

    if not pii_results.empty:

        suggested_columns = (
            pii_results.loc[
                pii_results["Classification"] == "Quasi-Identifier",
                "Column"
            ]
            .drop_duplicates()
            .tolist()
        )

    else:
        suggested_columns = []

    available_columns = analysis_df.columns.tolist()

    suggested_columns = [
        column for column in suggested_columns
        if column in available_columns
    ]

    st.markdown("### Select Quasi-Identifier Columns")

    st.caption(
        "Choose columns that could help distinguish an individual "
        "when combined, such as Age and City."
    )

    quasi_columns = st.multiselect(
        "Choose quasi-identifiers",
        options=available_columns,
        default=suggested_columns,
        help="Select at least one column for the analysis."
    )

    st.markdown("### Choose k Value")

    k_value = st.slider(
        "Minimum group size (k)",
        min_value=2,
        max_value=10,
        value=2,
        help=(
            "Every record should belong to an equivalence class "
            "containing at least k records."
        )
    )

    if st.button(
        "🔍 Analyze k-Anonymity",
        type="primary",
        width="stretch",
    ):

        if not quasi_columns:

            st.warning(
                "Please select at least one quasi-identifier column."
            )

        else:

            try:

                with st.spinner("Evaluating k-anonymity..."):

                    results = evaluate_k_anonymity(
                        analysis_df,
                        quasi_columns,
                        k_value
                    )
                    results["analyzed_source"] = k_source_label

                    st.session_state.k_results = results

                st.success("k-Anonymity analysis completed.")

            except Exception as exc:

                st.session_state.k_results = None

                st.error("k-Anonymity analysis failed.")

                st.caption(
                    f"Technical detail: {type(exc).__name__}"
                )

    results = st.session_state.k_results

    if results is not None:

        st.markdown("### k-Anonymity Assessment")

        analyzed_source = results.get("analyzed_source", "Protected Dataset")
        if analyzed_source != k_source_label:
            st.warning(
                f"Displayed results are from **{analyzed_source}**. "
                f"Click **Analyze k-Anonymity** to evaluate **{k_source_label}**."
            )
        else:
            st.caption(f"Results computed on: **{analyzed_source}**")

        c1, c2, c3 = st.columns(3)

        c1.metric(
            "Requested k",
            results["requested_k"]
        )

        c2.metric(
            "Achieved k",
            results["achieved_k"]
        )

        c3.metric(
            "Equivalence Classes",
            results["total_groups"]
        )

        if results["is_anonymous"]:

            st.success(
                f"The selected dataset satisfies "
                f"{results['requested_k']}-anonymity "
                f"for the selected quasi-identifiers."
            )

        else:

            st.error(
                f"The dataset does not satisfy "
                f"{results['requested_k']}-anonymity."
            )

        st.markdown("### Record Analysis")

        c1, c2, c3 = st.columns(3)

        c1.metric(
            "Total Records",
            results["total_records"]
        )

        c2.metric(
            "Protected Records",
            results["protected_records"]
        )

        c3.metric(
            "At-Risk Records",
            results["at_risk_records"]
        )

        st.markdown("### Record Risk Distribution")

        st.write(
            f"Records in groups smaller than k: "
            f"{results['risk_percentage']}%"
        )

        st.progress(
            results["risk_percentage"] / 100
        )

        st.markdown("### Equivalence Class Report")

        st.dataframe(
            results["group_report"],
            width="stretch",
            hide_index=True
        )

        st.markdown("### Record-Level Report")

        st.dataframe(
            results["record_report"],
            width="stretch",
            hide_index=True
        )

        st.markdown("### Download Reports")

        group_csv = dataframe_to_safe_csv(results["group_report"])

        record_csv = dataframe_to_safe_csv(results["record_report"])

        col1, col2 = st.columns(2)

        with col1:

            st.download_button(
                "📥 Download Group Report",
                data=group_csv,
                file_name="k_anonymity_groups.csv",
                mime="text/csv",
                width="stretch"
            )

        with col2:

            st.download_button(
                "📥 Download Record Report",
                data=record_csv,
                file_name="k_anonymity_records.csv",
                mime="text/csv",
                width="stretch"
            )

        st.info(
            "k-anonymity reduces distinguishability based on the "
            "selected quasi-identifiers. It does not prevent all "
            "privacy attacks or sensitive-attribute disclosure."
        )

    else:

        st.write(
            "Select your quasi-identifiers and k value, "
            "then click Analyze k-Anonymity."
        )




elif page == "Privacy-Utility Optimization":

    st.header("Privacy-Utility Optimization")

    st.write(
        "Automatically generate, evaluate, and compare "
        "different anonymization strategies to find the "
        "best balance between data privacy and utility."
    )

    # Check dataset availability
    if st.session_state.dataset is None:

        st.warning("Please upload a dataset first.")

    elif st.session_state.pii_results is None:

        st.warning("Please run PII Detection first.")

    else:

        df = st.session_state.dataset
        pii_results = st.session_state.pii_results

        st.caption(
            f"Dataset: {st.session_state.dataset_name}"
        )

        st.divider()

        # ==========================================
        # STEP 1: CONFIGURATION
        # ==========================================

        st.subheader("Optimization Configuration")

        quasi_columns = st.multiselect(
            "Select Quasi-Identifier Columns",
            df.columns.tolist(),
            default=[
                column
                for column in df.columns
                if identify_generalization_column(column) in {"age", "city", "state"}
            ]
        )

        k = st.slider(
            "Minimum k-Anonymity Level",
            min_value=2,
            max_value=10,
            value=2
        )

        # ==========================================
        # STEP 2: GENERATE AND EVALUATE STRATEGIES
        # ==========================================

        if st.button(
            "Generate and Evaluate Strategies",
            type="primary",
            width="stretch"
        ):

            if not quasi_columns:

                st.warning(
                    "Please select at least one "
                    "quasi-identifier column."
                )

            else:

                try:

                    with st.spinner(
                        "Generating and evaluating strategies..."
                    ):

                        protected_datasets = generate_strategies(
                            df,
                            pii_results
                        )

                        results, ranking = (
                            evaluate_generated_strategies(
                                df,
                                protected_datasets,
                                quasi_columns,
                                k
                            )
                        )

                        st.session_state.optimization_datasets = (
                            protected_datasets
                        )
                        st.session_state.optimization_applied = False

                        st.session_state.optimization_results = results

                        st.session_state.optimization_ranking = ranking

                        st.session_state.pop("optimization_selected_strategy", None)

                    st.success(
                        "Strategies generated and evaluated successfully!"
                    )

                except Exception as e:

                    st.error("Optimization failed.")

                    st.caption(
                        f"Technical detail: {type(e).__name__}"
                    )

        # ==========================================
        # STEP 3: DISPLAY RESULTS
        # ==========================================

        ranking = st.session_state.optimization_ranking

        if ranking is not None:

            ranking_df = ranking.copy()

            st.divider()

            # ======================================
            # STRATEGY RANKING
            # ======================================

            st.subheader("Strategy Ranking")

            st.dataframe(
                ranking_df,
                width="stretch",
                hide_index=True
            )

            # ======================================
            # STEP 10.1: PRIVACY VS UTILITY CHART
            # ======================================

            st.divider()

            st.subheader(
                "Privacy vs Utility Comparison"
            )

            fig = px.scatter(
                ranking_df,
                x="Utility Score",
                y="Privacy Score",
                color="Satisfies k",
                symbol="Strategy",
                hover_name="Strategy",
                hover_data=[
                    "Achieved k",
                    "At-Risk Records",
                    "Balance Score"
                ],
                title=(
                    "Privacy vs Utility of "
                    "Anonymization Strategies"
                ),
                labels={
                    "Utility Score": "Utility Score (%)",
                    "Privacy Score": "Privacy Score (%)",
                    "Satisfies k": "Meets k-Anonymity"
                }
            )

            fig.update_traces(
                marker=dict(size=16)
            )

            fig.update_layout(
                xaxis=dict(
                    range=[0, 105],
                    title="Utility Score (%)"
                ),
                yaxis=dict(
                    range=[0, 105],
                    title="Privacy Score (%)"
                ),
                height=520,
                paper_bgcolor="rgba(0,0,0,0)",
                plot_bgcolor="rgba(0,0,0,0)",
            )

            st.plotly_chart(
                fig,
                width="stretch",
                theme="streamlit",
            )

            # ======================================
            # STEP 10.2: DETAILED STRATEGY COMPARISON
            # ======================================

            st.divider()

            st.subheader(
                "Detailed Strategy Comparison"
            )

            for start in range(0, len(ranking_df), 2):

                strategy_columns = st.columns(2)

                current_strategies = ranking_df.iloc[
                    start:start + 2
                ]

                for col, (_, strategy) in zip(
                    strategy_columns,
                    current_strategies.iterrows()
                ):

                    with col:

                        with st.container(border=True):

                            st.markdown(
                                f"### #{strategy['Rank']} — {strategy['Strategy']}"
                            )

                            c1, c2 = st.columns(2)

                            c1.metric(
                                "Privacy Score",
                                f"{strategy['Privacy Score']}%"
                            )

                            c2.metric(
                                "Utility Score",
                                f"{strategy['Utility Score']}%"
                            )

                            c3, c4 = st.columns(2)

                            c3.metric(
                                "QI Utility Score",
                                f"{strategy['QI Utility Score']}%"
                            )

                            c4.metric(
                                "Achieved k",
                                strategy["Achieved k"]
                            )

                            st.caption(
                                f"At-Risk Records: {strategy['At-Risk Records']} | "
                                f"Balance Score: {strategy['Balance Score']}%"
                            )

                            st.progress(
                                float(
                                    strategy["Balance Score"]
                                ) / 100
                            )

                            st.caption(strategy["Score Explanation"])

                            if strategy["Satisfies k"]:

                                if strategy["Retains QI Data"]:
                                    st.success(
                                        "Meets k-Anonymity Requirement"
                                    )
                                else:
                                    st.warning(
                                        "Meets k-Anonymity (All QIs Masked)"
                                    )

                            else:

                                st.warning(
                                    "Does Not Meet "
                                    "k-Anonymity Requirement"
                                )

            # ======================================
            # STEP 10.3: RECOMMENDED STRATEGY
            # ======================================

            st.divider()

            st.subheader("Recommended Strategy")

            best_row = ranking_df.iloc[0]
            best_strategy = best_row["Strategy"]

            best_result = (
                st.session_state.optimization_results[
                    best_strategy
                ]
            )

            best_privacy = best_result["privacy"]
            best_utility = best_result["utility"]

            if best_privacy["is_anonymous"] and not best_utility.get("all_qis_masked", False):

                st.success(
                    f"Recommended: {best_strategy}"
                )

                st.markdown(
                    "### Why was this strategy selected?"
                )

                st.write(best_row["Score Explanation"])

                st.write(
                    f"It satisfies the requested k-anonymity level "
                    f"(k = {best_privacy['requested_k']}), achieving "
                    f"k = {best_privacy['achieved_k']} with "
                    f"{best_privacy['at_risk_records']} at-risk records."
                )

            elif best_privacy["is_anonymous"] and best_utility.get("all_qis_masked", False):

                st.warning(
                    f"Top-ranked: {best_strategy} — Caution: all "
                    "quasi-identifier values are masked/suppressed."
                )

                st.write(
                    "No generalization strategy satisfied the requested "
                    "k-anonymity level while preserving quasi-identifier data. "
                    "Review the trade-offs below before applying this strategy."
                )

            else:

                st.warning(
                    "No privacy-compliant strategy was found. "
                    "The highest-ranked strategy does not "
                    "satisfy the requested k-anonymity level."
                )

            st.markdown(
                "### Top-Ranked Strategy Metrics"
            )

            c1, c2, c3, c4 = st.columns(4)

            c1.metric(
                "Privacy Score",
                f"{100 - best_privacy['risk_percentage']:.2f}%"
            )

            c2.metric(
                "Utility Score",
                f"{best_utility['overall_score']:.2f}%"
            )

            c3.metric(
                "QI Utility Score",
                f"{best_utility.get('qi_utility_score', 0.0):.2f}%"
            )

            c4.metric(
                "Achieved k",
                best_privacy["achieved_k"]
            )

            st.info(
                "Ranking prioritizes k-anonymity compliance, then retaining "
                "quasi-identifier data, then the 50/50 Privacy-Utility Balance Score. "
                "Ties break by Utility Score, Privacy Score, and strategy name. "
                "It does not guarantee complete data privacy."
            )

            # ======================================
            # STEP 10.4: SELECT & APPLY STRATEGY
            # ======================================

            st.divider()

            st.subheader(
                "Select and Apply a Strategy"
            )

            if st.session_state.optimization_datasets is not None:

                strategy_options = ranking_df["Strategy"].tolist()

                if (
                    st.session_state.get("optimization_selected_strategy")
                    not in strategy_options
                ):
                    st.session_state.optimization_selected_strategy = strategy_options[0]

                selected_strategy = st.selectbox(
                    "Choose a strategy to review and apply",
                    options=strategy_options,
                    key="optimization_selected_strategy",
                )

                selected_row = ranking_df[
                    ranking_df["Strategy"] == selected_strategy
                ].iloc[0]

                selected_result = (
                    st.session_state.optimization_results[selected_strategy]
                )
                selected_privacy = selected_result["privacy"]
                selected_utility = selected_result["utility"]

                st.write(f"**Score Explanation:** {selected_row['Score Explanation']}")

                m1, m2, m3, m4 = st.columns(4)
                m1.metric("Privacy Score", f"{selected_row['Privacy Score']}%")
                m2.metric("Utility Score", f"{selected_row['Utility Score']}%")
                m3.metric("QI Utility Score", f"{selected_row['QI Utility Score']}%")
                m4.metric("Balance Score", f"{selected_row['Balance Score']}%")

                if not selected_privacy["is_anonymous"]:
                    st.warning(
                        f"Selected strategy does not satisfy k = "
                        f"{selected_privacy['requested_k']} "
                        f"(achieved k = {selected_privacy['achieved_k']}, "
                        f"at-risk records = {selected_privacy['at_risk_records']})."
                    )
                elif selected_utility.get("all_qis_masked", False):
                    st.warning(
                        "Selected strategy masks or suppresses all "
                        "quasi-identifier values (0% QI utility retained)."
                    )
                else:
                    st.success(
                        f"Selected strategy satisfies k = "
                        f"{selected_privacy['requested_k']} while retaining "
                        f"quasi-identifier information."
                    )

                selected_df = (
                    st.session_state.optimization_datasets[
                        selected_strategy
                    ].copy(deep=True)
                )

                st.markdown("### Selected Strategy Preview")

                st.dataframe(
                    selected_df.head(20),
                    width="stretch",
                    hide_index=True,
                )

                col_apply, col_dl = st.columns(2)

                with col_apply:
                    if st.button(
                        "Apply Selected Strategy",
                        type="primary",
                        width="stretch"
                    ):
                        st.session_state.protected_dataset = (
                            selected_df.copy(deep=True)
                        )
                        st.session_state.optimization_applied = True
                        st.session_state.applied_strategy_name = selected_strategy
                        st.session_state.anonymization_actions = None
                        st.session_state.anonymization_city_level = (
                            "region" if "Region" in selected_strategy else (
                                "state" if "State" in selected_strategy else None
                            )
                        )

                        # Clear previous evaluation results
                        st.session_state.utility_results = None
                        st.session_state.k_results = None
                        st.session_state.comprehensive_report = None

                        st.success(
                            f"Strategy applied: {selected_strategy}"
                        )

                with col_dl:
                    selected_csv = dataframe_to_safe_csv(selected_df)

                    st.download_button(
                        label="📥 Download Selected Protected Dataset",
                        data=selected_csv,
                        file_name="protected_dataset.csv",
                        mime="text/csv",
                        width="stretch",
                    )

            else:

                st.info(
                    "Generate and evaluate strategies before "
                    "applying a strategy."
                )

            # ======================================
            # DOWNLOAD STRATEGY RANKING
            # ======================================

            st.divider()

            st.subheader("Download Optimization Report")

            report_csv = dataframe_to_safe_csv(ranking_df)

            st.download_button(
                label="Download Strategy Ranking",
                data=report_csv,
                file_name="strategy_ranking.csv",
                mime="text/csv",
                width="stretch"
            )

# --------------------------------------------------
# ADVANCED PRIVACY ANALYSIS PAGE
# --------------------------------------------------

elif page == "Advanced Privacy Analysis":

    st.header("Advanced Privacy Analysis")

    st.write(
        "Analyze privacy exposure at the individual column level "
        "using detected PII classifications."
    )

    df = st.session_state.dataset
    pii_results = st.session_state.pii_results

    if df is None:

        st.warning("Please upload a dataset first.")
        st.stop()

    if pii_results is None:

        st.warning("Please run PII Detection first.")
        st.stop()

    try:

        report = analyze_column_privacy(
            df,
            pii_results
        )

        st.success("Column-level privacy analysis completed.")

        # Summary metrics
        st.subheader("Privacy Exposure Summary")

        c1, c2, c3 = st.columns(3)

        c1.metric(
            "Total Columns",
            len(report)
        )

        c2.metric(
            "High/Critical Risk",
            int(report["Risk Level"].isin(
                ["High", "Critical"]
            ).sum())
        )

        c3.metric(
            "Average Exposure Score",
            f"{report['Exposure Score'].mean():.2f}"
        )

        # Column report
        st.divider()

        st.subheader("Column-Level Privacy Report")

        st.dataframe(
            report,
            width="stretch",
            hide_index=True
        )

        # Heatmap
        st.divider()

        st.subheader("Privacy Exposure Heatmap")

        heatmap_data = report.set_index(
            "Column"
        )[["Exposure Score"]]

        fig = px.imshow(
            heatmap_data.T,
            text_auto=True,
            aspect="auto",
            color_continuous_scale="RdYlGn_r",
            range_color=(0, 40),
            title="Privacy Exposure by Dataset Column"
        )

        fig.update_layout(
            height=300,
            xaxis_title="Dataset Columns",
            yaxis_title="",
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
        )

        st.plotly_chart(
            fig,
            width="stretch",
            theme="streamlit",
        )

        # Risk distribution
        st.divider()

        st.subheader("Risk Level Distribution")

        risk_counts = (
            report["Risk Level"]
            .value_counts()
            .reindex(
                ["Low", "Moderate", "High", "Critical"],
                fill_value=0
            )
        )

        st.bar_chart(risk_counts)

        # Download report
        st.divider()

        st.subheader("Download Privacy Analysis Report")

        report_csv = dataframe_to_safe_csv(report)

        st.download_button(
            label="Download Privacy Exposure Report",
            data=report_csv,
            file_name="privacy_exposure_report.csv",
            mime="text/csv",
            width="stretch"
        )

    except Exception as exc:

        st.error("Advanced privacy analysis failed.")

        st.caption(
            f"Technical detail: {type(exc).__name__}"
        )

elif page == "t-Closeness Analysis":

    st.header("t-Closeness Analysis")

    st.write(
        "Evaluate whether the distribution of sensitive "
        "attributes within each group is sufficiently "
        "close to the overall dataset distribution."
    )

    if st.session_state.dataset is None:

        st.warning("Please upload a dataset first.")

    else:

        df, source_label = _select_analysis_dataset("tc", default_to_protected=False)

        st.subheader("Analysis Configuration")

        quasi_columns = st.multiselect(
            "Select Quasi-Identifier Columns",
            options=list(df.columns),
            key="tc_quasi_columns"
        )

        sensitive_column = st.selectbox(
            "Select Sensitive Attribute",
            options=list(df.columns),
            key="tc_sensitive_column"
        )

        t_value = st.slider(
            "Maximum Allowed Distance (t)",
            min_value=0.0,
            max_value=1.0,
            value=0.2,
            step=0.05,
            key="tc_value"
        )

        if st.button(
            "Run t-Closeness Analysis",
            type="primary"
        ):

            try:

                result = evaluate_t_closeness(
                    df,
                    quasi_columns,
                    sensitive_column,
                    t=t_value
                )
                result["analyzed_source"] = source_label

                st.session_state.tc_result = result

                st.success(
                    "t-Closeness analysis completed!"
                )

            except ValueError as error:

                st.session_state.tc_result = None

                st.error(str(error))

            except Exception as exc:

                st.session_state.tc_result = None

                st.error("t-Closeness analysis failed.")
                st.caption(f"Technical detail: {type(exc).__name__}")

        if st.session_state.get("tc_result") is not None:

            result = st.session_state.tc_result

            st.divider()

            st.subheader("Analysis Results")

            analyzed_source = result.get("analyzed_source", "Original Dataset")
            if analyzed_source != source_label:
                st.warning(
                    f"Displayed results are from **{analyzed_source}**. "
                    f"Click **Run t-Closeness Analysis** to evaluate **{source_label}**."
                )
            else:
                st.caption(f"Results computed on: **{analyzed_source}**")

            col1, col2, col3 = st.columns(3)

            col1.metric(
                "Total Groups",
                result["total_groups"]
            )

            col2.metric(
                "Compliant Groups",
                result["compliant_groups"]
            )

            col3.metric(
                "Non-Compliant Groups",
                result["non_compliant_groups"]
            )

            st.info(
                f"Sensitive Attribute Type: "
                f"{result['sensitive_type']}"
            )

            st.caption(
                f"Distance Method: {result['distance_method']}"
            )

            if result.get("missing_sensitive_count", 0) > 0:
                st.info(
                    f"{result['missing_sensitive_count']} missing sensitive value(s) "
                    "were excluded from distribution comparisons."
                )

            if result["is_t_close"]:

                st.success(
                    f"Dataset satisfies t-Closeness "
                    f"for t = {result['t']}."
                )

            else:

                st.error(
                    f"Dataset does not satisfy t-Closeness "
                    f"for t = {result['t']}."
                )

            st.subheader("Group-Level Analysis")

            st.dataframe(
                result["group_report"],
                width="stretch"
            )

            report_csv = dataframe_to_safe_csv(result["group_report"])

            st.download_button(
                "Download t-Closeness Report",
                data=report_csv,
                file_name="datashield_t_closeness_report.csv",
                mime="text/csv"
            )


elif page == "Sensitive Disclosure Analysis":

    st.header("Sensitive Attribute Disclosure Analysis")

    st.write(
        "Identify groups where sensitive information "
        "may be exposed because all records share "
        "the same sensitive attribute value."
    )

    if st.session_state.dataset is None:

        st.warning("Please upload a dataset first.")

    else:

        df, source_label = _select_analysis_dataset("disclosure", default_to_protected=False)

        st.subheader("Analysis Configuration")

        quasi_columns = st.multiselect(
            "Select Quasi-Identifier Columns",
            options=list(df.columns),
            key="disclosure_quasi_columns"
        )

        sensitive_column = st.selectbox(
            "Select Sensitive Attribute",
            options=list(df.columns),
            key="disclosure_sensitive_column"
        )

        if st.button(
            "Run Disclosure Analysis",
            type="primary"
        ):

            try:

                result = analyze_sensitive_disclosure(
                    df,
                    quasi_columns,
                    sensitive_column
                )
                result["analyzed_source"] = source_label

                st.session_state.disclosure_result = result

                st.success(
                    "Disclosure analysis completed!"
                )

            except ValueError as error:

                st.session_state.disclosure_result = None

                st.error(str(error))

            except Exception as exc:

                st.session_state.disclosure_result = None

                st.error("Disclosure analysis failed.")
                st.caption(f"Technical detail: {type(exc).__name__}")

        if st.session_state.get("disclosure_result") is not None:

            result = st.session_state.disclosure_result

            st.divider()

            st.subheader("Disclosure Analysis Results")

            analyzed_source = result.get("analyzed_source", "Original Dataset")
            if analyzed_source != source_label:
                st.warning(
                    f"Displayed results are from **{analyzed_source}**. "
                    f"Click **Run Disclosure Analysis** to evaluate **{source_label}**."
                )
            else:
                st.caption(f"Results computed on: **{analyzed_source}**")

            col1, col2, col3 = st.columns(3)

            col1.metric(
                "Total Records",
                result["total_records"]
            )

            col2.metric(
                "Exposed Records",
                result["exposed_records"]
            )

            col3.metric(
                "Disclosure Percentage",
                f"{result['disclosure_percentage']}%"
            )

            st.metric(
                "Records Without Identified Homogeneity",
                result["safe_records"]
            )

            if result["disclosure_percentage"] > 0:

                st.warning(
                    "Some groups have identical sensitive "
                    "attribute values. These groups have "
                    "potential disclosure risk."
                )

            else:

                st.success(
                    "No homogeneous sensitive attribute "
                    "groups were identified."
                )

            st.subheader("Group-Level Disclosure Report")

            st.dataframe(
                result["group_report"],
                width="stretch"
            )

            report_csv = dataframe_to_safe_csv(result["group_report"])

            st.download_button(
                "Download Disclosure Report",
                data=report_csv,
                file_name="datashield_disclosure_report.csv",
                mime="text/csv"
            )

elif page == "Privacy Compliance Dashboard":

    st.header("Unified Privacy Compliance Dashboard")

    st.write(
        "Evaluate your dataset using four privacy metrics "
        "in one unified analysis."
    )

    if st.session_state.dataset is None:

        st.warning("Please upload a dataset first.")

    else:

        df, source_label = _select_analysis_dataset("compliance", default_to_protected=False)

        st.subheader("Analysis Configuration")

        quasi_columns = st.multiselect(
            "Select Quasi-Identifier Columns",
            options=list(df.columns),
            key="compliance_quasi_columns"
        )

        sensitive_column = st.selectbox(
            "Select Sensitive Attribute",
            options=list(df.columns),
            key="compliance_sensitive_column"
        )

        col1, col2, col3 = st.columns(3)

        with col1:

            k_value = st.number_input(
                "Minimum k",
                min_value=2,
                max_value=10,
                value=2,
                step=1
            )

        with col2:

            l_value = st.number_input(
                "Minimum l",
                min_value=2,
                max_value=10,
                value=2,
                step=1
            )

        with col3:

            t_value = st.number_input(
                "Maximum t",
                min_value=0.0,
                max_value=1.0,
                value=0.2,
                step=0.05
            )

        if st.button(
            "Run Unified Privacy Analysis",
            type="primary",
            width="stretch"
        ):

            st.session_state.comprehensive_report = None

            try:

                result = evaluate_privacy_compliance(
                    df,
                    quasi_columns,
                    sensitive_column,
                    k=int(k_value),
                    l=int(l_value),
                    t=float(t_value)
                )
                result["analyzed_source"] = source_label

                st.session_state.compliance_result = result

                st.success(
                    "Unified privacy analysis completed!"
                )

            except ValueError as error:

                st.session_state.compliance_result = None

                st.error(str(error))

            except Exception as exc:

                st.session_state.compliance_result = None

                st.error("Unified privacy analysis failed.")
                st.caption(f"Technical detail: {type(exc).__name__}")

        if st.session_state.get("compliance_result") is not None:

            result = st.session_state.compliance_result

            st.divider()

            st.subheader("Overall Privacy Status")

            analyzed_source = result.get("analyzed_source", "Original Dataset")
            if analyzed_source != source_label:
                st.warning(
                    f"Displayed results are from **{analyzed_source}**. "
                    f"Click **Run Unified Privacy Analysis** to evaluate **{source_label}**."
                )
            else:
                st.caption(f"Results computed on: **{analyzed_source}**")

            col1, col2, col3 = st.columns(3)

            col1.metric(
                "Compliance Score",
                f"{result['compliance_percentage']}%"
            )

            col2.metric(
                "Passed Checks",
                result["passed_checks"]
            )

            col3.metric(
                "Failed Checks",
                result["failed_checks"]
            )

            if result.get("scoring_explanation"):
                st.caption(result["scoring_explanation"])
            
            # Privacy Compliance Gauge

            st.subheader("Privacy Compliance Score Visualization")

            fig = go.Figure(
                go.Indicator(
                    mode="gauge+number",
                    value=result["compliance_percentage"],
                    title={
                        "text": "Overall Privacy Compliance"
                    },
                    number={
                        "suffix": "%",
                        "font": {"size": 35}
                    },
                    gauge={
                        "axis": {
                            "range": [0, 100]
                        },
                        "bar": {
                            "color": "#22C55E"
                        },
                        "steps": [
                            {
                                "range": [0, 40],
                                "color": "rgba(239, 68, 68, 0.22)"
                            },
                            {
                                "range": [40, 70],
                                "color": "rgba(245, 158, 11, 0.22)"
                            },
                            {
                                "range": [70, 100],
                                "color": "rgba(34, 197, 94, 0.22)"
                            }
                        ],
                        "threshold": {
                            "line": {
                                "color": "#2563EB",
                                "width": 4
                            },
                            "thickness": 0.8,
                            "value": 80
                        }
                    }
                )
            )

            fig.update_layout(
                height=350,
                paper_bgcolor="rgba(0,0,0,0)",
                margin=dict(
                    l=30,
                    r=30,
                    t=70,
                    b=20
                )
            )


            st.plotly_chart(
                fig,
                width="stretch",
                theme="streamlit",
            )
            
            
            # Privacy Metric Comparison Chart

            st.divider()

            st.subheader("Privacy Metric Comparison")

            metric_names = list(result["checks"].keys())

            metric_scores = [
                100 if passed else 0
                for passed in result["checks"].values()
            ]

            metric_colors = [
                "#22C55E" if passed else "#EF4444"
                for passed in result["checks"].values()
            ]

            fig = go.Figure()

            fig.add_trace(
                go.Bar(
                    x=metric_names,
                    y=metric_scores,
                    marker_color=metric_colors,
                    text=[
                        "Passed" if score == 100 else "Failed"
                        for score in metric_scores
                    ],
                    textposition="outside"
                )
            )

            fig.update_layout(
                title="Privacy Metric Performance",
                xaxis_title="Privacy Metrics",
                yaxis_title="Result (%)",
                yaxis=dict(
                    range=[0, 120],
                    dtick=20
                ),
                height=400,
                showlegend=False,
                paper_bgcolor="rgba(0,0,0,0)",
                plot_bgcolor="rgba(0,0,0,0)",
            )

            st.plotly_chart(
                fig,
                width="stretch",
                theme="streamlit",
            )
            
            
            # Privacy Risk Distribution Visualization

            st.divider()

            st.subheader("Privacy Risk Distribution")

            disclosure_report = result["disclosure_result"]["group_report"]

            risk_distribution = (
                disclosure_report["Disclosure Risk"]
                .value_counts()
                .reindex(["High", "Lower", "No Observed Values"], fill_value=0)
                .reset_index()
            )

            risk_distribution.columns = [
                "Risk Level",
                "Number of Groups"
            ]

            risk_colors = {
                "High": "#EF4444",
                "Lower": "#22C55E",
                "No Observed Values": "#94A3B8",
            }

            fig = go.Figure(
                data=[
                    go.Pie(
                        labels=risk_distribution["Risk Level"],
                        values=risk_distribution["Number of Groups"],
                        hole=0.45,
                        textinfo="label+percent",
                        marker=dict(
                            colors=[
                                risk_colors[level]
                                for level in risk_distribution["Risk Level"]
                            ]
                        )
                    )
                ]
            )

            fig.update_layout(
                title="Distribution of Sensitive Attribute Disclosure Risk",
                height=400,
                paper_bgcolor="rgba(0,0,0,0)",
            )

            st.plotly_chart(
                fig,
                width="stretch",
                theme="streamlit",
            )

            st.dataframe(
                risk_distribution,
                width="stretch"
            )




            if result["overall_status"] == "Compliant":

                st.success(
                    "All four privacy checks passed."
                )

            else:

                st.warning(
                    "Some privacy checks failed. "
                    "Review the individual results below."
                )

            st.subheader("Privacy Metric Results")

            for metric, passed in result["checks"].items():

                if passed:

                    st.success(f"{metric}: Passed")

                else:

                    st.error(f"{metric}: Failed")

            st.subheader("Detailed Analysis")

            with st.expander("k-Anonymity Results"):

                st.dataframe(
                    result["k_result"]["group_report"],
                    width="stretch"
                )

            with st.expander("l-Diversity Results"):

                st.dataframe(
                    result["l_result"]["group_report"],
                    width="stretch"
                )

            with st.expander("t-Closeness Results"):

                st.dataframe(
                    result["t_result"]["group_report"],
                    width="stretch"
                )

            with st.expander("Sensitive Disclosure Results"):

                st.dataframe(
                    result["disclosure_result"]["group_report"],
                    width="stretch"
                )

            st.subheader("Download Compliance Report")

            compliance_report = pd.DataFrame(
                [
                    {
                        "Privacy Metric": metric,
                        "Status": (
                            "Passed" if passed else "Failed"
                        )
                    }
                    for metric, passed in result["checks"].items()
                ]
            )

            report_csv = dataframe_to_safe_csv(compliance_report)

            st.download_button(
                "Download Unified Compliance Report",
                data=report_csv,
                file_name="datashield_privacy_compliance_report.csv",
                mime="text/csv",
                width="stretch"
            )

        # Comprehensive Privacy Analysis Report (available with full or partial results)

        st.divider()

        st.subheader("Comprehensive Privacy Analysis Report")

        st.caption(
            "Generates a 15-sheet Excel Privacy Assessment Report (10 structured "
            "assessment sheets + 5 detailed compliance sheets). Analyses not yet "
            "executed are clearly marked as 'Not Run'."
        )

        if st.button(
            "Generate Comprehensive Excel Report",
            type="primary",
            width="stretch"
        ):

            try:

                st.session_state.comprehensive_report = build_comprehensive_excel_report(
                    dataset=st.session_state.dataset,
                    dataset_name=st.session_state.dataset_name,
                    protected_dataset=st.session_state.protected_dataset,
                    pii_results=st.session_state.pii_results,
                    risk_results=st.session_state.risk_results,
                    anonymization_actions=st.session_state.anonymization_actions,
                    anonymization_city_level=st.session_state.anonymization_city_level,
                    utility_results=st.session_state.utility_results,
                    k_results=st.session_state.k_results,
                    ld_result=st.session_state.ld_result,
                    tc_result=st.session_state.tc_result,
                    disclosure_result=st.session_state.disclosure_result,
                    optimization_ranking=st.session_state.optimization_ranking,
                    applied_strategy_name=st.session_state.applied_strategy_name,
                    compliance_result=st.session_state.compliance_result,
                )

                st.success(
                    "Comprehensive privacy report generated successfully!"
                )

            except Exception as error:

                st.session_state.comprehensive_report = None

                st.error("Report generation failed.")

                st.caption(
                    f"Technical detail: {type(error).__name__}"
                )


        if st.session_state.get("comprehensive_report") is not None:

            st.download_button(
                label="Download Comprehensive Privacy Report (Excel)",
                data=st.session_state.comprehensive_report,
                file_name="DataShield_AI_Comprehensive_Report.xlsx",
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                width="stretch"
            )

