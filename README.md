# DataShield AI

**DataShield AI** is a Streamlit-based intelligent data privacy risk detection, anonymization, and privacy-utility optimization platform for tabular datasets (CSV and Excel).

> **GitHub Repository Description:** *Interactive data privacy analysis platform for PII detection, risk scoring, anonymization, k-anonymity, l-diversity, t-closeness, disclosure analysis, and privacy-utility optimization.*
>
> **Suggested Topics:** `data-privacy`, `pii-detection`, `k-anonymity`, `l-diversity`, `t-closeness`, `anonymization`, `streamlit`, `python`, `privacy-engineering`, `data-profiling`

---

## Problem Statement

Organizations and students frequently need to inspect, share, or analyze tabular datasets that may contain personally identifiable information (PII) or sensitive attributes. Applying ad-hoc masking or suppression blindly either leaves individuals exposed to re-identification or destroys the analytical value of the dataset.

## Project Objectives

- Inspect uploaded CSV and Excel datasets in memory without writing user data to disk.
- Detect potential direct identifiers, quasi-identifiers, and sensitive attributes.
- Quantify preliminary privacy risks and column-level exposure.
- Apply configurable masking, suppression, and generalization transformations without mutating the original dataset.
- Evaluate privacy models (`k`-anonymity, `l`-diversity, `t-closeness`, homogeneity disclosure) alongside statistical and hierarchical utility retention.
- Compare candidate anonymization strategies and export sanitized CSV/Excel reports protected against spreadsheet formula injection.

---

## Main Features

1. **Dataset Upload & Validation** — Validates extensions (`.csv`, `.xlsx`, `.xls`), file size (20 MB limit), binary content disguised as CSV, malformed CSVs, and OOXML/OLE2 workbook headers before loading in memory.
2. **Data Profiler** — Dataset-level counts, missing/duplicate statistics, column data types, numerical descriptive statistics, and categorical top-value summaries.
3. **PII Detection** — Regex pattern matching (Email, Indian Phone, Aadhaar-like, PAN-like) plus token/phrase-based column-name classification with false-positive filtering for ordinary metadata names.
4. **Privacy Risk Analyzer** — Explainable 0–100 preliminary risk score across direct identifiers, quasi-identifiers, sensitive attributes, and quasi-identifier uniqueness.
5. **Data Anonymization** — Per-column `Mask`, `Suppress`, `Keep`, and `Generalize` actions (configurable age interval width and `State` / `Region` / `Exact` geographic generalization across expanded Indian cities, states, and UTs, with flexible column-name matching), keeping the original dataset untouched.
6. **Privacy-Utility Evaluation** — Scores numerical values, generalized numerical intervals, categorical distributions, hierarchical geographic generalizations, and masking/suppression retention.
7. **Privacy-Utility Optimization** — Generates and deterministically ranks 6 strategies (including combined Age + State and Age + Region generalizations) with interactive selection, metric previews, and manual application confirmation.
8. **k-Anonymity Analysis** — Equivalence-class sizing, protected vs. at-risk record counts, and downloadable group/record reports.
9. **Advanced Privacy Analysis** — Column-level exposure table, Plotly heatmap, and risk-level distribution.
10. **l-Diversity Analysis** — Distinct `l`-diversity evaluation excluding missing (`NaN`) sensitive values from diversity counts.
11. **t-Closeness Analysis** — Normalized Wasserstein-1 distance (numeric) and Total Variation Distance (categorical and boolean).
12. **Sensitive Attribute Disclosure Analysis** — Identifies homogeneous equivalence classes where all observed sensitive values are identical.
13. **Unified Privacy Compliance Dashboard** — Combines all four checks into one dashboard, avoids double-counting overlapping homogeneity risk (`l=2` vs. disclosure), renders Plotly visualizations, and supports Original vs. Protected dataset toggling.
14. **Sanitized CSV & Excel Exports** — All 12 CSV downloads and the **15-sheet** `.xlsx` Privacy Assessment Report (10 structured assessment sheets + 5 preserved detailed compliance sheets, with `"Not Run"`/`"Not Available"` handling for partial workflows) neutralize spreadsheet formula injection (CWE-1236) in both column headers and cell values.

---

## Technology Stack

