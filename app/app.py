import streamlit as st
import pandas as pd
import sys
import os
from io import BytesIO
from datetime import datetime
import hashlib
from reportlab.lib.pagesizes import landscape, A4
from reportlab.lib import colors
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
from reportlab.lib.units import cm

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.validator import validate_billing
from src.ai_explainer import explain_errors

st.set_page_config(page_title="Billing Validator", layout="wide", initial_sidebar_state="collapsed")

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');

[data-testid="stAppViewContainer"] { background-color: #080b14; }
[data-testid="stHeader"] { background-color: #080b14; }
html, body, [class*="css"] { font-family: 'Inter', sans-serif; color: #e2e8f0; }

.header {
    padding: 2rem 0 1.5rem 0;
    border-bottom: 1px solid #1e2535;
    margin-bottom: 2rem;
    display: flex; align-items: center; gap: 1rem;
}
.header-icon {
    width: 44px; height: 44px;
    background: linear-gradient(135deg, #4f46e5, #7c3aed);
    border-radius: 12px;
    display: flex; align-items: center; justify-content: center;
    font-size: 1.3rem;
}
.header-title { font-size: 1.5rem; font-weight: 700; color: #f8fafc; letter-spacing: -0.5px; }
.header-sub { font-size: 0.8rem; color: #64748b; margin-top: 2px; }

.section-label {
    font-size: 0.7rem; font-weight: 600;
    text-transform: uppercase; letter-spacing: 1.5px;
    color: #475569; margin: 1.75rem 0 0.75rem 0;
}
.upload-title {
    font-size: 0.72rem; font-weight: 600;
    text-transform: uppercase; letter-spacing: 1px;
    color: #64748b; margin-bottom: 0.5rem;
}
.metric-card {
    background: #0d1117; border: 1px solid #1e2535;
    border-radius: 14px; padding: 1.25rem 1.5rem;
    position: relative; overflow: hidden;
}
.metric-card::before {
    content: ''; position: absolute; top: 0; left: 0; right: 0; height: 3px;
    background: linear-gradient(90deg, #4f46e5, #7c3aed);
}
.metric-card.ok::before { background: linear-gradient(90deg, #10b981, #059669); }
.metric-card.error::before { background: linear-gradient(90deg, #ef4444, #dc2626); }
.metric-icon { font-size: 1.4rem; margin-bottom: 0.5rem; }
.metric-val { font-size: 2.2rem; font-weight: 700; color: #f8fafc; line-height: 1; }
.metric-card.ok .metric-val { color: #10b981; }
.metric-card.error .metric-val { color: #ef4444; }
.metric-lbl { font-size: 0.72rem; color: #64748b; text-transform: uppercase; letter-spacing: 1px; margin-top: 0.3rem; }

.ai-card {
    background: #0d1117; border: 1px solid #1e2535;
    border-left: 3px solid #ef4444;
    border-radius: 0 12px 12px 0;
    padding: 1.1rem 1.3rem; margin-bottom: 0.75rem;
}
.ai-card:hover { border-left-color: #f87171; }
.ai-name { font-weight: 600; color: #f8fafc; font-size: 0.9rem; }
.ai-flag { font-size: 0.7rem; color: #ef4444; margin: 0.3rem 0 0.6rem; font-family: monospace; background: #1a0a0a; padding: 0.3rem 0.5rem; border-radius: 4px; display: inline-block; }
.ai-text { font-size: 0.83rem; color: #94a3b8; line-height: 1.7; }

.ai-error-banner {
    background: #1a0f0a; border: 1px solid #7c2d12;
    border-radius: 10px; padding: 1rem 1.25rem;
    color: #fb923c; font-size: 0.85rem; margin-bottom: 1rem;
}
.empty-state { text-align: center; padding: 5rem 0; color: #334155; }
.empty-icon { font-size: 3rem; margin-bottom: 1rem; }
.empty-text { font-size: 0.9rem; }

[data-testid="stDataFrame"] { border: 1px solid #1e2535 !important; border-radius: 10px !important; }
.stDownloadButton > button {
    background: #0d1117 !important; border: 1px solid #1e2535 !important;
    color: #94a3b8 !important; border-radius: 8px !important;
    font-size: 0.78rem !important; padding: 0.4rem 0.9rem !important; width: 100%;
}
.stDownloadButton > button:hover { border-color: #4f46e5 !important; color: #e2e8f0 !important; }
#MainMenu, footer { visibility: hidden; }
</style>
""", unsafe_allow_html=True)


def file_signature(f):
    if f is None:
        return None
    f.seek(0)
    content = f.read()
    f.seek(0)
    return hashlib.md5(content).hexdigest()

def reset_analysis():
    for key in ["explanations", "ai_failed", "ai_error", "result", "file_sig"]:
        if key in st.session_state:
            del st.session_state[key]

def generate_pdf(result, explanations=None):
    buffer = BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=landscape(A4),
                            leftMargin=1.5*cm, rightMargin=1.5*cm,
                            topMargin=1.5*cm, bottomMargin=1.5*cm)
    elements = []

    title_style  = ParagraphStyle('t', fontSize=16, fontName='Helvetica-Bold',
                                   textColor=colors.HexColor('#0f172a'), spaceAfter=4)
    sub_style    = ParagraphStyle('s', fontSize=9, fontName='Helvetica',
                                   textColor=colors.HexColor('#64748b'), spaceAfter=16)
    cell_style   = ParagraphStyle('c', fontSize=6.5, fontName='Helvetica',
                                   textColor=colors.HexColor('#374151'), leading=9)
    cell_err     = ParagraphStyle('e', fontSize=6.5, fontName='Helvetica',
                                   textColor=colors.HexColor('#ef4444'), leading=9)
    cell_ok      = ParagraphStyle('o', fontSize=6.5, fontName='Helvetica',
                                   textColor=colors.HexColor('#10b981'), leading=9)
    header_style = ParagraphStyle('h', fontSize=7, fontName='Helvetica-Bold',
                                   textColor=colors.white, leading=9)

    elements.append(Paragraph("Billing Validation Report", title_style))
    elements.append(Paragraph(f"Generated on {datetime.now().strftime('%B %d, %Y at %H:%M')}", sub_style))
    total  = len(result)
    errors = len(result[result["Status"] == "ERROR"])
    elements.append(Paragraph(f"Total: {total}  |  Passed: {total - errors}  |  Errors: {errors}", sub_style))
    elements.append(Spacer(1, 0.3*cm))

    display_cols = ["Employee_Name", "Project", "Hours_Worked", "Hours_Billed",
                    "Contract_Rate", "Rate_Charged", "Status", "Flags"]
    headers      = ["Employee", "Project", "Hrs\nWorked", "Hrs\nBilled",
                    "Contract\nRate", "Rate\nCharged", "Status", "Flags"]

    data = [[Paragraph(h, header_style) for h in headers]]
    for _, row in result.iterrows():
        is_error = row["Status"] == "ERROR"
        row_data = []
        for col in display_cols:
            val = str(row.get(col, ""))
            if col == "Status":
                s = cell_err if is_error else cell_ok
            elif col == "Flags" and is_error:
                s = cell_err
            else:
                s = cell_style
            row_data.append(Paragraph(val, s))
        data.append(row_data)

    col_widths = [3.2*cm, 1.8*cm, 1.8*cm, 1.8*cm, 2.2*cm, 2.2*cm, 1.8*cm, 11*cm]
    table = Table(data, colWidths=col_widths, repeatRows=1)
    ts = TableStyle([
        ('BACKGROUND',    (0,0), (-1,0),  colors.HexColor('#0f172a')),
        ('ROWBACKGROUNDS',(0,1), (-1,-1), [colors.HexColor('#f8fafc'), colors.white]),
        ('GRID',          (0,0), (-1,-1), 0.4, colors.HexColor('#e2e8f0')),
        ('VALIGN',        (0,0), (-1,-1), 'TOP'),
        ('TOPPADDING',    (0,0), (-1,-1), 5),
        ('BOTTOMPADDING', (0,0), (-1,-1), 5),
        ('LEFTPADDING',   (0,0), (-1,-1), 5),
        ('RIGHTPADDING',  (0,0), (-1,-1), 5),
    ])
    for i, (_, row) in enumerate(result.iterrows(), start=1):
        if row["Status"] == "ERROR":
            ts.add('BACKGROUND', (0,i), (-1,i), colors.HexColor('#fff5f5'))
    table.setStyle(ts)
    elements.append(table)

    if explanations:
        elements.append(Spacer(1, 0.6*cm))
        elements.append(Paragraph("AI Analysis", title_style))
        elements.append(Spacer(1, 0.2*cm))
        body = ParagraphStyle('b', fontSize=8, fontName='Helvetica',
                               textColor=colors.HexColor('#374151'), spaceAfter=8, leading=12)
        name = ParagraphStyle('n', fontSize=9, fontName='Helvetica-Bold',
                               textColor=colors.HexColor('#0f172a'), spaceAfter=2)
        for e in explanations:
            elements.append(Paragraph(f"{e['Employee_Name']} — Project {e['Project']}", name))
            elements.append(Paragraph(e['AI_Explanation'], body))

    doc.build(elements)
    buffer.seek(0)
    return buffer


# ── Header ─────────────────────────────────────────────────────────────────────
st.markdown("""
<div class="header">
    <div class="header-icon">📊</div>
    <div>
        <div class="header-title">Billing Validator</div>
        <div class="header-sub">Automated discrepancy detection · Timesheet · Contracts · Billing</div>
    </div>
</div>
""", unsafe_allow_html=True)

# ── File Upload ─────────────────────────────────────────────────────────────────
st.markdown('<div class="section-label">Upload Datasets</div>', unsafe_allow_html=True)
c1, c2, c3 = st.columns(3)
with c1:
    st.markdown('<div class="upload-title">🗂 Timesheet</div>', unsafe_allow_html=True)
    timesheet_file = st.file_uploader("Timesheet", type="csv", label_visibility="collapsed")
with c2:
    st.markdown('<div class="upload-title">📋 Contracts</div>', unsafe_allow_html=True)
    contracts_file = st.file_uploader("Contracts", type="csv", label_visibility="collapsed")
with c3:
    st.markdown('<div class="upload-title">💳 Billing</div>', unsafe_allow_html=True)
    billing_file = st.file_uploader("Billing", type="csv", label_visibility="collapsed")

# ── Main Logic ──────────────────────────────────────────────────────────────────
if timesheet_file and contracts_file and billing_file:

    # Detect if files changed since last analysis
    current_sig = (
        file_signature(timesheet_file),
        file_signature(contracts_file),
        file_signature(billing_file),
    )
    files_changed = current_sig != st.session_state.get("file_sig")

    # Show warning + button if files changed or no analysis yet
    has_result = "result" in st.session_state

    if files_changed or not has_result:
        if has_result and files_changed:
            st.warning("⚠ Files have changed. The current analysis may not reflect the uploaded data.", icon=None)

        if st.button("▶ Run Analysis", type="primary", use_container_width=False):
            reset_analysis()
            st.session_state.file_sig = current_sig

            timesheet = pd.read_csv(timesheet_file)
            contracts = pd.read_csv(contracts_file)
            billing   = pd.read_csv(billing_file)
            st.session_state.result = validate_billing(timesheet, contracts, billing)

            with st.spinner("Running AI analysis on flagged records..."):
                try:
                    st.session_state.explanations = explain_errors(st.session_state.result)
                    st.session_state.ai_failed    = False
                    st.session_state.ai_error     = ""
                except Exception as e:
                    st.session_state.explanations = []
                    st.session_state.ai_failed    = True
                    st.session_state.ai_error     = str(e)

            st.rerun()

    # ── Results ─────────────────────────────────────────────────────────────────
    if has_result and not files_changed:
        result     = st.session_state.result
        explanations = st.session_state.get("explanations", [])
        ai_failed  = st.session_state.get("ai_failed", False)
        ai_error   = st.session_state.get("ai_error", "")

        total    = len(result)
        n_errors = len(result[result["Status"] == "ERROR"])
        n_ok     = total - n_errors

        st.markdown('<div class="section-label">Summary</div>', unsafe_allow_html=True)
        m1, m2, m3 = st.columns(3)
        with m1:
            st.markdown(f'<div class="metric-card"><div class="metric-icon">📁</div><div class="metric-val">{total}</div><div class="metric-lbl">Total Records</div></div>', unsafe_allow_html=True)
        with m2:
            st.markdown(f'<div class="metric-card ok"><div class="metric-icon">✅</div><div class="metric-val">{n_ok}</div><div class="metric-lbl">Passed</div></div>', unsafe_allow_html=True)
        with m3:
            st.markdown(f'<div class="metric-card error"><div class="metric-icon">⚠️</div><div class="metric-val">{n_errors}</div><div class="metric-lbl">Errors Detected</div></div>', unsafe_allow_html=True)

        st.markdown('<div class="section-label">Validation Report</div>', unsafe_allow_html=True)
        tcol, e1, e2 = st.columns([4, 1, 1])
        with tcol:
            show_ai = st.toggle("Show AI Explanations", value=not ai_failed)
        with e1:
            csv_data = result.to_csv(index=False).encode("utf-8")
            st.download_button("⬇ Export CSV", csv_data, "validation_report.csv", "text/csv", use_container_width=True)
        with e2:
            pdf_data = generate_pdf(result, explanations if (show_ai and explanations) else None)
            st.download_button("⬇ Export PDF", pdf_data, "validation_report.pdf", "application/pdf", use_container_width=True)

        def highlight(row):
            c = "background-color: #0a1f14; color: #10b981" if row["Status"] == "OK" else "background-color: #1f0a0a; color: #ef4444"
            return [c if col == "Status" else "" for col in row.index]

        st.dataframe(
            result.style.apply(highlight, axis=1),
            use_container_width=True,
            hide_index=True,
            column_config={
                "Flags": st.column_config.TextColumn("Flags", width="large"),
                "Employee_Name": st.column_config.TextColumn("Employee", width="medium"),
                "Employee_ID": st.column_config.NumberColumn("ID", width="small"),
                "Project": st.column_config.TextColumn("Project", width="small"),
                "Hours_Worked": st.column_config.NumberColumn("Hrs Worked", width="small"),
                "Hours_Billed": st.column_config.NumberColumn("Hrs Billed", width="small"),
                "Contract_Rate": st.column_config.NumberColumn("Contract Rate", width="small"),
                "Rate_Charged": st.column_config.NumberColumn("Rate Charged", width="small"),
                "Max_Hours_Per_Week": st.column_config.NumberColumn("Max Hrs/Week", width="small"),
                "Financial_Impact": st.column_config.NumberColumn("Impact ($)", width="small", format="$%.2f"),
                "Status": st.column_config.TextColumn("Status", width="small"),
            }
        )

        if show_ai:
            st.markdown('<div class="section-label">AI Analysis</div>', unsafe_allow_html=True)
            if ai_failed:
                st.markdown(f'<div class="ai-error-banner">⚠ AI service temporarily unavailable. Last error: {ai_error}</div>', unsafe_allow_html=True)
            else:
                for e in explanations:
                    st.markdown(f"""
                    <div class="ai-card">
                        <div class="ai-name">⚠ {e['Employee_Name']} &mdash; Project {e['Project']}</div>
                        <div class="ai-flag">{e['Flags']}</div>
                        <div class="ai-text">{e['AI_Explanation']}</div>
                    </div>
                    """, unsafe_allow_html=True)

else:
    st.markdown("""
    <div class="empty-state">
        <div class="empty-icon">📂</div>
        <div class="empty-text">Upload all three CSV files above to begin validation</div>
    </div>
    """, unsafe_allow_html=True)