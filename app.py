import streamlit as st
from pypdf import PdfReader
from io import BytesIO
import os
import html
import hashlib

from text_cleaner import preprocess_text

from claim_verifier import (
    verify_claims,
    calculate_greenwashing_risk,
    calculate_esg_trust_score
)


# ==================================================
# PAGE CONFIGURATION
# ==================================================

st.set_page_config(
    page_title="ESG Claim Verification Assistant",
    page_icon="🌱",
    layout="wide",
    initial_sidebar_state="expanded"
)


# ==================================================
# SESSION STATE
# ==================================================

defaults = {
    "current_file_hash": None,
    "verification_results": None,
    "extracted_text": "",
    "cleaned_text": "",
    "sentences": [],
    "greenwashing": None,
    "trust": None,
    "page": "Home"
}

for key, value in defaults.items():
    if key not in st.session_state:
        st.session_state[key] = value


# ==================================================
# PROFESSIONAL WEBSITE CSS
# ==================================================
st.markdown("""
<style>

/* Main background and text */
.stApp {
    background: #F4F7FC !important;
    color: #1E293B !important;
}

.block-container {
    max-width: 1400px;
    padding: 2rem 3rem;
}

/* Hide default navigation */
[data-testid="stSidebarNav"] {
    display: none !important;
}

/* Sidebar */
section[data-testid="stSidebar"] {
    background: linear-gradient(180deg, #102A56, #174EA6) !important;
}

section[data-testid="stSidebar"] p,
section[data-testid="stSidebar"] span,
section[data-testid="stSidebar"] label,
section[data-testid="stSidebar"] label p,
section[data-testid="stSidebar"] label span,
section[data-testid="stSidebar"] h1,
section[data-testid="stSidebar"] h2,
section[data-testid="stSidebar"] h3,
section[data-testid="stSidebar"] [data-testid="stMarkdownContainer"] {
    color: #FFFFFF !important;
}

/* Sidebar navigation buttons */
section[data-testid="stSidebar"] div[role="radiogroup"] label {
    background: rgba(255,255,255,0.12) !important;
    border-radius: 10px !important;
    padding: 12px !important;
}

section[data-testid="stSidebar"] div[role="radiogroup"] label:hover {
    background: rgba(255,255,255,0.25) !important;
}

/* Hero section */
.hero {
    background: linear-gradient(120deg, #102A56, #2563EB) !important;
    padding: 45px !important;
    border-radius: 22px !important;
    margin-bottom: 30px !important;
    box-shadow: 0 8px 25px rgba(30,64,175,0.15);
}

/* IMPORTANT: Hero text must be white */
div[data-testid="stMarkdownContainer"] .hero h1 {
    color: #FFFFFF !important;
    font-size: 36px !important;
    font-weight: 800 !important;
}

div[data-testid="stMarkdownContainer"] .hero p {
    color: #FFFFFF !important;
    font-size: 16px !important;
    line-height: 1.7 !important;
}

/* Main headings */
.main .block-container h1,
.main .block-container h2,
.main .block-container h3,
.main .block-container h4 {
    color: #153E75 !important;
    font-weight: 750 !important;
}

/* Main paragraph text */
.main .block-container p,
.main .block-container li {
    color: #334155 !important;
    line-height: 1.7;
}

/* Metric cards */
div[data-testid="stMetric"] {
    background: #FFFFFF !important;
    padding: 22px !important;
    border: 1px solid #DBEAFE !important;
    border-radius: 16px !important;
    box-shadow: 0 4px 15px rgba(15,23,42,0.05);
}

div[data-testid="stMetric"] label {
    color: #64748B !important;
}

div[data-testid="stMetricValue"] {
    color: #1D4ED8 !important;
    font-weight: 800 !important;
}

/* File uploader */
div[data-testid="stFileUploader"] {
    background: #FFFFFF !important;
    border: 2px dashed #60A5FA !important;
    border-radius: 16px !important;
    padding: 20px !important;
}

div[data-testid="stFileUploaderDropzone"] {
    background: #EFF6FF !important;
    border: 1px solid #BFDBFE !important;
    border-radius: 12px !important;
}

div[data-testid="stFileUploaderDropzoneInstructions"] {
    color: #1E3A8A !important;
}

/* Buttons */
.stButton button,
.stDownloadButton button {
    background: #2563EB !important;
    color: #FFFFFF !important;
    border: none !important;
    border-radius: 10px !important;
    padding: 12px 20px !important;
    font-weight: 700 !important;
}

.stButton button:hover,
.stDownloadButton button:hover {
    background: #153E75 !important;
}

/* Text areas */
.stTextArea textarea {
    background: #FFFFFF !important;
    color: #1E293B !important;
    border: 1px solid #CBD5E1 !important;
    border-radius: 12px !important;
}

/* Expanders */
div[data-testid="stExpander"] {
    background: #FFFFFF !important;
    border: 1px solid #DBEAFE !important;
    border-radius: 12px !important;
}

/* Alerts */
div[data-testid="stAlert"] {
    border-radius: 12px !important;
}

/* Footer */
.footer {
    background: linear-gradient(120deg, #102A56, #2563EB) !important;
    padding: 30px !important;
    border-radius: 18px !important;
    text-align: center;
    margin-top: 35px;
}

.footer p {
    color: #FFFFFF !important;
    margin: 6px;
    font-size: 14px;
}

/* Mobile */
@media (max-width: 768px) {
    .block-container {
        padding: 1rem;
    }

    .hero {
        padding: 25px !important;
    }

    div[data-testid="stMarkdownContainer"] .hero h1 {
        font-size: 27px !important;
    }
}

</style>
""", unsafe_allow_html=True)


