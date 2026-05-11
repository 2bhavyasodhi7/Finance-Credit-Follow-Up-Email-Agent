"""Compliance node -- validates generated email against business rules and tone matrix."""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import config
from agents.state import WorkflowState
from models.schemas import EscalationStage, EmailOutput
from security.output_validator import validate_email_output


def compliance_node(state: WorkflowState) -> dict:
    """Validates email tone, personalization, and confidence before dispatch."""
    print(f"\n[Compliance Agent] Reviewing email for {state['invoice_no']}")

    if state.get('error_message'):
        print(f"  Generation error detected: {state['error_message']}")
        retry = state.get('retry_count', 0) + 1
        if retry >= config.MAX_RETRIES:
            print(f"  Max retries ({config.MAX_RETRIES}) reached. Flagging for human review.")
            return {
                "compliance_approved": False,
                "compliance_errors": [f"Generation failed after {retry} retries: {state['error_message']}"],
                "retry_count": retry,
                "requires_human_review": True,
            }
        print(f"  Routing back to generator (retry {retry}/{config.MAX_RETRIES})")
        return {
            "compliance_approved": False,
            "compliance_errors": [state['error_message']],
            "retry_count": retry,
        }

    try:
        email = EmailOutput(
            subject_line=state.get('email_subject', ''),
            body_text=state.get('email_body', ''),
            tone_used=state.get('tone_used', ''),
            confidence_score=state.get('confidence_score', 0.0),
            requires_human_review=state.get('requires_human_review', False),
        )
    except Exception as e:
        print(f"  Pydantic validation failed: {e}")
        retry = state.get('retry_count', 0) + 1
        return {
            "compliance_approved": False,
            "compliance_errors": [f"Schema validation error: {str(e)}"],
            "retry_count": retry,
        }

    expected_stage = EscalationStage(state['escalation_stage'])
    is_valid, errors = validate_email_output(
        email=email,
        expected_stage=expected_stage,
        invoice_no=state['invoice_no'],
        amount=state['amount'],
        client_name=state['contact_person'],
    )

    if is_valid:
        print(f"  Compliance check PASSED")
        print(f"  Tone verified: {email.tone_used}")
        print(f"  All personalization fields present")
        print(f"  Confidence score: {email.confidence_score:.2f}")
        return {
            "compliance_approved": True,
            "compliance_errors": [],
        }
    else:
        print(f"  Compliance check FAILED:")
        for err in errors:
            print(f"    - {err}")

        retry = state.get('retry_count', 0) + 1
        if retry >= config.MAX_RETRIES:
            print(f"  Max retries reached. Approving with warnings logged.")
            return {
                "compliance_approved": True,
                "compliance_errors": errors,
                "retry_count": retry,
            }

        print(f"  Routing back to generator (retry {retry}/{config.MAX_RETRIES})")
        return {
            "compliance_approved": False,
            "compliance_errors": errors,
            "retry_count": retry,
        }
