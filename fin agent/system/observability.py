import os
import time
import asyncio
from typing import Dict, Any
from langchain_openai import ChatOpenAI
from langchain_core.messages import SystemMessage, HumanMessage
from langchain_core.callbacks import BaseCallbackHandler
from langchain_core.outputs import LLMResult

# Dual Bootstrapping: LangSmith Enterprise Tracing Configs
os.environ["LANGCHAIN_TRACING_V2"] = "true"
os.environ["LANGCHAIN_PROJECT"] = "autonomous_financial_nervous_system"
os.environ["LANGCHAIN_ENDPOINT"] = "https://api.smith.langchain.com"

class UnitEconomicsCostTracker(BaseCallbackHandler):
    """Tracks token expenditures dynamically using precise model rate cards."""
    def __init__(self):
        self.total_tokens = 0
        self.total_cost_usd = 0.0
        self.price_sheet = {"gpt-4o": {"prompt": 0.005, "completion": 0.015}}

    def on_llm_end(self, response: LLMResult, **kwargs: Any) -> Any:
        if not response.llm_output or "token_usage" not in response.llm_output:
            return
        usage = response.llm_output["token_usage"]
        self.total_tokens += usage.get("total_tokens", 0)
        
        p_tokens = usage.get("prompt_tokens", 0)
        c_tokens = usage.get("completion_tokens", 0)
        self.total_cost_usd += ((p_tokens / 1000) * self.price_sheet["gpt-4o"]["prompt"]) + \
                               ((c_tokens / 1000) * self.price_sheet["gpt-4o"]["completion"])

class ObservabilityFabric:
    def __init__(self):
        self.reconciliation_llm = ChatOpenAI(model="gpt-4o", temperature=0.0)
        # We leverage a specialized, fast engine for real-time Phoenix evaluation assertions
        self.phoenix_judge = ChatOpenAI(model="gpt-4o-mini", temperature=0.0)

    async def profile_and_execute(self, normalized_data: Dict[str, Any], raw_input_context: str) -> Dict[str, Any]:
        """Executes full operational trace measuring metrics across tokens, latency, and compliance."""
        cost_tracker = UnitEconomicsCostTracker()
        start_time = time.perf_counter()

        # Phase 1: Cognitive Processing (Reconciliation Layer)
        system_instruction = "Ensure the vertical subledger entries perfectly match standard corporate GAAP taxonomy."
        messages = [
            SystemMessage(content=system_instruction),
            HumanMessage(content=str(normalized_data["proposed_ledger_mutation"]))
        ]
        
        # Invoke LLM with cost tracking callbacks attached
        response = await self.reconciliation_llm.ainvoke(messages, config={"callbacks": [cost_tracker]})
        latency = time.perf_counter() - start_time

        telemetry_payload = {
            "transaction_id": normalized_data["transaction_id"],
            "vertical": normalized_data["vertical"],
            "latency_seconds": round(latency, 4),
            "allocated_cost_usd": round(cost_tracker.total_cost_usd, 5),
            "tokens_consumed": cost_tracker.total_tokens,
            "final_ledger_mutation": response.content
        }

        # Phase 2: Asynchronous Phoenix Hallucination Evaluation Loop
        # Dispatched to background execution workers to preserve zero-latency request paths
        asyncio.create_task(
            self._evaluate_hallucination_rate(
                tx_id=normalized_data["transaction_id"],
                source_data=raw_input_context,
                agent_output=str(telemetry_payload)
            )
        )

        return telemetry_payload

    async def _evaluate_hallucination_rate(self, tx_id: str, source_data: str, agent_output: str):
        """Arize Phoenix evaluation logic checking for alignment and data hallucinations."""
        eval_prompt = (
            f"Audit the transaction context below for hallucinations or numerical drifts.\n"
            f"If any financial value, account code, or metric has been altered, output 'FAIL'.\n"
            f"Otherwise, output 'PASS'.\n\n"
            f"RAW SOURCE PARAMETERS:\n{source_data}\n\nPROPOSED EXECUTION OUTPUT:\n{agent_output}"
        )
        
        try:
            eval_result = await self.phoenix_judge.ainvoke([HumanMessage(content=eval_prompt)])
            if "FAIL" in eval_result.content.upper():
                print(f"[PHOENIX EVAL ALERT] Hallucination detected in transaction: {tx_id}. Raising anomaly flag.")
            else:
                print(f"[PHOENIX EVAL PASS] Transaction {tx_id} passed groundedness check.")
        except Exception as e:
            print(f"[LLMOps Error] Background observability worker exception: {str(e)}")

obs_fabric = ObservabilityFabric()