# ==================================================
# MESSAGE FUNCTION
# ==================================================

def show_message(message, message_type="success"):

    themes = {
        "success": ("#DCFCE7", "#166534", "✓"),
        "info": ("#DBEAFE", "#1D4ED8", "ℹ"),
        "warning": ("#FEF3C7", "#92400E", "⚠"),
        "error": ("#FEE2E2", "#991B1B", "✕")
    }

    bg, color, icon = themes.get(
        message_type,
        themes["info"]
    )

    safe_message = html.escape(str(message))

    st.markdown(
        f"""
        <div style="
            background:{bg};
            color:{color};
            padding:15px 20px;
            border-left:5px solid {color};
            border-radius:10px;
            margin:12px 0;
            font-size:15px;
            font-weight:600;
        ">
            <span style="color:{color} !important;">
                {icon} &nbsp; {safe_message}
            </span>
        </div>
        """,
        unsafe_allow_html=True
    )


# ==================================================
# HELPER FUNCTIONS
# ==================================================

def reset_analysis():

    st.session_state.verification_results = None
    st.session_state.extracted_text = ""
    st.session_state.cleaned_text = ""
    st.session_state.sentences = []
    st.session_state.greenwashing = None
    st.session_state.trust = None


def get_claim_status(result):

    return str(result.get("status", "")).strip()


def get_claims(results):

    if isinstance(results, dict):
        return results.get(
            "results",
            results.get("claims", [])
        )

    return results


def extract_report_text(uploaded_file):

    reader = PdfReader(
        BytesIO(uploaded_file.getvalue())
    )

    if reader.is_encrypted:
        raise ValueError("This PDF is password protected.")

    extracted_text = ""

    for page_number, page in enumerate(
        reader.pages,
        start=1
    ):

        page_text = page.extract_text() or ""

        if page_text.strip():

            extracted_text += (
                f"\n--- Page {page_number} ---\n"
                + page_text
                + "\n"
            )

    return extracted_text, len(reader.pages)


def prepare_scoring_results(results):

    scoring_results = []

    for result in results:

        item = result.copy()

        submitted = item.get(
            "submitted_pillar",
            item.get("pillar", "Unknown")
        )

        predicted = item.get(
            "predicted_pillar",
            item.get("suggested_pillar", "Unknown")
        )

        item["mismatch"] = (
            submitted != predicted
            and predicted != "Unknown"
        )

        scoring_results.append(item)

    return scoring_results


def run_verification(cleaned_text):

    results = verify_claims(cleaned_text)

    if not isinstance(results, list):
        raise ValueError(
            "Unexpected verification result format."
        )

    scoring_results = prepare_scoring_results(results)

    greenwashing = calculate_greenwashing_risk(
        scoring_results
    )

    trust = calculate_esg_trust_score(
        scoring_results
    )

    st.session_state.verification_results = results
    st.session_state.greenwashing = greenwashing
    st.session_state.trust = trust


# ==================================================
# SIDEBAR
# ==================================================

