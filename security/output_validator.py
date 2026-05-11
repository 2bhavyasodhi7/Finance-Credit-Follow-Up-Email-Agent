"""Output validator -- checks LLM-generated emails against business rules."""

from models.schemas import EmailOutput, EscalationStage
from models.escalation import ToneConfig
import config


def validate_email_output(
    email: EmailOutput,
    expected_stage: EscalationStage,
    invoice_no: str,
    amount: float,
    client_name: str,
) -> tuple[bool, list[str]]:
    """Validate generated email -- checks tone, confidence, personalization, and length."""
    errors = []

    # Tone must match the mandated stage
    stage_tone_map = {
        EscalationStage.WARM_FRIENDLY: "Warm & Friendly",
        EscalationStage.POLITE_FIRM: "Polite but Firm",
        EscalationStage.FORMAL_SERIOUS: "Formal & Serious",
        EscalationStage.STERN_URGENT: "Stern & Urgent",
    }
    expected_tone = stage_tone_map.get(expected_stage, "")
    if email.tone_used != expected_tone:
        errors.append(f"Tone mismatch: expected '{expected_tone}', got '{email.tone_used}'")

    if email.confidence_score < config.CONFIDENCE_THRESHOLD:
        errors.append(f"Low confidence: {email.confidence_score:.2f} (threshold: {config.CONFIDENCE_THRESHOLD})")

    if invoice_no.lower() not in email.body_text.lower():
        errors.append(f"Invoice number '{invoice_no}' missing from email body")
    if invoice_no.lower() not in email.subject_line.lower():
        errors.append(f"Invoice number '{invoice_no}' missing from subject line")

    amount_str = f"{amount:,.0f}"
    amount_str_full = f"{amount:,.2f}"
    if (amount_str not in email.body_text and 
        amount_str_full not in email.body_text and
        str(int(amount)) not in email.body_text):
        errors.append(f"Amount '{amount}' not found in email body")

    name_parts = client_name.split()
    name_found = any(part.lower() in email.body_text.lower() for part in name_parts if len(part) > 2)
    if not name_found:
        errors.append(f"Client name '{client_name}' not found in email body")

    if len(email.subject_line) < 10:
        errors.append("Subject line too short (minimum 10 characters)")
    if len(email.subject_line) > 200:
        errors.append("Subject line too long (maximum 200 characters)")

    if len(email.body_text) < 50:
        errors.append("Email body too short (minimum 50 characters)")

    if email.requires_human_review:
        errors.append("LLM flagged this email for human review")

    is_valid = len(errors) == 0
    return is_valid, errors
