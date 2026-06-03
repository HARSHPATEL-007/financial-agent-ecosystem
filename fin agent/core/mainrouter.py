from fastapi import FastAPI, BackgroundTasks
from ops_observability.tracing_config import configure_llmops, trace_transaction
from ops_observability.cost_tracker import FinancialCostTracker
from ops_observability.evaluator import hallucination_auditor
from agent_cohorts.cohort_a_accounting.pipeline import process_revenue_recognition

# 1. Initialize LangSmith environment variables on startup
configure_llmops(environment="production", tenant_id="acme_corp")

app = FastAPI()

@app.post("/api/v1/revenue/process")
async def process_revenue(transaction_id: str, raw_contract: str, background_tasks: BackgroundTasks):
    
    # 2. Attach Cost Tracking Callback
    cost_tracker = FinancialCostTracker(transaction_id)
    
    # 3. Wrap execution in the LangSmith Trace context
    with trace_transaction(transaction_id):
        # We pass the callback down into our agent execution (handled natively by LangChain config)
        result = await process_revenue_recognition(
            raw_contract, 
            config={"callbacks": [cost_tracker]}
        )
    
    # 4. Fire-and-forget Hallucination Evaluation via Background Task
    background_tasks.add_task(
        hallucination_auditor.evaluate_transaction_async,
        transaction_id=transaction_id,
        source_text=raw_contract,
        agent_output=result
    )
    
    return {"status": "success", "data": result}