with st.sidebar:

    st.markdown("## 🌱 ESG Assistant")

    st.markdown("---")

    st.markdown("### Navigation")

    pages = [
        "Home",
        "Report Upload",
        "Claim Verification",
        "ESG Analytics",
        "Trust Analysis"
    ]

    selected_page = st.radio(
        "Select Page",
        pages,
        index=pages.index(st.session_state.page),
        label_visibility="collapsed"
    )

    st.session_state.page = selected_page

    st.markdown("---")

    st.markdown("### About Project")

    st.caption(
        "CAT1-061 | Artificial Intelligence & Data Science"
    )

    st.markdown("---")

    st.caption(
        "Building a smarter and more sustainable future."
    )


# ==================================================
# HEADER
# ==================================================

st.markdown("""
<div class="hero">
    <h1>🌱 ESG Claim Verification Assistant</h1>
    <p>Smart Insights for a Sustainable Future</p>
    <p>AI-Powered Sustainability Report Analysis</p>
</div>
""", unsafe_allow_html=True)


# ==================================================
# OUTPUT FOLDER
# ==================================================

os.makedirs("extracted_text", exist_ok=True)


# ==================================================
# HOME PAGE
# ==================================================

def home_page():

    st.markdown("## Welcome to ESG Analysis! 🌍")

    st.write(
        """
        Upload your company's sustainability report
        and discover meaningful Environmental, Social
        and Governance insights.
        """
    )

    st.write(
        """
        Our application analyzes ESG claims, identifies
        supporting evidence and detects potential
        greenwashing indicators.
        """
    )

    st.divider()

    st.markdown("## ✨ Explore Our Features")

    col1, col2, col3 = st.columns(3)

    with col1:

        st.markdown("### 📄 Report Analysis")

        st.write(
            "Upload sustainability reports in PDF format "
            "and extract meaningful information."
        )

    with col2:

        st.markdown("### 🔍 Claim Verification")

        st.write(
            "Verify ESG claims using supporting evidence "
            "and identify contradicted statements."
        )

    with col3:

        st.markdown("### 📊 ESG Analytics")

        st.write(
            "Explore greenwashing risk indicators "
            "and ESG trust scores."
        )

    st.divider()

    st.markdown("## ⚙️ How Our ESG Assistant Works")

    steps = [
        (
            "01. Upload Report",
            "Submit your sustainability report in PDF format."
        ),
        (
            "02. Extract and Process",
            "Extract report content and prepare text for analysis."
        ),
        (
            "03. Verify ESG Claims",
            "Analyze claims and identify supporting evidence."
        ),
        (
            "04. View ESG Insights",
            "Explore verification results, risk indicators and trust scores."
        )
    ]

    for title, description in steps:

        st.markdown(f"**{title}**")
        st.write(description)

    st.divider()

    if st.button(
        "📄 Start Report Analysis",
        use_container_width=True
    ):

        st.session_state.page = "Report Upload"
        st.rerun()


# ==================================================
# REPORT UPLOAD PAGE
# ==================================================

