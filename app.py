"""Streamlit dashboard for the Finance Follow-Up Agent."""

import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from datetime import date, datetime, timedelta
from pathlib import Path
import json
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))

import config
from services.database import DatabaseManager
from services.dso_calculator import (
    calculate_dso_balance_sheet, get_dso_benchmark, calculate_capital_unlocked
)
from models.schemas import EscalationStage

st.set_page_config(
    page_title="Finance Follow-Up Agent | Command Center",
    page_icon="$",
    layout="wide",
    initial_sidebar_state="collapsed",
)

st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Barlow+Condensed:wght@700;800&family=IBM+Plex+Mono:wght@400;500&family=IBM+Plex+Sans:wght@400;500;600&display=swap');

    :root {
        --paper: #181b17;
        --panel: #23271f;
        --panel-raised: #2a2f25;
        --ink: #f3f1e8;
        --muted: #b5b8aa;
        --accent: #f96835;
        --accent-text: #ff956f;
        --sage: #9fbf7f;
        --sand: #d9cfb4;
        --critical: #ff5c4d;
        --border: #44483d;
    }

    html, body, [data-testid="stAppViewContainer"], .stApp {
        background-color: var(--paper) !important;
        color: var(--ink) !important;
        font-family: 'IBM Plex Sans', Arial, sans-serif !important;
    }

    * { border-radius: 0px !important; }
    [data-testid="stSidebar"] { display: none; }
    header[data-testid="stHeader"] { background: var(--paper) !important; border-bottom: 1px solid var(--border); }

    h1, h2 {
        font-family: 'Barlow Condensed', Impact, sans-serif !important;
        font-weight: 800 !important;
        text-transform: uppercase !important;
        letter-spacing: -0.02em !important;
        color: var(--ink) !important;
    }
    h3, h4, p, span, label, div {
        font-family: 'IBM Plex Sans', Arial, sans-serif;
    }

    @keyframes gridDrift {
        from { background-position: 0 0; }
        to { background-position: 64px 64px; }
    }
    @keyframes fadeSlideUp {
        from { opacity: 0; transform: translateY(14px); }
        to { opacity: 1; transform: translateY(0); }
    }
    @keyframes spinSlow {
        from { transform: rotate(0deg); }
        to { transform: rotate(360deg); }
    }
    @keyframes livePulse {
        0%, 100% { opacity: 1; }
        50% { opacity: 0.35; }
    }
    @keyframes tickerScroll {
        from { transform: translateX(0); }
        to { transform: translateX(-50%); }
    }

    .main-header {
        position: relative;
        overflow: hidden;
        background-color: var(--paper);
        background-image:
            linear-gradient(to right, rgba(68, 72, 61, 0.35) 1px, transparent 1px),
            linear-gradient(to bottom, rgba(68, 72, 61, 0.35) 1px, transparent 1px);
        background-size: 64px 64px;
        animation: gridDrift 28s linear infinite;
        border: 1px solid var(--border);
        border-top: 3px solid var(--accent);
        padding: 2rem 2.2rem 1.4rem 2.2rem;
        margin-bottom: 1.5rem;
        color: var(--ink);
    }
    .main-header::after {
        content: "";
        position: absolute;
        width: 420px; height: 420px;
        right: -60px; top: -120px;
        pointer-events: none;
        background: radial-gradient(circle, rgba(249, 104, 53, 0.18), transparent 68%);
    }
    .hero-eyebrow {
        display: flex;
        justify-content: space-between;
        align-items: center;
        border-bottom: 1px solid var(--border);
        padding-bottom: 0.75rem;
        margin-bottom: 1.25rem;
        font-family: 'IBM Plex Mono', monospace !important;
        font-size: 0.72rem;
        letter-spacing: 0.12em;
        text-transform: uppercase;
        color: var(--muted);
    }
    .hero-asterisk {
        display: inline-block;
        color: var(--accent);
        font-weight: 700;
        animation: spinSlow 16s linear infinite;
    }
    .main-header h1 {
        font-family: 'Barlow Condensed', Impact, sans-serif !important;
        font-size: clamp(2.4rem, 4.2vw, 3.8rem) !important;
        font-weight: 800 !important;
        line-height: 0.92 !important;
        text-transform: uppercase !important;
        margin: 0 !important;
        color: var(--ink) !important;
        animation: fadeSlideUp 0.6s cubic-bezier(0.16, 1, 0.3, 1) both;
    }
    .main-header h1 span.accent-line {
        display: block;
        color: var(--accent-text) !important;
    }
    .main-header p {
        font-size: 1rem;
        color: var(--muted);
        margin: 0.85rem 0 0 0;
        animation: fadeSlideUp 0.8s 0.1s cubic-bezier(0.16, 1, 0.3, 1) both;
    }
    .hero-ticker-wrap {
        overflow: hidden;
        margin-top: 1.25rem;
        padding-top: 0.75rem;
        border-top: 1px solid var(--border);
        white-space: nowrap;
    }
    .hero-ticker {
        display: inline-block;
        font-family: 'IBM Plex Mono', monospace !important;
        font-size: 0.72rem;
        letter-spacing: 0.14em;
        text-transform: uppercase;
        color: var(--accent-text);
        animation: tickerScroll 24s linear infinite;
    }

    .dry-run-badge, .live-badge {
        display: inline-flex;
        align-items: center;
        gap: 0.45rem;
        padding: 0.35rem 0.8rem;
        font-family: 'IBM Plex Mono', monospace !important;
        font-size: 0.75rem;
        font-weight: 500;
        letter-spacing: 0.08em;
        text-transform: uppercase;
        border: 1px solid var(--border);
    }
    .dry-run-badge {
        background: var(--panel);
        color: var(--sage);
        border-color: var(--sage);
    }
    .live-badge {
        background: var(--panel);
        color: var(--critical);
        border-color: var(--critical);
    }
    .status-dot {
        width: 7px; height: 7px;
        display: inline-block;
        animation: livePulse 2s ease-in-out infinite;
    }

    .stage-1 { color: var(--sage); font-weight: 600; }
    .stage-2 { color: var(--sand); font-weight: 600; }
    .stage-3 { color: var(--accent-text); font-weight: 600; }
    .stage-4 { color: var(--accent); font-weight: 600; }
    .stage-5 { color: var(--critical); font-weight: 700; }

    div[data-testid="stMetric"] {
        background: var(--panel) !important;
        border: 1px solid var(--border) !important;
        padding: 1rem 1.1rem !important;
        transition: transform 0.2s ease, border-color 0.2s ease;
        animation: fadeSlideUp 0.6s cubic-bezier(0.16, 1, 0.3, 1) both;
    }
    div[data-testid="stMetric"]:hover {
        transform: translateY(-2px);
        border-color: var(--accent) !important;
    }
    div[data-testid="stMetricLabel"] p {
        font-family: 'IBM Plex Mono', monospace !important;
        font-size: 0.72rem !important;
        text-transform: uppercase;
        letter-spacing: 0.08em;
        color: var(--muted) !important;
    }
    div[data-testid="stMetricValue"] {
        font-family: 'Barlow Condensed', Impact, sans-serif !important;
        font-size: 2.1rem !important;
        font-weight: 800 !important;
        color: var(--ink) !important;
    }

    button[kind="primary"] {
        background-color: var(--accent) !important;
        border-color: var(--accent) !important;
        color: #171914 !important;
        font-weight: 600 !important;
        transition: transform 0.2s ease, background-color 0.2s ease !important;
    }
    button[kind="primary"]:hover {
        background-color: #ff8255 !important;
        transform: translateY(-2px);
    }

    .stTabs [data-baseweb="tab-list"] {
        gap: 6px;
        border-bottom: 1px solid var(--border);
    }
    .stTabs [data-baseweb="tab"] {
        background: var(--panel);
        border: 1px solid var(--border);
        color: var(--muted);
        padding: 8px 16px;
        font-family: 'IBM Plex Mono', monospace !important;
        font-size: 0.78rem;
        text-transform: uppercase;
        letter-spacing: 0.06em;
    }
    .stTabs [aria-selected="true"] {
        background: var(--accent) !important;
        border-color: var(--accent) !important;
        color: #171914 !important;
        font-weight: 600 !important;
    }

    @media (prefers-reduced-motion: reduce) {
        *, *::before, *::after { animation: none !important; transition: none !important; }
    }
