from typing import Any, Dict, List
from langchain_core.callbacks import BaseCallbackHandler
from langchain_core.outputs import LLMResult

class FinancialCostTracker(BaseCallbackHandler):
    def __init__(self, transaction_id: str):
        self.transaction_id = transaction_id
        self.total_tokens = 0
        self.prompt_tokens = 0
        self.completion_tokens = 0
        self.total_cost_usd = 0.0
        
        # Hardcoded pricing for frontier models (per 1k tokens)
        self.pricing_table = {
            "gpt-4o": {"prompt": 0.005, "completion": 0.015},
            "claude-3-5-sonnet": {"prompt": 0.003, "completion": 0.015},
        }

    def on_llm_end(self, response: LLMResult, **kwargs: Any) -> Any:
        """Fires automatically when the LLM finishes generating a response."""
        if not response.llm_output or "token_usage" not in response.llm_output:
            return

        usage = response.llm_output["token_usage"]
        model_name = response.llm_output.get("model_name", "gpt-4o") # default fallback
        
        self.prompt_tokens += usage.get("prompt_tokens", 0)
        self.completion_tokens += usage.get("completion_tokens", 0)
        self.total_tokens += usage.get("total_tokens", 0)

        # Calculate exact fractional cost
        rates = self.pricing_table.get(model_name, self.pricing_table["gpt-4o"])
        cost = (self.prompt_tokens / 1000) * rates["prompt"] + (self.completion_tokens / 1000) * rates["completion"]
        self.total_cost_usd += cost

        # Log to your internal metrics database (e.g., Datadog, Prometheus, Postgres)
        self._flush_to_metrics_db(model_name)

    def _flush_to_metrics_db(self, model_name: str):
        """Simulated metric flush"""
        print(f"[METRICS] Txn: {self.transaction_id} | Model: {model_name} | "
              f"Tokens: {self.total_tokens} | Cost: ${self.total_cost_usd:.5f}")