def upload_page():

    st.markdown("## 📄 Upload Your ESG Report")

    st.write(
        "Select a sustainability report in PDF format "
        "to begin the analysis."
    )

    uploaded_file = st.file_uploader(
        "Choose your PDF file",
        type=["pdf"],
        help="Upload a readable PDF sustainability report.",
        key="esg_pdf_uploader"
    )

    if uploaded_file is None:

        show_message(
            "Your sustainability journey starts here! Upload a PDF to continue.",
            "info"
        )

        return

    file_bytes = uploaded_file.getvalue()

    file_hash = hashlib.sha256(
        file_bytes
    ).hexdigest()

    if st.session_state.current_file_hash != file_hash:

        reset_analysis()

        st.session_state.current_file_hash = file_hash

        try:

            with st.spinner("Extracting PDF text..."):

                extracted_text, total_pages = extract_report_text(
                    uploaded_file
                )

            st.session_state.extracted_text = extracted_text

            st.session_state.total_pages = total_pages

        except Exception as error:

            show_message(
                f"PDF processing failed: {error}",
                "error"
            )

            return

    extracted_text = st.session_state.extracted_text

    if not extracted_text.strip():

        show_message(
            "No readable text found. This PDF may contain scanned images.",
            "warning"
        )

        return

    show_message(
        "PDF uploaded successfully!",
        "success"
    )

    word_count = len(extracted_text.split())

    st.divider()

    st.markdown("## 📊 Document Overview")

    col1, col2, col3 = st.columns(3)

    col1.metric(
        "📑 Total Pages",
        st.session_state.total_pages
    )

    col2.metric(
        "📝 Total Words",
        word_count
    )

    col3.metric(
        "📄 Document Size",
        f"{len(file_bytes) / 1024:.1f} KB"
    )

    st.divider()

    st.markdown("## 🔍 Extracted Report Content")

    with st.expander(
        "View Extracted Document Content",
        expanded=False
    ):

        st.text_area(
            "Extracted Text",
            value=extracted_text,
            height=350
        )

    output_filename = (
        os.path.splitext(uploaded_file.name)[0]
        + "_extracted.txt"
    )

    output_path = os.path.join(
        "extracted_text",
        output_filename
    )

    with open(
        output_path,
        "w",
        encoding="utf-8"
    ) as file:

        file.write(extracted_text)

    st.download_button(
        label="⬇ Download Extracted Text",
        data=extracted_text,
        file_name=output_filename,
        mime="text/plain",
        use_container_width=True
    )

    st.divider()

    st.markdown("## 🧹 Text Cleaning & Preprocessing")

    try:

        cleaned_text, sentences = preprocess_text(
            extracted_text
        )

        st.session_state.cleaned_text = cleaned_text
        st.session_state.sentences = sentences

        show_message(
            "Text cleaning completed successfully!",
            "success"
        )

    except Exception as error:

        show_message(
            f"Text preprocessing failed: {error}",
            "error"
        )

        return

    with st.expander(
        "View Cleaned ESG Content",
        expanded=False
    ):

        st.text_area(
            "Cleaned Text",
            value=cleaned_text,
            height=300
        )

    cleaned_filename = (
        os.path.splitext(uploaded_file.name)[0]
        + "_cleaned.txt"
    )

    cleaned_path = os.path.join(
        "extracted_text",
        cleaned_filename
    )

    with open(
        cleaned_path,
        "w",
        encoding="utf-8"
    ) as file:

        file.write(cleaned_text)

    st.download_button(
        label="⬇ Download Cleaned Text",
        data=cleaned_text,
        file_name=cleaned_filename,
        mime="text/plain",
        use_container_width=True
    )

    st.divider()

    st.markdown("## 📝 Sentence Segmentation")

    st.metric(
        "Total Sentences",
        len(sentences)
    )

    with st.expander(
        "View All Extracted Sentences",
        expanded=False
    ):

        for index, sentence in enumerate(
            sentences,
            start=1
        ):

            st.write(
                f"**{index}.** {sentence}"
            )

    st.divider()

    st.markdown("## 🔍 ESG Claim Verification")

    st.write(
        "Analyze the submitted ESG claims against "
        "information found in the uploaded report."
    )

    if st.button(
        "🚀 Verify ESG Claims",
        use_container_width=True
    ):

        try:

            with st.spinner("Analyzing ESG claims..."):

                run_verification(cleaned_text)

            show_message(
                "ESG claim verification completed successfully!",
                "success"
            )

            st.session_state.page = "Claim Verification"

            st.rerun()

        except Exception as error:

            show_message(
                f"Claim verification failed: {error}",
                "error"
            )


# ==================================================
# CLAIM VERIFICATION PAGE
# ==================================================

