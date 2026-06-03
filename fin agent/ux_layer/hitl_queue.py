from typing import Dict, Any, List
from datetime import datetime

class ExceptionQueueManager:
    def __init__(self):
        # In production, this is backed by Redis or a Postgres table
        self.active_exceptions: Dict[str, Dict[str, Any]] = {}

    def flag_for_review(self, transaction_id: str, payload: Dict[str, Any], reason: str, recommended_action: str):
        """Freezes a transaction and adds it to the unified human inbox."""
        self.active_exceptions[transaction_id] = {
            "transaction_id": transaction_id,
            "timestamp": datetime.utcnow().isoformat(),
            "status": "PENDING_HUMAN_REVIEW",
            "reason": reason,
            "recommended_action": recommended_action,
            "payload": payload
        }
        return f"Transaction {transaction_id} frozen for human review."

    def get_pending_queue(self) -> List[Dict[str, Any]]:
        """Returns a summarized list of all items requiring attention."""
        return [
            {
                "id": k, 
                "reason": v["reason"], 
                "recommendation": v["recommended_action"]
            } 
            for k, v in self.active_exceptions.items()
        ]

    def resolve_exception(self, transaction_id: str, approved: bool, human_notes: str) -> str:
        """Executes the human's decision, logging the audit trail."""
        if transaction_id not in self.active_exceptions:
            return "Error: Transaction ID not found in active queue."
        
        # Log to audit database (simulated)
        decision = "APPROVED" if approved else "REJECTED"
        print(f"[AUDIT] User resolved {transaction_id}: {decision}. Notes: {human_notes}")
        
        # Remove from queue and trigger next step in LangGraph state machine
        del self.active_exceptions[transaction_id]
        
        return f"Transaction {transaction_id} successfully {decision}."

# Singleton instance
hitl_queue = ExceptionQueueManager()