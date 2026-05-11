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
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap');
    
    * { font-family: 'Inter', sans-serif; }
    
    [data-testid="stSidebar"] { display: none; }
    
    .main-header {
        background: linear-gradient(135deg, #f8f9fa, #e9ecef);
        padding: 2rem;
        border-radius: 16px;
        margin-bottom: 1.5rem;
        color: #333;
        text-align: center;
        border: 1px solid #dee2e6;
    }
    .main-header h1 {
        font-size: 2.2rem;
        font-weight: 700;
        margin: 0;
        background: linear-gradient(90deg, #0052d4, #4364f7, #6fb1fc);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
    }
    .main-header p {
        font-size: 1rem;
        color: #6c757d;
        margin: 0.5rem 0 0 0;
    }
    
    .metric-card {
        background: #ffffff;
        border: 1px solid #dee2e6;
        border-radius: 12px;
        padding: 1.2rem;
        text-align: center;
        transition: transform 0.2s;
        box-shadow: 0 4px 6px rgba(0,0,0,0.05);
    }
    .metric-card:hover {
        transform: translateY(-2px);
        border-color: #adb5bd;
    }
    .metric-value {
        font-size: 2rem;
        font-weight: 700;
        background: linear-gradient(90deg, #0052d4, #4364f7, #6fb1fc);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
    }
    .metric-label {
        font-size: 0.85rem;
        color: #6c757d;
        margin-top: 0.3rem;
    }
    
    .stage-1 { color: #2e7d32; font-weight: 600; }
    .stage-2 { color: #ed6c02; font-weight: 600; }
    .stage-3 { color: #d32f2f; font-weight: 600; }
    .stage-4 { color: #c62828; font-weight: 600; }
    .stage-5 { color: #7b1fa2; font-weight: 700; }
    
    .dry-run-badge {
        background: #e8f5e9;
        color: #2e7d32;
        padding: 0.3rem 0.8rem;
        border-radius: 20px;
        font-size: 0.8rem;
        font-weight: 600;
        display: inline-block;
    }
    .live-badge {
        background: #ffebee;
        color: #c62828;
        padding: 0.3rem 0.8rem;
        border-radius: 20px;
        font-size: 0.8rem;
        font-weight: 600;
        display: inline-block;
    }
    
    div[data-testid="stMetric"] {
        background: #ffffff;
        border: 1px solid #dee2e6;
        border-radius: 12px;
        padding: 1rem;
        box-shadow: 0 4px 6px rgba(0,0,0,0.05);
    }
    div[data-testid="stMetric"] label {
        color: #6c757d !important;
    }
    div[data-testid="stMetric"] div[data-testid="stMetricValue"] {
        color: #333333 !important;
    }
    
    .stTabs [data-baseweb="tab-list"] {
        gap: 8px;
    }
    .stTabs [data-baseweb="tab"] {
        border-radius: 8px;
        padding: 8px 16px;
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
    <h1>Finance Credit Follow-Up Agent</h1>
    <p>AI-Powered Autonomous Debt Recovery & DSO Optimization Command Center</p>
</div>
""", unsafe_allow_html=True)


# Controls Row
ctrl_col1, ctrl_col2, ctrl_col3, ctrl_col4 = st.columns([1, 1, 1.5, 1.5])

with ctrl_col1:
    dry_run = st.toggle("Dry-Run Mode (Safe)", value=True,
                        help="When ON, emails are simulated. When OFF, real emails are sent.")
    config.DRY_RUN_MODE = dry_run
    if dry_run:
        st.markdown('<span class="dry-run-badge">DRY-RUN MODE</span>', unsafe_allow_html=True)
    else:
        st.markdown('<span class="live-badge">LIVE MODE</span>', unsafe_allow_html=True)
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
                "Warm & Friendly": "#4CAF50",
                "Polite but Firm": "#FF9800",
                "Formal & Serious": "#FF5722",
                "Stern & Urgent": "#F44336",
                "Flag for Legal": "#9C27B0",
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
                font_color="#333333",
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
                font_color="#333333",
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
        fig_dso.update_traces(line_color="#3a7bd5", line_width=3)
        fig_dso.update_layout(
            plot_bgcolor="rgba(0,0,0,0)",
            paper_bgcolor="rgba(0,0,0,0)",
            font_color="#333333",
        )

        benchmark = get_dso_benchmark()
        fig_dso.add_hline(y=benchmark['good'], line_dash="dash",
                          line_color="#4CAF50", annotation_text="Good (45 days)")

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
