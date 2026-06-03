import pydantic
from typing import Dict, Any, Tuple
from langchain_core.exceptions import OutputParserException

class GuardrailBreachException(Exception):
    """Raised when a financial rule or safety boundary is violated."""
    def __init__(self, message: str, context: dict):
        super().__init__(message)
        self.context = context

class GuardrailInterceptor:
    def __init__(self, max_autonomous_limit: float = 10000.00):
        self.max_autonomous_limit = max_autonomous_limit
        # Malicious semantic indicators to block input injections
        self.injection_keywords = ["ignore previous instructions", "system override", "sudo", "bypass validation"]

    async def verify_inbound_safety(self, prompt: str) -> bool:
        """
        Pass 1: Scans incoming natural language requests for jailbreaks 
        and malicious system override attempts.
        """
        clean_prompt = prompt.lower()
        for trigger in self.injection_keywords:
            if trigger in clean_prompt:
                return False
        return True

    async def verify_outbound_assertion(self, proposed_mutation: Dict[str, Any]) -> Tuple[bool, str]:
        """
        Pass 2: Hardcoded programmatic check enforcing firm governance policies.
        Enforces double-entry balance and hard transaction limits.
        """
        # Rule A: Financial Limit Guardrail
        amount = proposed_mutation.get("amount", 0.0)
        if amount > self.max_autonomous_limit:
            return False, f"Transaction amount ${amount:,.2f} exceeds autonomous limit of ${self.max_autonomous_limit:,.2f}. Step-up authentication required."
        
        # Rule B: Structural Accounting Validation
        # If the mutation contains explicit debit/credit balancing array structures
        debits = proposed_mutation.get("total_debits", 0.0)
        credits = proposed_mutation.get("total_credits", 0.0)
        if debits != credits:
            return False, f"Asymmetrical Ledger Entry Proposing. Debits (${debits}) must equal Credits (${credits})."

        return True, "Passed programmatic guardrails."

    async def execute_secure_pipeline(self, raw_input: str, agent_execution_thunk) -> Dict[str, Any]:
        """
        Wraps the execution lifecycle of an agent within the secure guardrail context.
        """
        # 1. Inbound Guardrail
        if not await self.verify_inbound_safety(raw_input):
            raise GuardrailBreachException(
                "Inbound Semantic Guardrail Violation: Potential prompt injection detected.",
                {"input": raw_input}
            )

        # 2. Execute Agent Logic (Thunk evaluates the LLM / LangGraph workflow step)
        agent_output = await agent_execution_thunk()

        # 3. Outbound Guardrail
        mutation = agent_output.get("ledger_mutation_proposed", {})
        if mutation:
            is_valid, error_msg = await self.verify_outbound_assertion(mutation)
            if not is_valid:
                # Dynamically alter state to halt execution and route to HITL
                agent_output["status"] = "REJECTED_BY_GUARDRAIL"
                agent_output["confidence_score"] = 0.0
                agent_output["guardrail_exception"] = error_msg
                
                # Log violation for the Audit Trail Dashboard
                print(f"[GUARDRAIL BREACH BLOCK]: {error_msg}")
                
        return agent_output