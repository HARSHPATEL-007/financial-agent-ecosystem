import uuid
from typing import Dict, Any
from fastapi import FastAPI, HTTPException, Depends
from plugins.ecommerce_cross_border import EcommerceCrossBorderAdapter
from plugins.construction_payroll import ConstructionPayrollAdapter
from guardrails.nemo_proxy import nemo_interceptor

app = FastAPI(title="Autonomous Multi-Tenant Industry Gateway")

# Register operational vertical components
ADAPTER_REGISTRY = {
    "ecommerce": EcommerceCrossBorderAdapter(),
    "construction": ConstructionPayrollAdapter()
}

@app.post("/api/v1/gateway/ingest/{vertical_target}")
async def gateway_edge_ingest(vertical_target: str, raw_payload: Dict[str, Any]):
    """
    Unified entry point for heterogenous industrial data pipelines.
    Transforms vertical-specific signatures into standardized system transactions.
    """
    # 1. Locate the assigned Industry Adapter
    if vertical_target not in ADAPTER_REGISTRY:
        raise HTTPException(status_code=400, detail=f"Unsupported vertical pipeline adapter: {vertical_target}")
    
    adapter = ADAPTER_REGISTRY[vertical_target]
    
    # 2. Run edge layout structural check
    is_valid, validation_msg = await adapter.validate_raw_payload(raw_payload)
    if not is_valid:
        raise HTTPException(status_code=422, detail=f"Vertical structural validation failed: {validation_msg}")
        
    # 3. Normalize into the central system contract
    system_txn_id = f"txn_edge_{uuid.uuid4().hex[:10]}"
    standardized_event = await adapter.normalize_to_event(raw_payload, system_txn_id)
    
    # 4. Enforce Inbound Infrastructure Security: NeMo Guardrails Interceptor
    # Scans the newly generated, normalized event dictionary payload for structural or prompt hazards
    guardrail_check = await nemo_interceptor.process_event(
        transaction_id=standardized_event.transaction_id, 
        payload=standardized_event.payload
    )
    
    if guardrail_check["status"] == "BLOCKED":
        raise HTTPException(
            status_code=403, 
            detail=f"Security Layer Intercept Exception: {guardrail_check['reason']}"
        )
        
    # 5. Hand off directly to the main system Event Mesh / LangGraph workflow system
    # (The state machine will now run Continuous Audit validations and ERP Ledger commits seamlessly)
    return {
        "gateway_status": "PROCESSED_AND_NORMALIZED",
        "assigned_system_transaction_id": standardized_event.transaction_id,
        "vertical_applied": adapter.metadata.vertical_name,
        "requires_human_signoff": standardized_event.requires_human_signoff
    }