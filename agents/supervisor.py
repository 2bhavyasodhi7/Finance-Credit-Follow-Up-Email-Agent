"""Supervisor -- builds and runs the LangGraph multi-agent pipeline."""

import sys
import hashlib
from pathlib import Path
from datetime import datetime, date

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import config
from agents.state import WorkflowState
from agents.data_ingestion import data_ingestion_node
from agents.security_agent import security_agent_node
from agents.generator import generator_node
from agents.compliance import compliance_node
from models.schemas import EscalationStage, AuditEntry, SendStatus
from services.database import DatabaseManager
from services.email_sender import get_email_sender

try:
    from langgraph.graph import StateGraph, END
    LANGGRAPH_AVAILABLE = True
except ImportError:
    LANGGRAPH_AVAILABLE = False


def dispatch_node(state: WorkflowState) -> dict:
    """Sends or simulates the email, then logs to audit trail."""
    print(f"\n[Dispatch Agent] Processing {state['invoice_no']}")

    if state.get('flagged_for_legal'):
        print(f"  Flagged for legal -- skipping email dispatch")
        db = DatabaseManager()
        db.flag_for_review(state['invoice_no'])

        audit = AuditEntry(
            invoice_number=state['invoice_no'],
            client_name=state['client_name'],
            client_email=state['client_email'],
            days_overdue_at_send=state['days_overdue'],
            escalation_stage=5,
            tone_applied="Flag for Legal",
            email_subject="[NO EMAIL -- FLAGGED FOR LEGAL REVIEW]",
            email_body_hash="",
            send_status=SendStatus.FLAGGED,
            llm_confidence_score=0.0,
            error_message="30+ days overdue -- assigned to finance manager for review",
        )
        db.log_email(audit)

        return {
            "send_status": SendStatus.FLAGGED.value,
            "send_message": "Flagged for legal review -- no email sent",
            "email_body_hash": "",
            "processing_complete": True,
        }

    sender = get_email_sender()
    success, message = sender.send(
        to_email=state['client_email'],
        subject=state['email_subject'],
        body=state['email_body'],
    )

    status = SendStatus.DRY_RUN if config.DRY_RUN_MODE else (
        SendStatus.SENT if success else SendStatus.FAILED
    )

    body_hash = hashlib.sha256(
        state.get('email_body', '').encode('utf-8')
    ).hexdigest()

    db = DatabaseManager()
    stage_num = state.get('stage_number', 1)

    audit = AuditEntry(
        invoice_number=state['invoice_no'],
        client_name=state['client_name'],
        client_email=state['client_email'],
        days_overdue_at_send=state['days_overdue'],
        escalation_stage=stage_num,
        tone_applied=state.get('tone_used', ''),
        email_subject=state.get('email_subject', ''),
        email_body_hash=body_hash,
        send_status=status,
        llm_confidence_score=state.get('confidence_score', 0.0),
        error_message="" if success else message,
    )
    db.log_email(audit)

    print(f"  {'OK' if success else 'FAIL'} Status: {status.value}")
    print(f"  Body Hash: {body_hash[:16]}...")
    print(f"  Audit trail entry created: {audit.log_id}")

    return {
        "send_status": status.value,
        "send_message": message,
        "email_body_hash": body_hash,
        "processing_complete": True,
    }


def should_route_to_legal(state: WorkflowState) -> str:
    """Route to dispatch (flag) if 30+ days overdue, otherwise continue."""
    if state.get('flagged_for_legal'):
        return "dispatch"
    return "security"


def should_retry_generation(state: WorkflowState) -> str:
    """Retry generation if compliance failed, otherwise dispatch."""
    if state.get('compliance_approved'):
        return "dispatch"
    if state.get('retry_count', 0) >= config.MAX_RETRIES:
        return "dispatch"
    return "generator"


def build_graph():
    """Build the LangGraph with all nodes and conditional edges."""
    if not LANGGRAPH_AVAILABLE:
        return None

    graph = StateGraph(WorkflowState)

    graph.add_node("ingest", data_ingestion_node)
    graph.add_node("security", security_agent_node)
    graph.add_node("generator", generator_node)
    graph.add_node("compliance", compliance_node)
    graph.add_node("dispatch", dispatch_node)

    graph.set_entry_point("ingest")

    graph.add_conditional_edges("ingest", should_route_to_legal, {
        "security": "security",
        "dispatch": "dispatch",
    })
    graph.add_edge("security", "generator")
    graph.add_edge("generator", "compliance")
    graph.add_conditional_edges("compliance", should_retry_generation, {
        "generator": "generator",
        "dispatch": "dispatch",
    })
    graph.add_edge("dispatch", END)

    return graph.compile()