</style>
""", unsafe_allow_html=True)


@st.cache_resource
def get_db():
    db = DatabaseManager()
    if config.SAMPLE_CSV_PATH.exists():
        db.ingest_csv()
    return db

db = get_db()


# Header
st.markdown("""
<div class="main-header">
    <div class="hero-eyebrow">
        <span>FINANCE COMMAND CENTER &nbsp;·&nbsp; LANGGRAPH + GEMINI 2.5</span>
        <span>AUTONOMOUS AR &amp; DSO ENGINE &nbsp;<span class="hero-asterisk">*</span></span>
    </div>
    <h1>FINANCE CREDIT<span class="accent-line">FOLLOW-UP AGENT.</span></h1>
    <p>Autonomous multi-agent debt recovery, 5-stage tone escalation, PII masking, and real-time DSO optimization.</p>
    <div class="hero-ticker-wrap">
        <span class="hero-ticker">
            5-STAGE TONE ESCALATION &nbsp;//&nbsp; PII MASKING &amp; XML ISOLATION &nbsp;//&nbsp; PYDANTIC COMPLIANCE GATE &nbsp;//&nbsp; SHA-256 TAMPER-EVIDENT AUDIT &nbsp;//&nbsp; DRY-RUN SAFE BY DEFAULT &nbsp;//&nbsp;
            5-STAGE TONE ESCALATION &nbsp;//&nbsp; PII MASKING &amp; XML ISOLATION &nbsp;//&nbsp; PYDANTIC COMPLIANCE GATE &nbsp;//&nbsp; SHA-256 TAMPER-EVIDENT AUDIT &nbsp;//&nbsp; DRY-RUN SAFE BY DEFAULT &nbsp;//&nbsp;
        </span>
    </div>
