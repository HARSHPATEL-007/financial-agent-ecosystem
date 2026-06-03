from agent_cohorts.cohort_b_governance.sox_audit_agent import ContinuousAuditAgent

audit_agent_instance = ContinuousAuditAgent()

async def continuous_audit_node(state: WorkflowState):
    """
    Cohort B Node: Intercepts workflow state after ingestion to verify 
    SOX controls before execution blocks write mutations to the ERP.
    """
    payload = state["messages"][-1].additional_kwargs.get("extracted_data", state["ledger_mutation_proposed"])
    metadata = {"corporate_entity_id": "ENT-901", "user_id": "ingest_pipeline_d"}
    
    # Run the continuous compliance check
    audit_report = await audit_agent_instance.execute_audit_eval(payload, metadata)
    
    if audit_report.is_anomaly:
        # Alter confidence down to force the LangGraph conditional edge to flag HITL
        return {
            "confidence_score": 0.0,
            "status": "AUDIT_EXCEPTION_TRIGGERED",
            "messages": [SystemMessage(content=f"SOX Exception Raised: {', '.join(audit_report.triggered_violations)}")]
        }
        
    return {"status": "audit_passed"}