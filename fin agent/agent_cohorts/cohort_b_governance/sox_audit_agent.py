import pydantic
from typing import Dict, Any, List, Tuple
from datetime import datetime
from shared_memory.graph_db_client import financial_graph

class AuditReport(pydantic.BaseModel):
    is_anomaly: bool
    risk_score: float  # 0.0 to 1.0
    triggered_violations: List[str]
    audit_notes: str
    suggested_gl_action: str

class ContinuousAuditAgent:
    def __init__(self):
        self.graph_client = financial_graph

    def check_segregation_of_duties(self, uploader: str, internal_approver: Optional[str]) -> Tuple[bool, str]:
        """SOX Control: Verifies that the data entry agent is not the approver."""
        if internal_approver and uploader == internal_approver:
            return False, "Violation: Segregation of Duties failed. Submitter and Approver are identical."
        return True, "Passed SoD check."

    async def execute_audit_eval(self, document_payload: Dict[str, Any], operational_metadata: Dict[str, Any]) -> AuditReport:
        """
        Performs real-time transactional auditing by combining 
        inbound document structures with relational context data.
        """
        violations = []
        risk_score = 0.0
        
        vendor = document_payload.get("vendor_name", "")
        total_amount = float(document_payload.get("total_amount", 0.0))
        entity_id = operational_metadata.get("corporate_entity_id", "ENT-001")
        uploader = operational_metadata.get("user_id", "agent_system")
        approver = operational_metadata.get("approved_by", None)

        # 1. Enrich execution pipeline with GraphRAG Context
        context = self.graph_client.get_vendor_and_entity_context(vendor, entity_id)

        # 2. Assert Control: Segregation of Duties
        sod_passed, sod_msg = self.check_segregation_of_duties(uploader, approver)
        if not sod_passed:
            violations.append(sod_msg)
            risk_score += 0.4

        # 3. Assert Control: Vendor Risk Verification
        if context.get("vendor_status") == "SUSPENDED":
            violations.append(f"Violation: Vendor '{vendor}' is flagged as SUSPENDED in vendor master.")
            risk_score += 0.6
        elif not context.get("graph_context_found"):
            violations.append(f"Warning: Vendor '{vendor}' is completely unknown to entity ecosystem.")
            risk_score += 0.2

        # 4. Assert Control: Dollar Limit Threshold (SOX Control Testing)
        sox_cap = context.get("sox_threshold", 5000.00)
        if total_amount >= sox_cap and not approver:
            violations.append(f"Violation: Transaction amount ${total_amount:,.2f} meets or exceeds SOX Material Threshold (${sox_cap:,.2f}) without executive sign-off.")
            risk_score += 0.5

        # Determine ultimate routing outcome
        is_anomaly = risk_score >= 0.3
        audit_notes = (
            f"Audit completed at {datetime.utcnow().isoformat()}. "
            f"Relational Graph Context matched: {context.get('graph_context_found')}. "
            f"Encountered {len(violations)} processing warnings or compliance failures."
        )

        return AuditReport(
            is_anomaly=is_anomaly,
            risk_score=min(risk_score, 1.0),
            triggered_violations=violations,
            audit_notes=audit_notes,
            suggested_gl_action=context.get("default_gl_code", "6000-Unclassified")
        )