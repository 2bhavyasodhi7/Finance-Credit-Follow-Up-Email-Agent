"""Workflow state -- TypedDict that flows through the LangGraph pipeline."""

from typing import TypedDict, Optional, Annotated
from models.schemas import EscalationStage, SendStatus


class WorkflowState(TypedDict):
    # Input
    invoice_no: str
    client_name: str
    contact_person: str
    client_email: str
    amount: float
    currency: str
    due_date: str
    days_overdue: int
    follow_up_count: int
    payment_link: str
    phone: str
    notes: str
    formatted_amount: str

    # Escalation
    escalation_stage: str
    stage_number: int

    # Security
    pii_masked: bool
    sanitized_data: str
    pii_mask_map: dict

    # Generation
    email_subject: str
    email_body: str
    tone_used: str
    confidence_score: float
    requires_human_review: bool

    # Compliance
    compliance_approved: bool
    compliance_errors: list
    retry_count: int

    # Dispatch
    send_status: str
    send_message: str
    email_body_hash: str

    # Flags
    flagged_for_legal: bool
    error_message: str
    processing_complete: bool
