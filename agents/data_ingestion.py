"""Data ingestion node -- reads invoices, calculates overdue days, sets escalation stage."""

import sys
from pathlib import Path
from datetime import date
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from agents.state import WorkflowState
from models.schemas import InvoiceRecord, EscalationStage
from models.escalation import get_escalation_stage


def data_ingestion_node(state: WorkflowState) -> dict:
    """Reads invoice data, calculates days overdue, and determines escalation stage."""
    print(f"\n[Data Ingestion Agent] Processing invoice: {state['invoice_no']}")

    due = date.fromisoformat(state['due_date'])
    days_overdue = max(0, (date.today() - due).days)

    stage = get_escalation_stage(days_overdue)
    stage_map = {
        EscalationStage.WARM_FRIENDLY: 1,
        EscalationStage.POLITE_FIRM: 2,
        EscalationStage.FORMAL_SERIOUS: 3,
        EscalationStage.STERN_URGENT: 4,
        EscalationStage.LEGAL_FLAG: 5,
    }
    stage_number = stage_map[stage]

    symbol = "INR " if state.get('currency', 'INR') == 'INR' else state.get('currency', '')
    formatted_amount = f"{symbol}{state['amount']:,.2f}"

    flagged = stage == EscalationStage.LEGAL_FLAG

    print(f"  Due Date: {state['due_date']}")
    print(f"  Days Overdue: {days_overdue}")
    print(f"  Escalation Stage: {stage.value} (Stage {stage_number})")
    if flagged:
        print(f"  FLAGGED FOR LEGAL REVIEW -- No email will be generated")

    return {
        "days_overdue": days_overdue,
        "escalation_stage": stage.value,
        "stage_number": stage_number,
        "formatted_amount": formatted_amount,
        "flagged_for_legal": flagged,
    }
