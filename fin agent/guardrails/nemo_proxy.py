import os
from typing import Dict, Any
from nemoguardrails import LLMRails, RailsConfig
from core_orchestrator.state_machine import run_financial_workflow

class NeMoGuardrailProxy:
    def __init__(self):
        # Load the YAML and Colang configurations
        config_path = os.path.join(os.path.dirname(__file__), "config")
        self.config = RailsConfig.from_path(config_path)
        self.app = LLMRails(self.config)

    async def process_event(self, transaction_id: str, payload: Dict[str, Any]) -> Dict[str, Any]:
        """
        Intercepts the incoming natural language request, passes it through 
        the NeMo semantic rails, and routes safe payloads to the agent mesh.
        """
        user_query = payload.get("user_query", "")
        
        if user_query:
            # Pass the user's prompt through the NeMo LLMRails
            response = await self.app.generate_async(messages=[{
                "role": "user",
                "content": user_query
            }])
            
            # Check if the guardrail intercepted and altered the response
            if "Security Exception" in response['content'] or "Guardrail Block" in response['content']:
                return {
                    "status": "BLOCKED",
                    "transaction_id": transaction_id,
                    "reason": response['content']
                }

        # If the input passes the semantic rails, proceed to standard execution
        # Note: PII redaction (from previous code) should happen before this step.
        return {
            "status": "SAFE",
            "transaction_id": transaction_id,
            "message": "Payload passed NeMo semantic guardrails. Ready for execution."
        }

# Singleton instance to be imported by the FastAPI router
nemo_interceptor = NeMoGuardrailProxy()