- **Language:** Python 3.10+ (tested on Python 3.13.5)
- **Web UI:** Streamlit (`>=1.36`)
- **Data Processing:** pandas (`>=2.0`), NumPy (`>=1.24`)
- **Statistics:** SciPy (`>=1.10`)
- **Visualization:** Plotly (`>=5.0`)
- **Excel Support:** openpyxl (`>=3.1`, `.xlsx`), xlrd (`>=2.0`, legacy `.xls` read-only)
- **Testing:** pytest (`>=8.0`, in `requirements-dev.txt`)

---

## Project Architecture

DataShield AI uses a single-process Streamlit application (`app.py`) backed by stateless analytical modules under `modules/` and in-memory `st.session_state` state management.

```text
app.py (Streamlit UI, navigation, session state, charts, downloads)
 └── modules/
      ├── file_handler.py          # Upload validation, binary/signature checks, encoding fallback
      ├── export_security.py       # Formula-injection sanitization for CSV and Excel exports
      ├── excel_reporter.py        # 15-sheet comprehensive Excel Privacy Assessment Report
      ├── data_profiler.py         # Dataset/column/numeric/categorical profiling
      ├── pii_detector.py          # Pattern matching + token-boundary column classification
      ├── privacy_risk.py          # Weighted 0–100 preliminary risk scoring
      ├── anonymizer.py            # Mask / Suppress / Keep transformations
      ├── generalizer.py           # Age intervals, Indian City/State/UT -> Region & flexible column matching
      ├── utility_evaluator.py     # Statistical, interval NCP, and hierarchy utility evaluation
      ├── k_anonymity.py           # Equivalence-class k-anonymity evaluation
      ├── optimization_engine.py   # Generates, evaluates, and ranks 6 anonymization strategies
      ├── privacy_analyzer.py      # Column-level exposure scoring
      ├── l_diversity.py           # Distinct l-diversity (excluding NaN sensitive values)
      ├── t_closeness.py           # Wasserstein-1 (numeric) / TVD (categorical/bool) t-closeness
      ├── disclosure_analyzer.py   # Homogeneity disclosure risk analysis
      └── privacy_compliance.py    # Unified compliance orchestrator (3 independent scored models)
```

---

## Folder Structure

```text
DataShield-AI/
├── .github/
│   └── workflows/
│       └── tests.yml
├── .streamlit/
│   └── config.toml
├── app.py
├── requirements.txt
├── requirements-dev.txt
├── README.md
├── .gitignore
├── modules/
│   ├── __init__.py
│   ├── anonymizer.py
│   ├── data_profiler.py
│   ├── disclosure_analyzer.py
│   ├── excel_reporter.py
│   ├── export_security.py
│   ├── file_handler.py
│   ├── generalizer.py
│   ├── k_anonymity.py
│   ├── l_diversity.py
│   ├── optimization_engine.py
│   ├── pii_detector.py
│   ├── privacy_analyzer.py
│   ├── privacy_compliance.py
│   ├── privacy_risk.py
│   ├── t_closeness.py
│   └── utility_evaluator.py
├── sample_data/
│   ├── datashield_privacy_compliance_test.csv
│   └── sample_customer.csv
└── tests/
    ├── test_anonymizer.py
    ├── test_data_profiler.py
    ├── test_disclosure_analyzer.py
    ├── test_excel_reporter.py
    ├── test_export_security.py
    ├── test_file_handler.py
    ├── test_generalizer.py
    ├── test_l_diversity.py
    ├── test_k_anonymity.py
    ├── test_optimization_engine.py
    ├── test_pii_detector.py
    ├── test_privacy_analyzer.py
    ├── test_privacy_compliance.py
    ├── test_t_closeness.py
    └── test_utility_evaluator.py
```

---

## Setup and Installation (Windows)

Open PowerShell or Command Prompt inside the project directory:

```powershell
python -m venv .venv
.venv\Scripts\activate
python -m pip install --upgrade pip
pip install -r requirements.txt
```

To install test/development dependencies as well:

```powershell
pip install -r requirements-dev.txt
```

## Running the Application

With the virtual environment activated:

```powershell
streamlit run app.py
```

Streamlit will start a local web server (usually `http://localhost:8501`).

Sample synthetic datasets are provided in `sample_data/` for trying out the workflow:
- `sample_data/sample_customer.csv`
- `sample_data/datashield_privacy_compliance_test.csv`

## Running Tests

Install `requirements-dev.txt`, then run from the project root:

```powershell
python -m pytest -v
```

## Theme Configuration