def run_pipeline_for_invoice(invoice_data: dict) -> dict:
    """Run the full pipeline for a single invoice. Falls back to sequential if LangGraph unavailable."""
    initial_state: WorkflowState = {
        "invoice_no": invoice_data['invoice_no'],
        "client_name": invoice_data['client_name'],
        "contact_person": invoice_data['contact_person'],
        "client_email": invoice_data['client_email'],
        "amount": invoice_data['amount'],
        "currency": invoice_data.get('currency', 'INR'),
        "due_date": str(invoice_data['due_date']),
        "days_overdue": 0,
        "follow_up_count": invoice_data.get('follow_up_count', 0),
        "payment_link": invoice_data.get('payment_link', ''),
        "phone": invoice_data.get('phone', ''),
        "notes": invoice_data.get('notes', ''),
        "formatted_amount": "",
        "escalation_stage": "",
        "stage_number": 0,
        "pii_masked": False,
        "sanitized_data": "",
        "pii_mask_map": {},
        "email_subject": "",
        "email_body": "",
        "tone_used": "",
        "confidence_score": 0.0,
        "requires_human_review": False,
        "compliance_approved": False,
        "compliance_errors": [],
        "retry_count": 0,
        "send_status": "",
        "send_message": "",
        "email_body_hash": "",
        "flagged_for_legal": False,
        "error_message": "",
        "processing_complete": False,
    }

    compiled_graph = build_graph()

    if compiled_graph:
        print(f"\n{'='*70}")
        print(f"LangGraph Pipeline -- Processing {invoice_data['invoice_no']}")
        print(f"{'='*70}")

        result = compiled_graph.invoke(initial_state)
        return result
    else:
        print(f"\n{'='*70}")
        print(f"Sequential Pipeline (LangGraph not available) -- {invoice_data['invoice_no']}")
        print(f"{'='*70}")

        state = initial_state.copy()

        updates = data_ingestion_node(state)
        state.update(updates)

        if state['flagged_for_legal']:
            updates = dispatch_node(state)
            state.update(updates)
            return state

        updates = security_agent_node(state)
        state.update(updates)

        for attempt in range(config.MAX_RETRIES):
            updates = generator_node(state)
            state.update(updates)

            updates = compliance_node(state)
            state.update(updates)

            if state['compliance_approved']:
                break

        updates = dispatch_node(state)
        state.update(updates)

        return state


def run_agent(csv_path=None):
    """Main entry point -- processes all overdue invoices through the pipeline."""
    print("\n" + "=" * 70)
    print("  FINANCE CREDIT FOLLOW-UP EMAIL AGENT")
    print("  " + ("DRY-RUN MODE" if config.DRY_RUN_MODE else "WARNING: LIVE MODE"))
    print("=" * 70 + "\n")

    issues = config.validate_config()
    if issues:
        print("Configuration Issues:")
        for issue in issues:
            print(f"  - {issue}")
        if any("GOOGLE_API_KEY" in i for i in issues):
            print("\nCannot proceed without GOOGLE_API_KEY. Exiting.")
            return []

    db = DatabaseManager()
    csv = Path(csv_path) if csv_path else config.SAMPLE_CSV_PATH

    if csv.exists():
        count = db.ingest_csv(csv)
        print(f"Ingested {count} records from {csv.name}")

    overdue = db.get_overdue_invoices()
    print(f"Found {len(overdue)} overdue invoices\n")

    if not overdue:
        print("No overdue invoices found. All payments are current!")
        return []

    results = []
    for invoice in overdue:
        invoice_dict = {
            'invoice_no': invoice.invoice_no,
            'client_name': invoice.client_name,
            'contact_person': invoice.contact_person,
            'client_email': invoice.client_email,
            'amount': invoice.amount,
            'currency': invoice.currency,
            'due_date': invoice.due_date,
            'follow_up_count': invoice.follow_up_count,
            'payment_link': invoice.payment_link,
            'phone': invoice.phone,
            'notes': invoice.notes,
        }

        result = run_pipeline_for_invoice(invoice_dict)
        results.append(result)

    print(f"\n{'='*70}")
    print("AGENT EXECUTION SUMMARY")
    print(f"{'='*70}")

    sent = sum(1 for r in results if r.get('send_status') in ['Sent', 'Dry-Run'])
    flagged = sum(1 for r in results if r.get('send_status') == 'Flagged')
    failed = sum(1 for r in results if r.get('send_status') == 'Failed')

    print(f"  Total Processed: {len(results)}")
    print(f"  Emails Sent/Simulated: {sent}")
    print(f"  Flagged for Legal: {flagged}")
    print(f"  Failed: {failed}")
    print(f"  Audit Trail: {config.DB_PATH}")
    print(f"  JSON Log: {config.AUDIT_LOG_PATH}")
    print(f"{'='*70}\n")

    return results
