import uuid
from fastapi import FastAPI, HTTPException
from typing import Dict, Any
from plugins.ecommerce_adapter import EcommerceCrossBorderAdapter
from plugins.construction_payroll import ConstructionPayrollAdapter
from ops_observability.lifecycle_manager import obs_manager

app = FastAPI(title="Monitored Multi-Tenant Gateway")

# Register specific adapters to the gateway
VERTICAL_REGISTRY = {
    "ecommerce": EcommerceCrossBorderAdapter(),
    "construction": ConstructionPayrollAdapter()
}

@app.post("/api/v1/ingest/{vertical_type}")
async def ingest_industry_payload(vertical_type: str, raw_payload: Dict[str, Any]):
    # 1. Match vertical adapter
    if vertical_type not in VERTICAL_REGISTRY:
        raise HTTPException(status_code=400, detail="Unsupported industry vertical adapter.")
    
    adapter = VERTICAL_REGISTRY[vertical_type]

    # 2. Structural safety validation
    is_valid, err_msg = await adapter.validate_raw_payload(raw_payload)
    if not is_valid:
        raise HTTPException(status_code=422, detail=f"Schema violation: {err_msg}")

    # 3. Process normalization and mathematical allocations
    txn_id = f"txn_edge_{uuid.uuid4().hex[:10]}"
    calculated_data = await adapter.normalize_and_calculate(raw_payload, txn_id)

    # 4. Route through the LLMOps & Telemetry lifecycle manager
    stringified_context = f"Vertical: {vertical_type} | Data: {str(raw_payload)}"
    telemetry_result = await obs_manager.execute_and_trace(
        normalized_data=calculated_data,
        raw_context=stringified_context
    )

    return {
        "status": "ACCEPTED_AND_MONITORED",
        "transaction_id": txn_id,
        "telemetry": {
            "latency_sec": telemetry_result["latency_seconds"],
            "cost_usd": telemetry_result["token_cost_usd"],
            "tokens": telemetry_result["tokens_consumed"]
        },
        "output": telemetry_result["final_ledger_mutation"]
    }