Default Streamlit theming is configured in `.streamlit/config.toml` using DataShield AI's emerald palette (`#059669` primary, `#F0FDF4` secondary surface, `#FFFFFF` background, `#0F172A` text). It also aligns `server.maxUploadSize = 20` (MB) with `modules/file_handler.py` and disables Streamlit usage telemetry (`browser.gatherUsageStats = false`). Users can still toggle Streamlit's light/dark mode from the app menu; `app.py` uses CSS theme variables (`--background-color`, `--secondary-background-color`) so metric cards and containers adapt accordingly.

## Continuous Integration (GitHub Actions)

`.github/workflows/tests.yml` runs automatically on pushes and pull requests targeting `main` or `master`:
- Sets up Python `3.13` with pip caching.
- Installs `requirements-dev.txt`.
- Runs `python -m pytest -v` and fails the build if any test fails.
- Requires no local datasets, credentials, secrets, or manual input.

## Deploying to Streamlit Community Cloud

1. Push the repository to GitHub (excluding local `.venv/`, `backups/`, and generated CSV/XLSX outputs — already covered by `.gitignore`).
2. Sign in to Streamlit Community Cloud and select **New app**.
3. Choose the repository, branch (`main`), and main file path: `app.py`.
4. Leave **Secrets** empty (the application does not require API keys or credentials).
5. Deploy from the repository root. Dependencies are installed automatically from `requirements.txt`, and `.streamlit/config.toml` applies the default theme and upload limit.

> **Cloud Deployment Notes:** Streamlit Community Cloud enforces shared CPU/memory limits and puts idle apps to sleep. Both the server config and `modules/file_handler.py` cap uploads at **20 MB**. Do not upload real confidential or regulated personal data to a public deployment.

---

## Privacy Techniques Explained

### PII Detection (`modules/pii_detector.py`)
Scans column values using compiled regular expressions (`Email`, `Indian Phone`, `Aadhaar-like Number`, `PAN-like Number`) and classifies unmatched column names using token/whole-phrase matching (supporting spaces, underscores, hyphens, and camelCase). Non-personal metadata names such as `Stage`, `Manager`, `Company`, `Filename`, `file_name`, and `product_name` are excluded to avoid substring false positives.

### Privacy Risk Analysis (`modules/privacy_risk.py`)
Computes an explainable preliminary risk score from `0` to `100`:
- Direct Identifiers: up to `30` points (`10` per column)
- Quasi-Identifiers: up to `30` points (`10` per column)
- Sensitive Attributes: up to `20` points (`10` per column)
- Quasi-Identifier Uniqueness: up to `20` points (proportional to unique equivalence-class records)

### Anonymization & Generalization (`modules/anonymizer.py`, `modules/generalizer.py`)
Always operates on a deep copy of the uploaded DataFrame:
- **Mask:** Partially hides detected identifiers (email, phone, Aadhaar-like, PAN-like, name) or replaces other types with `[MASKED]`.
- **Suppress:** Replaces non-missing values with `[SUPPRESSED]`.
- **Keep:** Retains original values unchanged.
- **Generalize:** Converts age columns (`Age`, `Customer_Age`, `age_years`, etc.) into configurable numeric intervals (default 10 years) and maps Indian cities/states (`City`, `city_name`, `Location`, `State`, `Province`, etc.) to `State`, `Region`, or normalized `Exact` levels across all 28 Indian states, 8 Union Territories, and major cities/aliases. Missing values map to `Unknown`, unknown places map to `Other`, and ambiguous/unsupported column names are left unchanged with a warning.

### k-Anonymity (`modules/k_anonymity.py`)
Groups records by selected quasi-identifiers (treating missing values as a groupable key) and verifies that every equivalence class contains at least `k` records. Reports achieved `k`, equivalence class counts, protected vs. at-risk records, and downloadable group/record reports.

### l-Diversity (`modules/l_diversity.py`)
Implements distinct `l`-diversity: each equivalence class must contain at least `l` distinct **non-missing** sensitive attribute values. Missing (`NaN`) values are excluded and counted separately so they cannot artificially satisfy diversity.

### t-Closeness (`modules/t_closeness.py`)
Measures whether each equivalence class's sensitive-attribute distribution stays within distance `t` of the global distribution:
- **Numerical attributes (excluding booleans):** Normalized Wasserstein-1 distance divided by the global range.
- **Categorical and boolean attributes:** Total Variation Distance (`0.5 * sum(|P_global - P_group|)`).
- Missing values are excluded from distributions and reported per group; groups with no observed sensitive values receive distance `1.0` and fail compliance.

