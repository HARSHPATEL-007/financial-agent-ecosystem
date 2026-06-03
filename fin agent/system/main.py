import uuid
from fastapi import FastAPI, HTTPException
from typing import Dict, Any
from core_system.adapters import EcommerceCrossBorderAdapter, ConstructionPayrollAdapter
from core_system.observability import obs_fabric

app = FastAPI(title="Autonomous Financial Nervous System Gateway")

# Dynamic Plugin Mapping Registry
VERTICAL_REGISTRY = {
    "ecommerce": EcommerceCrossBorderAdapter(),
    "construction": ConstructionPayrollAdapter()
}

@app.post("/api/v1/ingest/{vertical_target}")
async def enterprise_ingest_pipeline(vertical_target: str, raw_payload: Dict[str, Any]):
    """
    Unified ingestion gateway that applies industry-specific processing,
    enforces structural contracts, and captures complete execution telemetry.
    """
    # 1. Resolve Industry-Specific Adapter Match
    if vertical_target not in VERTICAL_REGISTRY:
        raise HTTPException(status_code=400, detail=f"Target vertical adapter '{vertical_target}' not found.")
    
    adapter = VERTICAL_REGISTRY[vertical_target]

    # 2. Structural Schema Assertion Checks
    is_valid, validation_log = await adapter.validate_schema(raw_payload)
    if not is_valid:
        raise HTTPException(status_code=422, detail=f"Structural adapter schema failure: {validation_log}")

    # 3. Apply Deterministic Accounting & Localization Mathematics
    system_transaction_id = f"txn_edge_{uuid.uuid4().hex[:10]}"
    normalized_data = await adapter.normalize(raw_payload, system_transaction_id)

    # 4. Process Through Monitored Telemetry and Hallucination Framework
    raw_input_context = f"Vertical Corridor: {vertical_target} | Payloads: {str(raw_payload)}"
    monitored_output = await obs_fabric.profile_and_execute(
        normalized_data=normalized_data,
        raw_input_context=raw_input_context
    )

    # 5. Emit Validated Execution Matrix back to the Client
    return {
        "status": "ACCEPTED_AND_PROFILED",
        "transaction_id": system_transaction_id,
        "telemetry_metrics": {
            "execution_latency_sec": monitored_output["latency_seconds"],
            "transaction_cost_usd": monitored_output["allocated_cost_usd"],
            "total_tokens_billed": monitored_output["tokens_consumed"]
        },
        "validated_ledger_mutation": monitored_output["final_ledger_mutation"]
    }