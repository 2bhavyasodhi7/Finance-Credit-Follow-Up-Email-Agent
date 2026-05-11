# Technical Stack & Decision Log

## 1. LLM Selection: Google Gemini 2.5 Flash

**Model:** `gemini-2.5-flash`  
**Provider:** Google AI Studio  
**Access:** Free tier API

### Why Gemini 2.5 Flash?

| Criteria | Gemini 2.5 Flash | GPT-4o | Claude 3.5 Sonnet | Llama 3 (Local) |
|----------|-----------------|--------|-------------------|-----------------|
| **Cost** | ✅ Free tier | ❌ Paid | ❌ Paid | ✅ Free (local) |
| **Structured Output** | ✅ Excellent JSON | ✅ Excellent | ✅ Good | ⚠️ Inconsistent |
| **Speed** | ✅ Very fast | ✅ Fast | ✅ Fast | ⚠️ Depends on hardware |
| **Context Window** | ✅ 1M tokens | ✅ 128K | ✅ 200K | ⚠️ 8K-128K |
| **Tone Nuance** | ✅ Good | ✅ Excellent | ✅ Best | ⚠️ Adequate |
| **Setup Complexity** | ✅ Simple API key | ✅ Simple | ✅ Simple | ❌ GPU required |

**Decision:** Gemini 2.5 Flash provides the optimal balance of cost (free), speed (flash inference), and quality for a prototype. It handles structured JSON output reliably, which is critical for Pydantic validation. The free tier enables unlimited testing without cost concerns.

---

## 2. Agent Framework: LangGraph

**Framework:** LangGraph  
**Version:** `>=0.2.0`  
**Architecture:** Supervisor Pattern (Multi-Agent)

### Why LangGraph over alternatives?

| Feature | LangGraph | LangChain ReAct | CrewAI | AutoGen |
|---------|-----------|-----------------|--------|---------|
| **Stateful Execution** | ✅ TypedDict state | ⚠️ Limited | ⚠️ Agent memory | ⚠️ Conversation |
| **Cyclic Workflows** | ✅ Retry loops | ❌ Linear | ❌ Sequential | ⚠️ Limited |
| **Conditional Routing** | ✅ Edge conditions | ❌ Fixed chain | ❌ Task delegation | ⚠️ Manual |
| **HITL Support** | ✅ interrupt() | ❌ None | ❌ None | ⚠️ Manual |
| **Visual Graph** | ✅ Mermaid export | ❌ None | ❌ None | ❌ None |

**Decision:** LangGraph's graph-based execution model is ideal for the finance workflow where:
- Invoices may need retry loops (compliance → generator cycle)
- Stage 5 records must be interrupted for human review
- State must be maintained across all agent nodes
- Conditional edges determine the execution path dynamically

### Agent Architecture

```
Supervisor Agent
├── Data Ingestion Agent (Node 1)
│   └── Reads DB, calculates days overdue, maps to stage
├── Security & PII Agent (Node 2)
│   └── Sanitizes input, masks PII, wraps in XML
├── Generator Agent (Node 3)
│   └── Gemini 2.5 Flash with stage-specific prompts
├── Compliance Agent (Node 4)
│   └── Validates output, routes retry or approve
└── Dispatch Agent (Node 5)
    └── Send/dry-run email, log to audit trail
```

---

## 3. Prompt Design

### Philosophy
Each escalation stage has a dedicated system prompt with:
1. **Explicit tone instructions** — exactly how the email should sound
2. **DO/DON'T lists** — specific behavioral constraints
3. **Guardrails** — prevent generic templates, enforce data population
4. **Output schema** — JSON structure with Pydantic validation

### Key Guardrails Applied
- "You MUST NOT use generic placeholders like [Client Name]"
- "All fields must be populated from the provided invoice data"
- Stage 4: "Do NOT use mitigating language like 'please let us know'"
- Confidence score self-assessment for reliability tracking

### Prompt Evolution
See [PROMPT_ITERATIONS.md](PROMPT_ITERATIONS.md) for the full iteration history.

---

## 4. Data Layer Design

### Why SQLite?
- **ACID compliance** for audit trails (required for financial operations)
- **Zero configuration** — no separate database server needed
- **Built into Python** — no additional dependencies
- **File-based** — easily portable for demo/submission

### Schema Design
- `invoices` table: Master ledger with all invoice data
- `audit_trail` table: Immutable log with SHA-256 body hashes
- Foreign key relationship ensures referential integrity
- WAL mode for concurrent read/write performance

---

## 5. UI Framework: Streamlit

**Why Streamlit?** Rapid dashboard development with:
- Built-in widgets (toggles, buttons, file upload)
- Plotly integration for interactive charts
- Session state management
- Zero frontend code (pure Python)

The dashboard serves as the **Finance Command Center** with real-time KPIs, invoice queue management, and the critical dry-run toggle for safe testing.
