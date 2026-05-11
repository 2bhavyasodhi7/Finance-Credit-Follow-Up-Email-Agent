"""Pydantic schemas for invoice records, email outputs, and audit trail."""

from __future__ import annotations
from datetime import date, datetime
from enum import Enum
from typing import Optional, Literal
from pydantic import BaseModel, Field, field_validator, computed_field
import uuid


class EscalationStage(str, Enum):
    WARM_FRIENDLY = "Warm & Friendly"
    POLITE_FIRM = "Polite but Firm"
    FORMAL_SERIOUS = "Formal & Serious"
    STERN_URGENT = "Stern & Urgent"
    LEGAL_FLAG = "Flag for Legal"


class SendStatus(str, Enum):
    SENT = "Sent"
    FAILED = "Failed"
    DRY_RUN = "Dry-Run"
    FLAGGED = "Flagged"


class InvoiceRecord(BaseModel):
    """Single pending invoice record with auto-calculated overdue info."""
    invoice_no: str = Field(description="Unique invoice identifier, e.g. INV-2024-001")
    client_name: str = Field(description="Registered business name of the client")
    contact_person: str = Field(description="Name of the contact person at the client")
    client_email: str = Field(description="Email address for follow-up communication")
    amount: float = Field(gt=0, description="Outstanding amount due")
    currency: str = Field(default="INR", description="Currency code")
    due_date: date = Field(description="Original payment due date")
    follow_up_count: int = Field(ge=0, default=0, description="Number of follow-ups already sent")
    payment_link: str = Field(default="", description="Dynamic payment URL")
    phone: str = Field(default="", description="Contact phone number")
    notes: str = Field(default="", description="Additional notes about the client/invoice")

    @computed_field
    @property
    def days_overdue(self) -> int:
        delta = (date.today() - self.due_date).days
        return max(0, delta)

    @computed_field
    @property
    def escalation_stage(self) -> EscalationStage:
        d = self.days_overdue
        if d <= 0:
            return EscalationStage.WARM_FRIENDLY
        elif d <= 7:
            return EscalationStage.WARM_FRIENDLY
        elif d <= 14:
            return EscalationStage.POLITE_FIRM
        elif d <= 21:
            return EscalationStage.FORMAL_SERIOUS
        elif d <= 30:
            return EscalationStage.STERN_URGENT
        else:
            return EscalationStage.LEGAL_FLAG

    @computed_field
    @property
    def stage_number(self) -> int:
        stage_map = {
            EscalationStage.WARM_FRIENDLY: 1,
            EscalationStage.POLITE_FIRM: 2,
            EscalationStage.FORMAL_SERIOUS: 3,
            EscalationStage.STERN_URGENT: 4,
            EscalationStage.LEGAL_FLAG: 5,
        }
        return stage_map[self.escalation_stage]

    @property
    def formatted_amount(self) -> str:
        symbol = "INR " if self.currency == "INR" else self.currency
        return f"{symbol}{self.amount:,.2f}"


class EmailOutput(BaseModel):
    """Structured output that the LLM must return for every generated email."""
    subject_line: str = Field(
        description="The email subject line, must include invoice number and amount"
    )
    body_text: str = Field(
        description="The complete email body with all personalization fields populated"
    )
    tone_used: Literal[
        "Warm & Friendly",
        "Polite but Firm",
        "Formal & Serious",
        "Stern & Urgent"
    ] = Field(description="The tone applied -- MUST match the mandated escalation stage")
    confidence_score: float = Field(
        ge=0.0, le=1.0,
        description="Model's self-assessed confidence in tone alignment (0.0 to 1.0)"
    )
    requires_human_review: bool = Field(
        default=False,
        description="Flag if the model detects complex legal/compliance constraints"
    )

    @field_validator("subject_line")
    @classmethod
    def subject_not_empty(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("Subject line cannot be empty")
        return v.strip()

    @field_validator("body_text")
    @classmethod
    def body_not_generic(cls, v: str) -> str:
        """Reject emails with unfilled placeholders."""
        placeholder_markers = ["{client_name}", "{invoice_no}", "{amount}", "[INSERT", "{{"]
        for marker in placeholder_markers:
            if marker.lower() in v.lower():
                raise ValueError(f"Email body contains unfilled placeholder: {marker}")
        return v


class AuditEntry(BaseModel):
    """Immutable audit record -- logged to SQLite with SHA-256 hash for tamper evidence."""
    log_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    invoice_number: str
    client_name: str
    client_email: str
    days_overdue_at_send: int
    escalation_stage: int = Field(ge=1, le=5)
    tone_applied: str
    email_subject: str = Field(default="")
    email_body_hash: str = Field(default="", description="SHA-256 hash of email body")
    send_status: SendStatus
    llm_confidence_score: float = Field(default=0.0, ge=0.0, le=1.0)
    error_message: str = Field(default="")


class WorkflowContext(BaseModel):
    """State that flows through the LangGraph workflow for a single invoice."""
    invoice: InvoiceRecord
    pii_masked: bool = False
    sanitized_data: dict = Field(default_factory=dict)
    draft_email: Optional[EmailOutput] = None
    compliance_approved: bool = False
    retry_count: int = 0
    send_status: SendStatus = SendStatus.DRY_RUN
    error_message: str = ""
    flagged_for_legal: bool = False
