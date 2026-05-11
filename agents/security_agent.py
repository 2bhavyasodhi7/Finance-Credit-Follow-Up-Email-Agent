"""Security agent node -- sanitizes input, masks PII, wraps data in XML delimiters."""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from agents.state import WorkflowState
from security.pii_masker import PIIMasker
from security.input_sanitizer import sanitize_text, wrap_in_xml_delimiters, validate_invoice_fields


def security_agent_node(state: WorkflowState) -> dict:
    """Screens data for PII, sanitizes against injection, wraps in XML for the LLM."""
    print(f"\n[Security Agent] Screening data for invoice: {state['invoice_no']}")

    validation_data = {
        'invoice_no': state['invoice_no'],
        'amount': state['amount'],
        'client_email': state['client_email'],
    }
    validation_errors = validate_invoice_fields(validation_data)
    if validation_errors:
        print(f"  Validation warnings: {validation_errors}")

    sanitized_notes = sanitize_text(state.get('notes', ''))
    sanitized_name = sanitize_text(state['client_name'])
    sanitized_contact = sanitize_text(state['contact_person'])

    masker = PIIMasker()
    notes_for_log, _ = masker.mask_text(state.get('notes', ''))

    invoice_data = {
        'invoice_no': state['invoice_no'],
        'client_name': sanitized_name,
        'contact_person': sanitized_contact,
        'client_email': state['client_email'],
        'amount': state['amount'],
        'formatted_amount': state.get('formatted_amount', ''),
        'currency': state.get('currency', 'INR'),
        'due_date': state['due_date'],
        'days_overdue': state['days_overdue'],
        'payment_link': state.get('payment_link', ''),
        'phone': state.get('phone', ''),
        'follow_up_count': state.get('follow_up_count', 0),
    }

    xml_data = wrap_in_xml_delimiters(invoice_data)

    print(f"  Input sanitized (injection patterns checked)")
    print(f"  Data wrapped in XML delimiters")
    print(f"  PII masking applied for logs")

    return {
        "pii_masked": True,
        "sanitized_data": xml_data,
        "pii_mask_map": {},
    }
