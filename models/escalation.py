"""Tone escalation matrix -- maps days overdue to email tone and behavior."""

from models.schemas import EscalationStage
from dataclasses import dataclass
from typing import Optional


@dataclass
class ToneConfig:
    stage_number: int
    stage_name: str
    escalation_stage: EscalationStage
    tone_description: str
    key_message: str
    cta: str
    salutation_style: str
    days_range: str
    allow_mitigating_language: bool
    mention_legal_escalation: bool
    urgency_level: str
    response_deadline: Optional[str]
    should_send_email: bool


TONE_CONFIGS = {
    EscalationStage.WARM_FRIENDLY: ToneConfig(
        stage_number=1,
        stage_name="1st Follow-Up",
        escalation_stage=EscalationStage.WARM_FRIENDLY,
        tone_description="Warm & Friendly -- Assume the payment was an oversight. "
                         "Use conversational, positive language. Express hope that "
                         "the client is doing well. Keep it light and non-threatening.",
        key_message="Gentle reminder that the invoice is due. Assume oversight. "
                    "If already processed, please disregard.",
        cta="Include the payment link and bank details for easy processing.",
        salutation_style="casual",
        days_range="1-7 days overdue",
        allow_mitigating_language=True,
        mention_legal_escalation=False,
        urgency_level="low",
        response_deadline=None,
        should_send_email=True,
    ),
    EscalationStage.POLITE_FIRM: ToneConfig(
        stage_number=2,
        stage_name="2nd Follow-Up",
        escalation_stage=EscalationStage.POLITE_FIRM,
        tone_description="Polite but Firm -- Maintain professionalism but remove casual "
                         "pleasantries. Directly request confirmation of payment status. "
                         "Introduce subtle accountability.",
        key_message="Payment is still pending despite the previous reminder. "
                    "Request direct confirmation of when payment will be processed.",
        cta="Ask the client to confirm a specific payment date.",
        salutation_style="semi-formal",
        days_range="8-14 days overdue",
        allow_mitigating_language=True,
        mention_legal_escalation=False,
        urgency_level="medium",
        response_deadline=None,
        should_send_email=True,
    ),
    EscalationStage.FORMAL_SERIOUS: ToneConfig(
        stage_number=3,
        stage_name="3rd Follow-Up",
        escalation_stage=EscalationStage.FORMAL_SERIOUS,
        tone_description="Formal & Serious -- Use formal salutations (Dear Mr./Ms. Last Name). "
                         "Emphasize the impact of non-payment. Mention that continued "
                         "delinquency may affect credit terms. Be firm but professional.",
        key_message="Escalating concern. Multiple reminders have been sent. "
                    "Non-payment is impacting terms. Immediate attention required.",
        cta="Respond within 48 hours with payment confirmation or a call.",
        salutation_style="formal",
        days_range="15-21 days overdue",
        allow_mitigating_language=False,
        mention_legal_escalation=False,
        urgency_level="high",
        response_deadline="48 hours",
        should_send_email=True,
    ),
    EscalationStage.STERN_URGENT: ToneConfig(
        stage_number=4,
        stage_name="4th Follow-Up (FINAL NOTICE)",
        escalation_stage=EscalationStage.STERN_URGENT,
        tone_description="Stern & Urgent -- Maximum urgency. This is the FINAL reminder. "
                         "Do NOT use mitigating language like 'please let us know', 'we hope', "
                         "or 'at your convenience'. Explicitly mention escalation to legal "
                         "and recovery teams. Language must be legally precise.",
        key_message="FINAL NOTICE. Failure to remit payment within 24 hours will "
                    "result in escalation to legal and recovery team.",
        cta="Pay immediately or contact us by phone. No further reminders will be sent.",
        salutation_style="stern",
        days_range="22-30 days overdue",
        allow_mitigating_language=False,
        mention_legal_escalation=True,
        urgency_level="critical",
        response_deadline="24 hours",
        should_send_email=True,
    ),
    EscalationStage.LEGAL_FLAG: ToneConfig(
        stage_number=5,
        stage_name="Escalation Flag -- Legal/Finance Review",
        escalation_stage=EscalationStage.LEGAL_FLAG,
        tone_description="NO EMAIL IS GENERATED. This record is flagged for "
                         "manual legal/finance review. The agent stops processing.",
        key_message="Human review required. No automated email is sent.",
        cta="Assign to finance manager for manual review and legal action.",
        salutation_style="none",
        days_range="30+ days overdue",
        allow_mitigating_language=False,
        mention_legal_escalation=True,
        urgency_level="critical",
        response_deadline=None,
        should_send_email=False,
    ),
}


def get_escalation_stage(days_overdue: int) -> EscalationStage:
    """Map days overdue to the right escalation stage."""
    if days_overdue <= 7:
        return EscalationStage.WARM_FRIENDLY
    elif days_overdue <= 14:
        return EscalationStage.POLITE_FIRM
    elif days_overdue <= 21:
        return EscalationStage.FORMAL_SERIOUS
    elif days_overdue <= 30:
        return EscalationStage.STERN_URGENT
    else:
        return EscalationStage.LEGAL_FLAG


def get_tone_config(stage: EscalationStage) -> ToneConfig:
    """Get tone config for a given stage."""
    return TONE_CONFIGS[stage]