### Sensitive Attribute Disclosure Analysis (`modules/disclosure_analyzer.py`)
Flags equivalence classes with homogeneity risk where all observed (non-missing) sensitive values are identical (`distinct == 1`). Groups containing only missing values are marked `"No Observed Values"` rather than falsely flagged as disclosed.

### Privacy-Utility Evaluation (`modules/utility_evaluator.py`)
Combines structural retention (`20%`, symmetric row and common-column ratios) and column retention (`80%`):
- **Direct numeric columns:** Mean and population standard-deviation (`ddof=0`) similarity × completeness.
- **Generalized numerical intervals:** Combines midpoint moment similarity with Normalized Certainty Penalty (NCP) retention, weighted by completeness and containment validity.
- **Categorical columns:** Total Variation Distance complement for non-hierarchical values, or hierarchy retention (`City → State → Region → Root`) for known geographic generalizations.
- **Masked/suppressed columns:** Score `0.0%`.

### Privacy-Utility Optimization (`modules/optimization_engine.py`)
Generates 6 anonymization strategies with flexible, case-insensitive `Age`/`City`/`State` column matching (preserving original column names):
- Strategy A — Basic Masking
- Strategy B — Age Generalization
- Strategy C — State Generalization
- Strategy D — Region Generalization
- Strategy E — Age + State Generalization
- Strategy F — Age + Region Generalization

Strategies are ranked deterministically by:
1. `Satisfies k` (descending)
2. `Balance Score` (`0.5 × Privacy + 0.5 × Utility`, descending)
3. `QI Utility Score` (descending)
4. `Retains QI Data` (descending)
5. `Utility Score` (descending)
6. `Privacy Score` (descending)
7. `Strategy` name (alphabetical ascending)

### Unified Privacy Compliance (`modules/privacy_compliance.py`)
Runs `k`-anonymity, `l`-diversity, `t`-closeness, and disclosure analysis together. All four diagnostic results are reported individually, while `compliance_percentage` is computed over the **three independent formal models** (`k`-anonymity, `l`-diversity, `t`-closeness) so overlapping homogeneity risk (`l=2` vs. disclosure) is not double-counted. `overall_status` is `"Compliant"` only when all four checks pass.

---

## Limitations and Disclaimers

- **No formal privacy guarantee or compliance certification:** This platform is an educational and analytical tool. Heuristic PII detection, masking, generalization, and summary metrics cannot guarantee complete anonymization, immunity from re-identification/linkage attacks, or legal/regulatory compliance (e.g., GDPR, DPDP, HIPAA). It is not a production-hardened security product.
- **Use synthetic data:** Do not upload real confidential or regulated personal data without appropriate security controls, legal review, and authentication (not included in this Streamlit app).
- **Detection & generalization scope:** Regex rules focus on Email, Indian Phone, Aadhaar-like (without Verhoeff checksum), and PAN-like formats. Geographic generalization covers all 28 Indian states, 8 Union Territories, and 186 mapped cities/aliases — not worldwide locations. Unrecognized locations map to `Other`.
- **Diversity & disclosure variants:** Implements distinct `l`-diversity (not entropy or recursive `(c, l)`-diversity) and homogeneity disclosure checks (not probabilistic or skewness attacks).
- **Legacy `.xls` deprecation warning & fixture coverage:** `pandas` 3.1.1 emits a `Pandas4Warning` noting that the `xlrd` engine is deprecated for a future `pandas` 4 release in favor of `calamine`. `.xls` support via `xlrd>=2.0` is retained to avoid adding an extra compiled dependency (`python-calamine`). Because `xlrd` is read-only and no `.xls` fixture or writer (`xlwt`/LibreOffice) is bundled, automated tests verify `.xlsx` round-trips and corrupt/disguised `.xls` rejection rather than a real legacy `.xls` workbook read.

## Future Improvements

- Add international geographic hierarchies beyond India.
- Add international identifier patterns (e.g., Luhn-validated payment cards, SSNs) and manual column classification overrides.
- Migrate legacy `.xls` reading from `xlrd` to `python-calamine` before upgrading to `pandas` 4.
- Add a real synthetic `.xls` test fixture and expand Playwright/browser UI integration tests.
- Split `app.py` into modular pages/components.

## License

No license file has been added yet. Licensing is pending selection by the repository owner (all rights remain reserved by default until a `LICENSE` file is added).
