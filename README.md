<div align="center">

<img src="assets/readme/hero.svg" alt="Finance Credit Follow-Up Email Agent — Overdue AR, Recovered Smartly" width="100%"/>

<br/>

<img src="https://img.shields.io/badge/PYTHON_3.11+-f96835?style=flat-square&logo=python&logoColor=171914" alt="Python"/>
<img src="https://img.shields.io/badge/LANGGRAPH_0.2+-23271f?style=flat-square&logo=langchain&logoColor=f96835" alt="LangGraph"/>
<img src="https://img.shields.io/badge/GEMINI_2.5_FLASH-23271f?style=flat-square&logo=googlegemini&logoColor=ff956f" alt="Gemini 2.5 Flash"/>
<img src="https://img.shields.io/badge/STREAMLIT-23271f?style=flat-square&logo=streamlit&logoColor=f96835" alt="Streamlit"/>
<img src="https://img.shields.io/badge/PYDANTIC_V2-23271f?style=flat-square&logo=pydantic&logoColor=9fbf7f" alt="Pydantic V2"/>
<img src="https://img.shields.io/badge/SQLITE_WAL-23271f?style=flat-square&logo=sqlite&logoColor=d9cfb4" alt="SQLite WAL"/>
<img src="https://img.shields.io/badge/DRY--RUN_SAFE-9fbf7f?style=flat-square&logoColor=171914" alt="Dry-Run Safe"/>

<br/><br/>

<img src="assets/readme/stats.svg" alt="System Guarantees and DSO Impact" width="100%"/>

</div>

<br/>

<img src="assets/readme/divider.svg" width="100%" height="2" alt=""/>

## ● Table of Contents