def verification_page():

    st.markdown("## 🔍 ESG Claim Verification")

    results = st.session_state.verification_results

    if results is None:

        show_message(
            "Please upload and process an ESG report first.",
            "info"
        )

        return

    if not results:

        show_message(
            "No ESG claims found in the uploaded document.",
            "warning"
        )

        return

    results = get_claims(results)

    if not isinstance(results, list):

        st.error("Unexpected verification result format.")
        return

    supported_count = sum(
        1 for result in results
        if get_claim_status(result) == "Supported"
    )

    contradicted_count = sum(
        1 for result in results
        if get_claim_status(result) == "Contradicted"
    )

    insufficient_count = sum(
        1 for result in results
        if get_claim_status(result) == "Insufficient Evidence"
    )

    st.success(
        f"{len(results)} ESG claims processed successfully!"
    )

    st.markdown("### 📊 Verification Dashboard")

    col1, col2, col3, col4 = st.columns(4)

    col1.metric("Total Claims", len(results))

    col2.metric("✅ Supported", supported_count)

    col3.metric("❌ Contradicted", contradicted_count)

    col4.metric("⚠️ Insufficient", insufficient_count)

    st.divider()

    st.markdown("### 📋 Individual Claim Results")

    for result in results:

        status = get_claim_status(result)

        with st.expander(
            f"{result.get('id', 'ESG Claim')} — {status}",
            expanded=True
        ):

            st.markdown("**Submitted Claim**")

            st.write(result.get("claim", "Not available"))

            if status == "Supported":

                show_message(
                    "Claim Supported",
                    "success"
                )

            elif status == "Contradicted":

                show_message(
                    "Claim Contradicted",
                    "error"
                )

            else:

                show_message(
                    "Insufficient Evidence",
                    "warning"
                )

            submitted_pillar = result.get(
                "submitted_pillar",
                result.get("pillar", "Unknown")
            )

            predicted_pillar = result.get(
                "predicted_pillar",
                result.get("suggested_pillar", "Unknown")
            )

            col1, col2 = st.columns(2)

            with col1:

                st.markdown("**Submitted ESG Pillar**")
                st.write(submitted_pillar)

            with col2:

                st.markdown("**Suggested ESG Pillar**")
                st.write(predicted_pillar)

            mismatch = (
                submitted_pillar != predicted_pillar
                and predicted_pillar != "Unknown"
            )

            if mismatch:

                show_message(
                    "ESG Pillar Classification Mismatch Detected!",
                    "warning"
                )

            st.markdown("**Evidence Found**")

            evidence = result.get(
                "evidence",
                "No evidence found"
            )

            if isinstance(evidence, list):

                for evidence_item in evidence:
                    st.write(f"- {evidence_item}")

            else:

                st.write(evidence)

            st.markdown("**Explanation**")

            reason = result.get(
                "reason",
                result.get(
                    "explanation",
                    "No explanation available"
                )
            )

            st.write(reason)

            risk = result.get(
                "risk",
                result.get(
                    "risk_level",
                    "Not Available"
                )
            )

            st.markdown("**Risk Level**")

            st.write(risk)


# ==================================================
# ESG ANALYTICS PAGE
# ==================================================

def analytics_page():

    st.markdown("## 📊 ESG Analytics")

    results = st.session_state.verification_results

    if not results:

        show_message(
            "Please upload and verify an ESG report first.",
            "info"
        )

        return

    results = get_claims(results)

    supported = sum(
        1 for result in results
        if get_claim_status(result) == "Supported"
    )

    contradicted = sum(
        1 for result in results
        if get_claim_status(result) == "Contradicted"
    )

    insufficient = sum(
        1 for result in results
        if get_claim_status(result) == "Insufficient Evidence"
    )

    total = len(results)

    col1, col2, col3, col4 = st.columns(4)

    col1.metric("Total Claims", total)

    col2.metric("Supported", supported)

    col3.metric("Contradicted", contradicted)

    col4.metric("Insufficient", insufficient)

    st.divider()

    st.markdown("### 📈 Claim Verification Distribution")

    st.bar_chart({
        "Number of Claims": {
            "Supported": supported,
            "Contradicted": contradicted,
            "Insufficient Evidence": insufficient
        }
    })

    pillar_counts = {
        "Environmental": 0,
        "Social": 0,
        "Governance": 0
    }

    for result in results:

        pillar = str(
            result.get(
                "predicted_pillar",
                result.get(
                    "suggested_pillar",
                    result.get("pillar", "")
                )
            )
        ).lower()

        if "environment" in pillar:

            pillar_counts["Environmental"] += 1

        elif "social" in pillar:

            pillar_counts["Social"] += 1

        elif "governance" in pillar:

            pillar_counts["Governance"] += 1

    st.divider()

    st.markdown("### 🌍 ESG Pillar Distribution")

    st.bar_chart({
        "Number of Claims": pillar_counts
    })

    st.caption(
        "Analytics are calculated from the claims detected "
        "in the uploaded report."
    )


# ==================================================
# TRUST ANALYSIS PAGE
# ==================================================

