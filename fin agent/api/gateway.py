import uuid
from fastapi import FastAPI, HTTPException, BackgroundTasks
from typing import Dict, Any
from plugins.ecommerce_cross_border import EcommerceCrossBorderAdapter
from plugins.construction_payroll import ConstructionPayrollAdapter
from guardrails.nemo_proxy import nemo_interceptor
from core_orchestrator.monitored_pipeline import monitored_engine
from ops_observability.tracing_config import configure_llmops

# Initialize global telemetry environments on microservice startup
configure_llmops(environment="production", tenant_id="enterprise_mesh")

app = FastAPI(title="Autonomous Multi-Tenant Industry Gateway & Telemetry Mesh")

# Register operational vertical components
ADAPTER_REGISTRY = {
    "ecommerce": EcommerceCrossBorderAdapter(),
    "construction": ConstructionPayrollAdapter()
}

@app.post("/api/v1/gateway/process/{vertical_target}")
async def gateway_edge_ingest(vertical_target: str, raw_payload: Dict[str, Any]):
    """
    Unified entry point for heterogenous industrial data pipelines.
    Runs schema conversion, guardrail screening, cost instrumentation, and async evaluation.
    """
    # Step 1: Locate the assigned Industry Adapter
    if vertical_target not in ADAPTER_REGISTRY:
        raise HTTPException(status_code=400, detail=f"Unsupported vertical pipeline adapter: {vertical_target}")
    
    adapter = ADAPTER_REGISTRY[vertical_target]
    
    # Step 2: Run edge layout structural schema verification
    is_valid, validation_msg = await adapter.validate_raw_payload(raw_payload)
    if not is_valid:
        raise HTTPException(status_code=422, detail=f"Vertical structural validation failed: {validation_msg}")
        
    # Step 3: Normalize into the central system contract
    system_txn_id = f"txn_edge_{uuid.uuid4().hex[:10]}"
    standardized_event = await adapter.normalize_to_event(raw_payload, system_txn_id)
    
    # Step 4: Enforce Inbound Infrastructure Security: NeMo Guardrails Interceptor
    guardrail_check = await nemo_interceptor.process_event(
        transaction_id=standardized_event.transaction_id, 
        payload=standardized_event.payload
    )
    
    if guardrail_check["status"] == "BLOCKED":
        raise HTTPException(
            status_code=403, 
            detail=f"Security Layer Intercept Exception: {guardrail_check['reason']}"
        )
        
    # Step 5: Route into the Monitored Execution Engine (Tracking Token Economics & Groundedness)
    stringified_source_context = f"Vertical: {vertical_target} | Raw Inbound Data: {str(raw_payload)}"
    
    pipeline_result = await monitored_engine.execute_monitored_variant(
        standardized_event=standardized_event,
        raw_source_context=stringified_source_context
    )
    
    return {
        "gateway_status": "EXECUTED_WITH_TELEMETRY",
        "transaction_id": system_txn_id,
        "vertical_applied": adapter.metadata.vertical_name,
        "metrics": {
            "token_cost_usd": pipeline_result["allocated_cost_usd"],
            "total_tokens": pipeline_result["total_tokens_consumed"]
        },
        "requires_human_signoff": standardized_event.requires_human_signoff
    }