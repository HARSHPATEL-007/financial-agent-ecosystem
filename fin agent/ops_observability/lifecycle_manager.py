import os
import time
import asyncio
from typing import Dict, Any
from langchain_openai import ChatOpenAI
from langchain_core.messages import SystemMessage, HumanMessage
from langchain_core.callbacks import BaseCallbackHandler
from langchain_core.outputs import LLMResult

# Ensure global environment parameters are configured for tracing
os.environ["LANGCHAIN_TRACING_V2"] = "true"
os.environ["LANGCHAIN_ENDPOINT"] = "https://api.smith.langchain.com"
os.environ["LANGCHAIN_PROJECT"] = "autonomous_financial_nervous_system"

class TokenCostTracker(BaseCallbackHandler):
    """Custom instrumentation callback to record token usage and cost tracking metrics."""
    def __init__(self):
        self.total_tokens = 0
        self.total_cost_usd = 0.0
        self.rates = {"gpt-4o": {"prompt": 0.005, "completion": 0.015}}

    def on_llm_end(self, response: LLMResult, **kwargs: Any) -> Any:
        if not response.llm_output or "token_usage" not in response.llm_output:
            return
        usage = response.llm_output["token_usage"]
        self.total_tokens += usage.get("total_tokens", 0)
        
        # Calculate pricing per 1,000 tokens
        p_tokens = usage.get("prompt_tokens", 0)
        c_tokens = usage.get("completion_tokens", 0)
        self.total_cost_usd += ((p_tokens / 1000) * self.rates["gpt-4o"]["prompt"]) + \
                               ((c_tokens / 1000) * self.rates["gpt-4o"]["completion"])

class ObservabilityManager:
    def __init__(self):
        self.reconciliation_llm = ChatOpenAI(model="gpt-4o", temperature=0.0)
        self.eval_llm = ChatOpenAI(model="gpt-4o-mini", temperature=0.0)

    async def execute_and_trace(self, normalized_data: Dict[str, Any], raw_context: str) -> Dict[str, Any]:
        """Runs the LLM ledger validation layer while measuring latency, cost, and accuracy."""
        tracker = TokenCostTracker()
        start_time = time.perf_counter()

        # Step 1: Execute reconciliation with LangSmith hooks and cost tracking
        system_msg = "Format the proposed mutation strictly to match Enterprise GAAP ledger codes."
        messages = [
            SystemMessage(content=system_msg),
            HumanMessage(content=str(normalized_data["ledger_mutation_proposed"]))
        ]
        
        response = await self.reconciliation_llm.ainvoke(messages, config={"callbacks": [tracker]})
        latency = time.perf_counter() - start_time

        output_summary = {
            "transaction_id": normalized_data["transaction_id"],
            "vertical": normalized_data["vertical"],
            "latency_seconds": round(latency, 4),
            "token_cost_usd": round(tracker.total_cost_usd, 5),
            "tokens_consumed": tracker.total_tokens,
            "final_ledger_mutation": response.content
        }

        # Step 2: Asynchronously audit the output via an LLM-as-a-Judge routine to check for hallucinations
        asyncio.create_task(self._audit_groundedness_async(normalized_data["transaction_id"], raw_context, str(output_summary)))

        return output_summary

    async def _audit_groundedness_async(self, tx_id: str, source: str, output: str):
        """Validates that no numerical fields or entities were fabricated."""
        eval_prompt = (
            f"Compare the RAW SOURCE data with the AGENT OUTPUT.\n"
            f"Verify that all values and calculations match. If anything is invented, reply with 'FAIL'.\n\n"
            f"RAW SOURCE:\n{source}\n\nAGENT OUTPUT:\n{output}"
        )
        result = await self.eval_llm.ainvoke([HumanMessage(content=eval_prompt)])
        if "FAIL" in result.content.upper():
            print(f"[METRIC ALERT] Hallucination detected on transaction: {tx_id}!")
        else:
            print(f"[METRIC PASS] Transaction {tx_id} successfully validated.")

obs_manager = ObservabilityManager()