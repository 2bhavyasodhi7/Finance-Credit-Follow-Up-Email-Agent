# Prompt Design Iterations

This document tracks the evolution of our system prompts from initial drafts to the final, production-ready versions. Mentors can see the thought process, not just the final prompt.

---

## Iteration 1: Basic Template (v0.1)

**Problem:** Started with a simple template-based approach — just string interpolation.

```
Subject: Payment Reminder - Invoice {invoice_no}
Dear {client_name}, your invoice {invoice_no} for {amount} is overdue. Please pay.
```

**Issues:**
- ❌ No tone variation between stages
- ❌ Robotic and impersonal
- ❌ No CTA differentiation
- ❌ No guardrails — LLM could deviate freely

---

## Iteration 2: Tone-Specific Prompts (v0.2)

**Change:** Created separate prompts for each stage with tone instructions.

```
You are a finance assistant. Generate a {tone} follow-up email for this invoice.
Tone: Warm and Friendly
Invoice: {invoice_no}, Amount: {amount}, Client: {client_name}
```

**Issues:**
- ⚠️ LLM sometimes used generic placeholders like [Client Name]
- ⚠️ Tone instructions were too vague — "warm" could mean anything
- ⚠️ No structured output — parsing plain text was error-prone

---

## Iteration 3: Structured Output + Guardrails (v0.3)

**Change:** Added JSON output schema and explicit DO/DON'T lists.

```
CRITICAL RULES:
1. You MUST populate ALL fields from the data
2. You MUST NOT use generic placeholders
3. Respond with valid JSON

OUTPUT FORMAT:
{
    "subject_line": "...",
    "body_text": "...",
    "tone_used": "Warm & Friendly",
    "confidence_score": 0.95
}
```

**Improvement:**
- ✅ Consistent JSON output parseable by Pydantic
- ✅ No more generic placeholders
- ⚠️ Stage 4 emails were still too soft — used phrases like "we hope"

---

## Iteration 4: Stage-Specific Behavioral Constraints (v0.4)

**Change:** Added explicit behavioral constraints for each stage.

For Stage 4 (Stern & Urgent):
```
DON'T:
✗ Use mitigating language: "please let us know", "we hope", "at your convenience"
✗ Express sympathy or understanding
✗ Offer flexible terms
✗ Leave room for ambiguity
```

**Improvement:**
- ✅ Stage 4 emails now sound authoritative and urgent
- ✅ Clear escalation in tone across all 4 stages
- ✅ Pydantic validation catches tone mismatches

---

## Iteration 5: XML Data Isolation + Security (v1.0 — Final)

**Change:** Wrapped invoice data in XML tags for prompt injection defense. Added the Master System Prompt shared across all stages.

```
<invoice_data>
  <invoice_number>INV-2024-001</invoice_number>
  <client_name>Kapoor Industries Pvt Ltd</client_name>
  ...
</invoice_data>
```

**Final Architecture:**
1. **Master System Prompt** — shared rules (no placeholders, use ₹ symbol, JSON output)
2. **Stage-Specific Extension** — tone, DO/DON'T, CTA instructions
3. **User Prompt** — XML-wrapped invoice data with all fields

**Improvement:**
- ✅ Prompt injection defense via XML isolation
- ✅ Consistent quality across all stages
- ✅ Confidence scores reliably above 0.85
- ✅ Zero generic placeholder incidents in testing

---

## Key Learnings

1. **Explicit > Implicit:** "Use warm language" fails. "Use 'Hi {name}' and express hope they are well" succeeds.
2. **DO/DON'T lists are essential:** Especially for Stage 4, the LLM naturally wants to be polite. You must explicitly ban mitigating phrases.
3. **Structured output from day one:** Switching from plain text to JSON output eliminated 90% of parsing bugs.
4. **XML isolation works:** No prompt injection attempts in client notes fields have succeeded after adding XML wrapping.
5. **Confidence scores are valuable:** Self-assessed confidence correlates well with actual tone alignment quality.