def trust_page():

    st.markdown("## 🏆 ESG Trust Analysis")

    greenwashing = st.session_state.greenwashing
    trust = st.session_state.trust

    if greenwashing is None or trust is None:

        show_message(
            "Please upload and verify an ESG report first.",
            "info"
        )

        return

    st.markdown("### 🚨 Greenwashing Risk Analysis")

    risk_score = greenwashing["risk_score"]
    risk_level = greenwashing["risk_level"]

    col1, col2 = st.columns(2)

    col1.metric(
        "Greenwashing Risk Score",
        f"{risk_score}/100"
    )

    col2.metric(
        "Overall Risk Level",
        risk_level
    )

    st.progress(
        max(0.0, min(1.0, float(risk_score) / 100))
    )

    risk_reason = greenwashing.get(
        "reason",
        "No additional explanation available."
    )

    if risk_level == "High":

        show_message(risk_reason, "error")

    elif risk_level == "Medium":

        show_message(risk_reason, "warning")

    elif risk_level == "Low":

        show_message(risk_reason, "success")

    else:

        show_message(risk_reason, "info")

    st.divider()

    st.markdown("### 🏆 ESG Trust Score")

    trust_score = trust["trust_score"]
    trust_rating = trust["rating"]

    col1, col2 = st.columns(2)

    col1.metric(
        "ESG Trust Score",
        f"{trust_score}/100"
    )

    col2.metric(
        "Trust Rating",
        trust_rating
    )

    st.progress(
        max(0.0, min(1.0, float(trust_score) / 100))
    )

    if trust_rating == "High Trust":

        show_message(
            "The report has a high indicative trust score.",
            "success"
        )

    elif trust_rating == "Moderate Trust":

        show_message(
            "The report has a moderate indicative trust score.",
            "warning"
        )

    elif trust_rating == "Low Trust":

        show_message(
            "The report has a low indicative trust score.",
            "error"
        )

    st.info(
        "Note: Greenwashing Risk and ESG Trust Scores are "
        "calculated using this prototype's rule-based method. "
        "They are not official ESG ratings."
    )


# ==================================================
# DOWNLOAD VERIFICATION REPORT
# ==================================================

def download_report_page():

    results = st.session_state.verification_results

    if not results:
        return

    results = get_claims(results)

    greenwashing = st.session_state.greenwashing
    trust = st.session_state.trust

    st.divider()

    st.markdown("## 📥 Download Verification Report")

    report_lines = [
        "ESG CLAIM VERIFICATION REPORT",
        "=" * 45,
        f"Total Claims: {len(results)}",
        "",
        "INDIVIDUAL CLAIM RESULTS",
        "=" * 45
    ]

    for result in results:

        report_lines.extend([
            "",
            f"Claim ID: {result.get('id', 'N/A')}",
            f"Claim: {result.get('claim', 'N/A')}",
            f"Status: {result.get('status', 'N/A')}",
            f"Submitted Pillar: {result.get('submitted_pillar', result.get('pillar', 'Unknown'))}",
            f"Suggested Pillar: {result.get('predicted_pillar', result.get('suggested_pillar', 'Unknown'))}",
            f"Evidence: {result.get('evidence', 'No evidence found')}",
            f"Explanation: {result.get('reason', result.get('explanation', 'Not available'))}",
            f"Risk Level: {result.get('risk', result.get('risk_level', 'Not available'))}"
        ])

    report_lines.extend([
        "",
        "GREENWASHING RISK ANALYSIS",
        "=" * 45,
        f"Risk Score: {greenwashing['risk_score']}/100",
        f"Risk Level: {greenwashing['risk_level']}",
        "",
        "ESG TRUST ANALYSIS",
        "=" * 45,
        f"Trust Score: {trust['trust_score']}/100",
        f"Trust Rating: {trust['rating']}",
        "",
        "Disclaimer: These scores are prototype rule-based "
        "indicators and are not official ESG ratings."
    ])

    verification_report = "\n".join(report_lines)

    st.download_button(
        label="⬇ Download ESG Verification Report",
        data=verification_report,
        file_name="ESG_Verification_Report.txt",
        mime="text/plain",
        use_container_width=True
    )


# ==================================================
# MAIN PAGE ROUTING
# ==================================================

page = st.session_state.page

if page == "Home":

    home_page()

elif page == "Report Upload":

    upload_page()

elif page == "Claim Verification":

    verification_page()

elif page == "ESG Analytics":

    analytics_page()

elif page == "Trust Analysis":

    trust_page()


# ==================================================
# REPORT DOWNLOAD
# ==================================================

if st.session_state.verification_results:

    download_report_page()


# ==================================================
# FOOTER
# ==================================================

st.markdown("---")

st.markdown("""
<div class="footer">
    <p style="font-size:21px; font-weight:800;">
        🌱 ESG Claim Verification Assistant
    </p>
    <p>CAT1-061 | Artificial Intelligence & Data Science</p>
    <p>Building a smarter and more sustainable future.</p>
    <p>© 2026 ESG Verification Project</p>
</div>
""", unsafe_allow_html=True)