- [Problem Statement & Solution](#problem-statement--solution)
- [Multi-Agent Architecture (LangGraph)](#multi-agent-architecture)
- [5-Stage Tone Escalation Matrix](#5-stage-tone-escalation-matrix)
- [DSO Optimization & Financial Analytics](#dso-optimization--financial-analytics)
- [Sample AR Exposure & Compliance Gauge](#sample-ar-exposure--compliance-gauge)
- [Enterprise Security & Compliance Guardrails](#enterprise-security--compliance-guardrails)
- [Finshala-Themed Finance Command Center](#finance-command-center-ui)
- [Project Structure](#project-structure)
- [Running Locally & CLI Usage](#running-locally--cli-usage)
- [Database Schema & Audit Trail](#database-schema--audit-trail)
- [Verification & Sample Outputs](#verification--sample-outputs)
- [Documentation Index](#documentation-index)

<img src="assets/readme/divider.svg" width="100%" height="2" alt=""/>

<a id="problem-statement--solution"></a>
## ● Problem Statement & Solution

Corporate finance and accounts receivable (AR) teams spend significant manual hours chasing overdue invoices across inconsistent email threads. A 3-day overdue invoice needs a courteous oversight nudge, whereas a 25-day overdue balance requires a legally precise final notice.

| Manual AR Bottleneck | Autonomous Agent Solution |
|---|---|
| Inconsistent tone across team members | Deterministic **5-Stage Tone Escalation Matrix** (`models/escalation.py`) |
| Delayed follow-ups increase working-capital lockup | Autonomous **LangGraph Supervisor** processes entire overdue queues end-to-end |
| Generic templates with broken placeholders | **Pydantic V2 (`EmailOutput`)** + `output_validator.py` reject placeholders and low-confidence drafts |
| Sensitive PII exposed to cloud LLMs | Local **Regex PII Masker** + **10+ prompt-injection filters** + `<invoice_data>` XML delimiters |
| Zero tamper-evident communication trail | Immutable **SHA-256 email body hash** stored in **SQLite WAL** + JSON audit log |
| Risk of accidental real email dispatch during demos | **`DRY_RUN_MODE=true` by default** — requires explicit `--live` flag or UI toggle to send via SMTP |

<img src="assets/readme/divider.svg" width="100%" height="2" alt=""/>

<a id="multi-agent-architecture"></a>
## ● Multi-Agent Architecture

<div align="center">

<img src="assets/readme/pipeline.svg" alt="LangGraph 5-Agent Supervisor Architecture" width="100%"/>

</div>

<br/>

Built on **LangGraph (`StateGraph(WorkflowState)`)** with conditional routing, automatic compliance retry loops (`MAX_RETRIES = 3`), and a sequential fallback runner if LangGraph is unavailable (`agents/supervisor.py`).

```mermaid
flowchart LR
    START(["START"]) --> INGEST["01 · Data Ingestion<br/>agents/data_ingestion.py"]
    INGEST -->|"days <= 30"| SEC["02 · Security & PII<br/>agents/security_agent.py"]
    INGEST -->|"30+ days (Stage 5)"| DISP["05 · Dispatch & Legal Flag<br/>agents/supervisor.py"]
    SEC --> GEN["03 · Email Generator<br/>Gemini 2.5 Flash"]
    GEN --> COMP["04 · Compliance Gate<br/>agents/compliance.py"]
    COMP -->|"Failed & retry < 3"| GEN
    COMP -->|"Approved or max retries"| DISP
    DISP --> END(["SQLite WAL + SHA-256 Audit"])

    style START fill:#23271f,stroke:#9fbf7f,color:#f3f1e8
    style INGEST fill:#23271f,stroke:#f96835,color:#f3f1e8
    style SEC fill:#23271f,stroke:#d9cfb4,color:#f3f1e8
    style GEN fill:#23271f,stroke:#ff956f,color:#f3f1e8
    style COMP fill:#23271f,stroke:#f96835,color:#f3f1e8
    style DISP fill:#23271f,stroke:#ff5c4d,color:#f3f1e8
    style END fill:#181b17,stroke:#9fbf7f,color:#f3f1e8
```

### Agent Node Responsibilities

| Node | Module | What It Executes |
|---|---|---|
| **01 · Data Ingestion** | `agents/data_ingestion.py` | Computes `days_overdue`, maps to Stage `1–5`, formats currency (`INR`), and flags `30+` day accounts for human legal review (`flagged_for_legal = True`). |
| **02 · Security Agent** | `agents/security_agent.py` | Runs `validate_invoice_fields()`, sanitizes client fields & notes against injection patterns, masks PII for logs, and wraps payload inside `<invoice_data>` XML tags. |
| **03 · Generator Agent** | `agents/generator.py` | Loads stage-specific system prompt (`prompts/templates.py`), invokes **Gemini 2.5 Flash** (`temperature=0.4`), strips code fences, and parses strict JSON into `EmailOutput`. |
| **04 · Compliance Agent** | `agents/compliance.py` | Verifies tone match, `confidence_score >= 0.7`, presence of `invoice_no`, `amount`, `client_name`, subject/body length, and zero placeholders; routes retries back to Generator. |
| **05 · Dispatch Node** | `agents/supervisor.py` | Skips email on Stage 5 (`[NO EMAIL -- FLAGGED FOR LEGAL REVIEW]`), runs `DryRunSender` or `SMTPSender`, computes SHA-256 hash of body text, and persists `AuditEntry` to SQLite + JSON. |

<img src="assets/readme/divider.svg" width="100%" height="2" alt=""/>

<a id="5-stage-tone-escalation-matrix"></a>
## ● 5-Stage Tone Escalation Matrix

<div align="center">

<img src="assets/readme/escalation.svg" alt="5-Stage Tone Escalation Matrix" width="100%"/>

</div>

<br/>

Defined in `models/escalation.py` (`TONE_CONFIGS`), every overdue account is deterministically mapped to one of five escalation stages:

| Stage | Days Overdue | Mandated Tone | Salutation Style | Response Deadline | Automated Email | Legal Mentions |
|---|---|---|---|---|---|---|
| **Stage 1** | `1 – 7 days` | **Warm & Friendly** | `casual` | None | Yes (with payment link) | No |
| **Stage 2** | `8 – 14 days` | **Polite but Firm** | `semi-formal` | Confirm payment date | Yes | No |
| **Stage 3** | `15 – 21 days` | **Formal & Serious** | `formal` | `48 hours` | Yes (credit-terms notice) | No |
| **Stage 4** | `22 – 30 days` | **Stern & Urgent (Final)** | `stern` | `24 hours` | Yes (zero mitigating language) | Yes |
| **Stage 5** | `30+ days` | **Flag for Legal** | `none` | Human Finance Review | **Blocked (`should_send_email=False`)** | Escalated |

<img src="assets/readme/divider.svg" width="100%" height="2" alt=""/>

<a id="dso-optimization--financial-analytics"></a>
## ● DSO Optimization & Financial Analytics

<div align="center">

<img src="assets/readme/dso_analytics.svg" alt="DSO Trajectory and Industry Benchmarks" width="100%"/>

</div>

<br/>

`services/dso_calculator.py` implements industry-standard Days Sales Outstanding (DSO) and working-capital analytics:

- **Balance Sheet DSO:** `DSO = (Accounts Receivable / Total Credit Sales) × Period Days`
- **Countback Method (`calculate_dso_countback`):** Walks monthly sales backward from total AR for seasonal accuracy.
- **Capital Unlocked (`calculate_capital_unlocked`):** `Capital Freed = (Old DSO - New DSO) × (Annual Credit Sales / 365)`
- **Industry Benchmarks (`get_dso_benchmark`):**

| Industry | Excellent | Good | Average | Poor |
|---|---|---|---|---|
| **Manufacturing** | `30 days` | `45 days` | `60 days` | `90 days` |
| **Services** | `25 days` | `40 days` | `55 days` | `75 days` |
| **Retail** | `15 days` | `25 days` | `35 days` | `50 days` |
| **Technology** | `35 days` | `50 days` | `65 days` | `85 days` |

<img src="assets/readme/divider.svg" width="100%" height="2" alt=""/>

<a id="sample-ar-exposure--compliance-gauge"></a>
## ● Sample AR Exposure & Compliance Gauge

<div align="center">

<img src="assets/readme/ar_breakdown.svg" alt="Sample AR Ledger Exposure and Compliance Score Gauge" width="100%"/>

</div>

<br/>

Using `data/sample_invoices.csv` (**17 sample invoices** totaling **INR 2,321,500** across B2B Indian enterprises), the pipeline classifies exposure across all 5 escalation tiers and enforces Pydantic schema & confidence checks before dispatch.

<img src="assets/readme/divider.svg" width="100%" height="2" alt=""/>

<a id="enterprise-security--compliance-guardrails"></a>
## ● Enterprise Security & Compliance Guardrails

<div align="center">

<img src="assets/readme/security.svg" alt="6-Layer Security and Compliance Guardrails" width="100%"/>

</div>

<br/>

Every external input and LLM output passes through deterministic security boundaries before reaching Gemini 2.5 Flash or SMTP:

- **Prompt Injection Defense (`security/input_sanitizer.py`):** Strips 10+ regex attack signatures (`ignore previous instructions`, `system:`, `<system>`, `override rules`, `act as`, etc.) and isolates untrusted records inside `<invoice_data>...</invoice_data>` XML delimiters.
- **Reversible PII Masking (`security/pii_masker.py`):** Detects `EMAIL`, `PHONE` (`+91` / 10-digit), `PAN`, `AADHAAR`, and `BANK_ACC` (`9–18` digits), supports reversible tokenization (`<EMAIL_1>`) and permanent one-way log redaction (`mask_for_logging`).
- **Hallucination & Output Guard (`models/schemas.py` & `security/output_validator.py`):**
  - Rejects unfilled template markers (`{client_name}`, `{invoice_no}`, `{amount}`, `[INSERT`, `{{`).
  - Verifies exact stage-to-tone alignment, `confidence_score >= 0.7`, invoice ID in both subject & body, formatted amount in body, client name presence, and valid length bounds (`10 <= len(subject) <= 200`, `len(body) >= 50`).
- **Secrets & Safety:** All credentials load via `python-dotenv` (`.env` excluded by `.gitignore`), validated by `config.validate_config()`, with `DRY_RUN_MODE=true` enforced by default.

<img src="assets/readme/divider.svg" width="100%" height="2" alt=""/>

<a id="finance-command-center-ui"></a>
## ● Finshala-Themed Finance Command Center

The Streamlit dashboard (`app.py` + `.streamlit/config.toml`) uses the **Finshala dark editorial design system** (`#181b17` olive-black canvas, `#23271f` panels, `#f96835` coral-orange accent, `#44483d` 1px sharp rules, `0px` square geometry, animated grid header, scrolling capability ticker, and `Barlow Condensed` / `IBM Plex Sans` / `IBM Plex Mono` typography) across **5 live tabs**:

1. **Invoice Queue:** Filterable global AR ledger with inline `Days Overdue` progress bars and instant Stage 5 legal alert banners.
2. **Analytics:** Interactive Plotly escalation bar chart, stage-wise AR exposure pie chart, 12-week DSO reduction trend vs Good benchmark (`45 days`), and `Capital Unlocked` readout.
3. **Email Preview:** Metadata inspector (Stage, Tone, Confidence Score, SHA-256 digest prefix), email subject preview, and dedicated Stage 5 Legal Review expanders.
4. **Audit Trail:** Complete timestamped SQLite trail with confidence meters, CSV export button, and raw JSON audit log viewer.
5. **About:** Architecture overview, Tone Escalation Matrix, and Security Guarantees reference.

<img src="assets/readme/divider.svg" width="100%" height="2" alt=""/>

<a id="project-structure"></a>
## ● Project Structure

```text
Finance-Credit-Follow-Up-Email-Agent/
├── .streamlit/
│   └── config.toml                 # Finshala dark theme config (#181b17 / #f96835)
├── assets/readme/                  # Animated Finshala-styled README SVGs & charts
├── agents/
│   ├── supervisor.py               # LangGraph StateGraph + sequential fallback + dispatch
│   ├── data_ingestion.py           # Overdue calculation, currency format, Stage 1-5 routing
│   ├── security_agent.py           # Validation, injection sanitization, PII masking, XML tags
│   ├── generator.py                # Gemini 2.5 Flash draft generation + EmailOutput parsing
│   ├── compliance.py               # Tone, personalization, confidence gate + retry loop
│   └── state.py                    # TypedDict WorkflowState definition
├── models/
│   ├── schemas.py                  # InvoiceRecord, EmailOutput, AuditEntry, SendStatus
│   └── escalation.py               # ToneConfig & 5-Stage Escalation Matrix
├── prompts/
│   └── templates.py                # Stage-specific system prompts & XML user prompts
├── security/
│   ├── input_sanitizer.py          # 10+ regex injection filters & XML wrapper
│   ├── pii_masker.py               # Reversible & log-safe PII redaction
│   └── output_validator.py         # Post-LLM business rule validator
├── services/
│   ├── database.py                 # SQLite WAL manager (invoices + audit_trail tables)
│   ├── dso_calculator.py           # Balance Sheet, Countback DSO & Capital Unlocked math
│   └── email_sender.py             # DryRunSender (default) & SMTPSender (STARTTLS)
├── data/
│   └── sample_invoices.csv         # 17 realistic B2B overdue invoice records (INR 2,321,500)
├── docs/
│   ├── PROMPT_ITERATIONS.md        # Prompt engineering evolution log
│   ├── SECURITY_MITIGATIONS.md     # 6 threat vectors & defenses
│   └── TECHNICAL_DECISIONS.md      # Stack & architecture rationale
├── app.py                          # Finshala-themed Streamlit Finance Command Center
├── main.py                         # CLI entry point (--csv, --live, --dashboard)
├── config.py                       # Typed .env settings & startup validator
├── generate_sample.py              # Sample output markdown generator
├── test_verify.py                  # Quick verification suite
├── SAMPLE_OUTPUTS.md               # Stage 1-5 sample generated emails & hashes
└── PROJECT_DETAILED_OVERVIEW.txt   # Complete multi-page architecture manual
```

<img src="assets/readme/divider.svg" width="100%" height="2" alt=""/>

<a id="running-locally--cli-usage"></a>
## ● Running Locally & CLI Usage

<div align="center">

<img src="assets/readme/terminal.svg" alt="Finance Credit Follow-Up CLI Terminal" width="100%"/>

</div>

<br/>

### 1. Installation & Environment Setup

```bash
git clone https://github.com/2bhavyasodhi7/Finance-Credit-Follow-Up-Email-Agent.git
cd Finance-Credit-Follow-Up-Email-Agent

python -m venv venv
venv\Scripts\activate          # Windows (or `source venv/bin/activate` on macOS/Linux)

pip install -r requirements.txt
```

Create a `.env` file from `.env.example`:

```ini
GOOGLE_API_KEY=your_google_ai_studio_api_key_here
DRY_RUN_MODE=true
CONFIDENCE_THRESHOLD=0.7
MAX_RETRIES=3

# Optional for live email dispatch (--live)
SMTP_HOST=smtp.gmail.com
SMTP_PORT=587
SMTP_USERNAME=your_email@gmail.com
SMTP_PASSWORD=your_app_password_here
SENDER_EMAIL=finance@company.com
SENDER_NAME=Finance Team
```

### 2. CLI & Dashboard Commands

```bash
python main.py                        # Run multi-agent pipeline on sample_invoices.csv (Dry-Run)
python main.py --csv custom.csv       # Run pipeline on a custom invoice CSV file
python main.py --live                 # Disable dry-run and send real emails via SMTP
python main.py --dashboard            # Launch Streamlit Finance Command Center
streamlit run app.py                  # Launch Streamlit directly
```

<img src="assets/readme/divider.svg" width="100%" height="2" alt=""/>

<a id="database-schema--audit-trail"></a>
## ● Database Schema & Audit Trail

`services/database.py` manages a WAL-mode SQLite ledger (`data/credit_records.db`) plus a mirrored JSON log (`logs/email_audit.json`):

- **`invoices` table:** Primary key `invoice_no`, `client_name`, `contact_person`, `client_email`, `amount`, `currency`, `due_date`, `follow_up_count`, `payment_link`, `phone`, `notes`, `status`, timestamps.
- **`audit_trail` table:** UUID `log_id`, `timestamp`, `invoice_number` (FK -> `invoices`), `days_overdue_at_send`, `escalation_stage` (`1..5`), `tone_applied`, `email_subject`, **`email_body_hash` (SHA-256)**, `send_status` (`Sent | Failed | Dry-Run | Flagged`), `llm_confidence_score`, `error_message` — indexed on invoice, timestamp, and status.

<img src="assets/readme/divider.svg" width="100%" height="2" alt=""/>

<a id="verification--sample-outputs"></a>
## ● Verification & Sample Outputs

```bash
python test_verify.py         # Verifies imports, CSV ingestion, escalation mapping & DB stats
python generate_sample.py     # Generates sample escalation outputs
```

See [SAMPLE_OUTPUTS.md](SAMPLE_OUTPUTS.md) for complete Stage 1–5 sample generated subjects, email bodies, AI confidence scores (`0.94`–`0.98`), and SHA-256 audit hashes.

<img src="assets/readme/divider.svg" width="100%" height="2" alt=""/>

<a id="documentation-index"></a>
## ● Documentation Index

- [TECHNICAL_DECISIONS.md](docs/TECHNICAL_DECISIONS.md) — Gemini 2.5 Flash, LangGraph Supervisor, SQLite WAL & Streamlit rationale
- [SECURITY_MITIGATIONS.md](docs/SECURITY_MITIGATIONS.md) — Threat vectors, regex patterns, XML isolation & DNS recommendations
- [PROMPT_ITERATIONS.md](docs/PROMPT_ITERATIONS.md) — Prompt engineering iterations and constraint tuning
- [SAMPLE_OUTPUTS.md](SAMPLE_OUTPUTS.md) — Representative Stage 1–5 outputs & SHA-256 records
- [PROJECT_DETAILED_OVERVIEW.txt](PROJECT_DETAILED_OVERVIEW.txt) — Complete end-to-end project documentation

<br/>

<div align="center">

<img src="assets/readme/footer.svg" alt="Finance Credit Follow-Up Email Agent" width="100%"/>

</div>
