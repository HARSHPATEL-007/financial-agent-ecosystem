from fastapi import FastAPI, HTTPException, BackgroundTasks, Depends
from core_orchestrator.main import FinancialEvent
from guardrails.pii_redaction import redact_payload
from guardrails.semantic_interceptor import GuardrailInterceptor

app = FastAPI(title="Autonomous Financial Nervous System", version="1.0")
guardrail = GuardrailInterceptor(max_autonomous_limit=15000.00)

@app.post("/api/v1/event-mesh/publish")
async def publish_event(event: FinancialEvent, background_tasks: BackgroundTasks):
    # Step 1: Pre-process PII Redaction
    event.payload = redact_payload(event.payload)
    
    # Step 2: Semantic check on user prompt strings inside payload if present
    user_query = event.payload.get("user_query", "")
    if user_query:
        is_safe = await guardrail.verify_inbound_safety(user_query)
        if not is_safe:
            raise HTTPException(
                status_code=400, 
                detail="Security Exception: Event payload failed internal semantic safety policies."
            )
            
    # Step 3: Dispatch to safe background processing
    # (The state machine will use verify_outbound_assertion before running tool schemas)
    # background_tasks.add_task(run_financial_workflow, ...)
    
    return {"status": "accepted", "transaction_id": event.transaction_id}