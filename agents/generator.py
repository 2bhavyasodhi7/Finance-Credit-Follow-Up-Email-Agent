"""Email generator node -- uses Gemini to create tone-appropriate follow-up emails."""

import json
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import config
from agents.state import WorkflowState
from models.schemas import EscalationStage, EmailOutput
from prompts.templates import get_stage_prompt, build_user_prompt


def generator_node(state: WorkflowState) -> dict:
    """Generates a personalized follow-up email using the LLM based on escalation stage."""
    stage_str = state['escalation_stage']
    stage = EscalationStage(stage_str)
    retry = state.get('retry_count', 0)

    print(f"\n[Generator Agent] Creating {stage.value} email for {state['invoice_no']}")
    if retry > 0:
        print(f"  Retry attempt: {retry}")

    system_prompt = get_stage_prompt(stage)

    invoice_data = {
        'invoice_no': state['invoice_no'],
        'client_name': state['client_name'],
        'contact_person': state['contact_person'],
        'client_email': state['client_email'],
        'amount': state['amount'],
        'formatted_amount': state.get('formatted_amount', f"INR {state['amount']:,.2f}"),
        'currency': state.get('currency', 'INR'),
        'due_date': state['due_date'],
        'days_overdue': state['days_overdue'],
        'payment_link': state.get('payment_link', ''),
        'phone': state.get('phone', ''),
        'follow_up_count': state.get('follow_up_count', 0),
    }

    user_prompt = build_user_prompt(invoice_data)

    try:
        from langchain_google_genai import ChatGoogleGenerativeAI
        from langchain_core.messages import SystemMessage, HumanMessage

        llm = ChatGoogleGenerativeAI(
            model=config.LLM_MODEL_NAME,
            google_api_key=config.GOOGLE_API_KEY,
            temperature=config.LLM_TEMPERATURE,
        )

        messages = [
            SystemMessage(content=system_prompt),
            HumanMessage(content=user_prompt),
        ]

        response = llm.invoke(messages)
        response_text = response.content.strip()

        # Strip markdown code block wrappers if present
        if '```json' in response_text:
            response_text = response_text.split('```json')[1].split('```')[0].strip()
        elif '```' in response_text:
            response_text = response_text.split('```')[1].split('```')[0].strip()

        email_data = json.loads(response_text)
        email_output = EmailOutput(**email_data)

        print(f"  Email generated successfully")
        print(f"  Subject: {email_output.subject_line}")
        print(f"  Tone: {email_output.tone_used}")
        print(f"  Confidence: {email_output.confidence_score:.2f}")

        return {
            "email_subject": email_output.subject_line,
            "email_body": email_output.body_text,
            "tone_used": email_output.tone_used,
            "confidence_score": email_output.confidence_score,
            "requires_human_review": email_output.requires_human_review,
            "error_message": "",
        }

    except json.JSONDecodeError as e:
        error_msg = f"JSON parsing error: {str(e)}"
        print(f"  ERROR: {error_msg}")
        return {
            "email_subject": "",
            "email_body": "",
            "tone_used": "",
            "confidence_score": 0.0,
            "requires_human_review": True,
            "error_message": error_msg,
        }
    except Exception as e:
        error_msg = f"LLM error: {str(e)}"
        print(f"  ERROR: {error_msg}")
        return {
            "email_subject": "",
            "email_body": "",
            "tone_used": "",
            "confidence_score": 0.0,
            "requires_human_review": True,
            "error_message": error_msg,
        }
