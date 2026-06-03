from fastapi import FastAPI, HTTPException, BackgroundTasks
from pydantic import BaseModel, Field
from core_orchestrator.state_machine import run_financial_workflow
from guardrails.pii_redaction import redact_payload

app = FastAPI(title="Autonomous Financial Nervous System", version="1.0")

class FinancialEvent(BaseModel):
    transaction_id: str
    event_type: str = Field(..., description="e.g., 'invoice_received', 'reconciliation_request'")
    payload: dict
    requires_human_signoff: bool = False

@app.post("/api/v1/event-mesh/publish")
async def publish_event(event: FinancialEvent, background_tasks: BackgroundTasks):
    """
    Ingests financial events, sanitizes PII, and asynchronously routes 
    to the LangGraph Orchestrator.
    """
    try:
        # Step 1: Security & Guardrail Mesh (PII Redaction)
        sanitized_payload = redact_payload(event.payload)
        
        # Step 2: Push to Asynchronous Workflow (Temporal / LangGraph)
        background_tasks.add_task(
            run_financial_workflow, 
            event.transaction_id, 
            event.event_type, 
            sanitized_payload
        )
        
        return {
            "status": "accepted",
            "transaction_id": event.transaction_id,
            "message": "Event routed to AI Orchestrator Matrix."
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))