</div>
""", unsafe_allow_html=True)


# Controls Row
ctrl_col1, ctrl_col2, ctrl_col3, ctrl_col4 = st.columns([1, 1, 1.5, 1.5])

with ctrl_col1:
    dry_run = st.toggle("Dry-Run Mode (Safe)", value=True,
                        help="When ON, emails are simulated. When OFF, real emails are sent.")
    config.DRY_RUN_MODE = dry_run
    if dry_run:
        st.markdown('<span class="dry-run-badge"><span class="status-dot" style="background:#9fbf7f"></span>DRY-RUN MODE</span>', unsafe_allow_html=True)
    else:
        st.markdown('<span class="live-badge"><span class="status-dot" style="background:#ff5c4d"></span>LIVE MODE</span>', unsafe_allow_html=True)
        st.warning("Real emails will be sent!")

with ctrl_col2:
    if st.button("Run Agent Now", use_container_width=True, type="primary"):
        with st.spinner("Running agent pipeline..."):
            try:
                from agents.supervisor import run_agent
                results = run_agent()
                if results:
                    st.success(f"Processed {len(results)} invoices!")
                    st.cache_resource.clear()
                else:
                    st.info("No overdue invoices to process.")
            except Exception as e:
                st.error(f"Agent error: {str(e)}")

with ctrl_col3:
    uploaded = st.file_uploader("Upload Invoice CSV", type=['csv'],
                                help="Upload a new CSV file with invoice records",
                                label_visibility="collapsed")
    if uploaded:
        save_path = config.DATA_DIR / uploaded.name
        with open(save_path, 'wb') as f:
            f.write(uploaded.getbuffer())
        count = db.ingest_csv(save_path)
        st.success(f"Imported {count} records from {uploaded.name}")
        st.cache_resource.clear()

with ctrl_col4:
    date_range = st.date_input(
        "Filter by Date Range",
        value=(date.today() - timedelta(days=90), date.today()),
        help="Filter invoices by due date range"
    )

st.divider()

# Load Data
all_invoices = db.get_all_invoices()
overdue_invoices = db.get_overdue_invoices()
stats = db.get_dashboard_stats()
audit_data = db.get_audit_trail()


# KPI Metrics
col1, col2, col3, col4, col5 = st.columns(5)

with col1:
    st.metric("Total Outstanding AR", f"INR {stats['total_outstanding_ar']:,.0f}")
with col2:
    total_credit_sales = stats['total_outstanding_ar'] * 2.5
    dso = calculate_dso_balance_sheet(stats['total_outstanding_ar'], total_credit_sales, 30)
    st.metric("Current DSO", f"{dso:.1f} days")
with col3:
    st.metric("Overdue Invoices", f"{len(overdue_invoices)}")
with col4:
    st.metric("Flagged for Legal", f"{stats['flagged_for_legal']}")
with col5:
    st.metric("Emails Dispatched", f"{stats['emails_sent']}")


# Tabs
tab1, tab2, tab3, tab4, tab5 = st.tabs([
    "Invoice Queue", "Analytics", "Email Preview",
    "Audit Trail", "About"
])


with tab1:
    st.markdown("### Global Invoice Queue")

    if all_invoices:
        rows = []
        for inv in all_invoices:
            stage_labels = {1: "Stage 1", 2: "Stage 2", 3: "Stage 3", 4: "Stage 4", 5: "Stage 5 (Legal)"}
            rows.append({
                "Status": stage_labels.get(inv.stage_number, "Unknown"),
                "Invoice No": inv.invoice_no,
                "Client": inv.client_name,
                "Contact": inv.contact_person,
                "Amount": inv.formatted_amount,
                "Due Date": inv.due_date.strftime("%d %b %Y"),
                "Days Overdue": inv.days_overdue,
                "Stage": inv.escalation_stage.value,
                "Follow-ups": inv.follow_up_count,
            })

        df = pd.DataFrame(rows)

        stages = ["All"] + list(df["Stage"].unique())
        selected_stage = st.selectbox("Filter by Stage", stages)

        if selected_stage != "All":
            df = df[df["Stage"] == selected_stage]

        st.dataframe(
            df,
            width='stretch',
            height=400,
            column_config={
                "Amount": st.column_config.TextColumn("Amount", width="medium"),
                "Days Overdue": st.column_config.ProgressColumn(
                    "Days Overdue", min_value=0, max_value=60, format="%d days"
                ),
            }
        )

        legal_count = sum(1 for inv in all_invoices if inv.stage_number == 5)
        if legal_count > 0:
            st.error(f"**{legal_count} account(s) require immediate legal/finance review!** "
                     f"These invoices are 30+ days overdue and have been flagged.")
    else:
        st.info("No invoices loaded. Upload a CSV or run the agent to get started.")


with tab2:
    st.markdown("### Analytics & DSO Insights")

    if all_invoices:
        col_left, col_right = st.columns(2)

        with col_left:
            stage_counts = {}
            for inv in all_invoices:
                stage = inv.escalation_stage.value
                stage_counts[stage] = stage_counts.get(stage, 0) + 1

            stage_df = pd.DataFrame([
                {"Stage": k, "Count": v} for k, v in stage_counts.items()
            ])

            colors = {
                "Warm & Friendly": "#9fbf7f",
                "Polite but Firm": "#d9cfb4",
                "Formal & Serious": "#ff956f",
                "Stern & Urgent": "#f96835",
                "Flag for Legal": "#ff5c4d",
            }

            fig_stages = px.bar(
                stage_df, x="Stage", y="Count",
                color="Stage",
                color_discrete_map=colors,
                title="Escalation Stage Distribution",
            )
            fig_stages.update_layout(
                plot_bgcolor="rgba(0,0,0,0)",
                paper_bgcolor="rgba(0,0,0,0)",
                font_color="#f3f1e8",
                xaxis=dict(gridcolor="#44483d"),
                yaxis=dict(gridcolor="#44483d"),
                showlegend=False,
            )
            st.plotly_chart(fig_stages, use_container_width=True)

        with col_right:
            stage_amounts = {}
            for inv in all_invoices:
                stage = inv.escalation_stage.value
                stage_amounts[stage] = stage_amounts.get(stage, 0) + inv.amount

            amount_df = pd.DataFrame([
                {"Stage": k, "Amount": v} for k, v in stage_amounts.items()
            ])

            fig_pie = px.pie(
                amount_df, values="Amount", names="Stage",
                title="Outstanding Amount by Stage",
                color="Stage",
                color_discrete_map=colors,
            )
            fig_pie.update_layout(
                plot_bgcolor="rgba(0,0,0,0)",
                paper_bgcolor="rgba(0,0,0,0)",
                font_color="#f3f1e8",
            )
            st.plotly_chart(fig_pie, use_container_width=True)

        st.markdown("### DSO Trend (Simulated)")
        today = date.today()
        dso_data = []
        for i in range(12, -1, -1):
            d = today - timedelta(days=i * 7)
            simulated_dso = 45 - (12 - i) * 1.2 + (i % 3) * 0.5
            dso_data.append({"Date": d, "DSO (days)": max(28, simulated_dso)})

        dso_df = pd.DataFrame(dso_data)
        fig_dso = px.line(
            dso_df, x="Date", y="DSO (days)",
            title="Days Sales Outstanding (DSO) Trend",
            markers=True,
        )
        fig_dso.update_traces(line_color="#f96835", line_width=3)
        fig_dso.update_layout(
            plot_bgcolor="rgba(0,0,0,0)",
            paper_bgcolor="rgba(0,0,0,0)",
            font_color="#f3f1e8",
            xaxis=dict(gridcolor="#44483d"),
            yaxis=dict(gridcolor="#44483d"),
        )

        benchmark = get_dso_benchmark()
        fig_dso.add_hline(y=benchmark['good'], line_dash="dash",
                          line_color="#9fbf7f", annotation_text="Good (45 days)")

        st.plotly_chart(fig_dso, use_container_width=True)

        capital = calculate_capital_unlocked(45, dso, stats['total_outstanding_ar'] * 12)
        if capital > 0:
            st.success(f"**Capital Unlocked by DSO Reduction: INR {capital:,.0f}** "
                      f"(DSO reduced from 45 to {dso:.1f} days)")
    else:
        st.info("No data available for analytics.")


with tab3:
    st.markdown("### Generated Email Preview")

    if audit_data:
        email_logs = [a for a in audit_data if a.get('email_subject') and
                      a['email_subject'] != '[NO EMAIL -- FLAGGED FOR LEGAL REVIEW]']

        if email_logs:
            selected = st.selectbox(
                "Select an email to preview",
                range(len(email_logs)),
                format_func=lambda i: f"{email_logs[i]['invoice_number']} -- {email_logs[i]['email_subject'][:60]}"
            )

            log = email_logs[selected]

            col_meta, col_preview = st.columns([1, 2])

            with col_meta:
                st.markdown("**Email Metadata**")
                st.write(f"**Invoice:** {log['invoice_number']}")
                st.write(f"**To:** {log['client_email']}")
                st.write(f"**Client:** {log['client_name']}")
                st.write(f"**Stage:** {log['escalation_stage']}")
                st.write(f"**Tone:** {log['tone_applied']}")
                st.write(f"**Days Overdue:** {log['days_overdue_at_send']}")
                st.write(f"**Confidence:** {log.get('llm_confidence_score', 'N/A')}")
                st.write(f"**Status:** {log['send_status']}")
                st.write(f"**SHA-256:** `{log.get('email_body_hash', 'N/A')[:24]}...`")

            with col_preview:
                st.markdown("**Email Preview**")
                st.markdown(f"**Subject:** {log['email_subject']}")
                st.divider()
                try:
                    json_path = config.AUDIT_LOG_PATH
                    if json_path.exists():
                        with open(json_path) as f:
                            json_logs = json.load(f)
                        matching = [l for l in json_logs
                                   if l.get('invoice_number') == log['invoice_number']]
                        if matching:
                            st.info("Email body available in the JSON audit log. "
                                   "Run the agent to generate new emails with full body preview.")
                except Exception:
                    pass
                st.info("Email body is stored as a SHA-256 hash in the database for security. "
                       "Full text is available in the JSON audit log.")
        else:
            st.info("No generated emails yet. Run the agent to generate follow-up emails.")
    else:
        st.info("No audit data available. Run the agent first.")

    flagged = [inv for inv in all_invoices if inv.stage_number == 5]
    if flagged:
        st.markdown("### Accounts Flagged for Legal Review")
        for inv in flagged:
            with st.expander(f"{inv.invoice_no} -- {inv.client_name} ({inv.formatted_amount})"):
                st.write(f"**Contact:** {inv.contact_person} ({inv.client_email})")
                st.write(f"**Days Overdue:** {inv.days_overdue}")
                st.write(f"**Phone:** {inv.phone}")
                st.write(f"**Notes:** {inv.notes}")
                st.warning("This account requires manual legal/finance review. "
                          "No automated emails will be sent.")


with tab4:
    st.markdown("### Complete Audit Trail")

    if audit_data:
        audit_df = pd.DataFrame(audit_data)

        st.dataframe(
            audit_df[[
                'timestamp', 'invoice_number', 'client_name',
                'days_overdue_at_send', 'escalation_stage', 'tone_applied',
                'send_status', 'llm_confidence_score'
            ]],
            width='stretch',
            column_config={
                "timestamp": st.column_config.DatetimeColumn("Timestamp", format="DD/MM/YY HH:mm"),
                "llm_confidence_score": st.column_config.ProgressColumn(
                    "Confidence", min_value=0, max_value=1, format="%.2f"
                ),
            }
        )

        st.download_button(
            "Download Audit Trail (CSV)",
            data=audit_df.to_csv(index=False),
            file_name=f"audit_trail_{date.today().isoformat()}.csv",
            mime="text/csv",
        )
    else:
        st.info("No audit entries yet. Run the agent to populate the trail.")

    if config.AUDIT_LOG_PATH.exists():
        with st.expander("View Raw JSON Audit Log"):
            with open(config.AUDIT_LOG_PATH) as f:
                st.json(json.load(f))


with tab5:
    st.markdown("""
    ### About This Agent
    
    **Finance Credit Follow-Up Email Agent** is an AI-powered autonomous system 
    that generates and dispatches personalized follow-up emails for overdue 
    credit/invoice payments.
    
    #### Architecture
    - **Framework:** LangGraph (Multi-Agent Supervisor Pattern)
    - **LLM:** Google Gemini 2.5 Flash
    - **Data:** CSV/SQLite with Pydantic validation
    - **Security:** PII masking, prompt injection defense, SHA-256 audit
    
    #### Tone Escalation Matrix
    | Stage | Trigger | Tone | CTA |
    |-------|---------|------|-----|
    | 1st | 1-7 days | Warm & Friendly | Pay now link |
    | 2nd | 8-14 days | Polite but Firm | Confirm date |
    | 3rd | 15-21 days | Formal & Serious | 48hr deadline |
    | 4th | 22-30 days | Stern & Urgent | Pay or call |
    | 5th | 30+ days | Legal Flag | Human review |
    
    #### Security Features
    - PII masking before cloud LLM calls
    - Prompt injection sanitization
    - Pydantic structured output validation
    - SHA-256 tamper-evident audit trail
    - API keys via .env (never hardcoded)
    - Dry-run mode by default
    """)
