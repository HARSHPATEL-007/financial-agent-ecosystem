import asyncio
from langchain_openai import ChatOpenAI
from langchain_core.prompts import PromptTemplate
from typing import Dict, Any

class GroundednessEvaluator:
    def __init__(self):
        # We use a fast, cheap model (like GPT-4o-mini) to evaluate the primary model
        self.eval_llm = ChatOpenAI(model="gpt-4o-mini", temperature=0.0)
        
        self.eval_prompt = PromptTemplate(
            input_variables=["source_document", "agent_output"],
            template=(
                "You are an audit evaluation agent. Your job is to check for 'Hallucinations'.\n"
                "Compare the raw SOURCE DOCUMENT with the AGENT OUTPUT.\n"
                "1. Are there any numbers in the output that do NOT exist in the source or cannot be mathematically derived from it?\n"
                "2. Are there any vendor names or entities completely invented?\n\n"
                "SOURCE DOCUMENT:\n{source_document}\n\n"
                "AGENT OUTPUT:\n{agent_output}\n\n"
                "Respond strictly with 'PASS' if grounded, or 'FAIL: [Reason]' if hallucinated."
            )
        )
        self.eval_chain = self.eval_prompt | self.eval_llm

    async def evaluate_transaction_async(self, transaction_id: str, source_text: str, agent_output: Dict[str, Any]):
        """Runs the evaluation in the background without blocking the main event loop."""
        try:
            result = await self.eval_chain.ainvoke({
                "source_document": source_text,
                "agent_output": str(agent_output)
            })
            
            eval_score = result.content.strip()
            
            if eval_score.startswith("FAIL"):
                print(f"[ALERT] Hallucination Detected in {transaction_id}! Reason: {eval_score}")
                # In production: Trigger a Slack alert, PagerDuty, or flag the DB record
                self._trigger_incident_response(transaction_id, eval_score)
            else:
                print(f"[EVAL] Transaction {transaction_id} passed groundedness check.")
                
        except Exception as e:
            print(f"[LLMOps] Evaluation failed to run for {transaction_id}: {str(e)}")

    def _trigger_incident_response(self, transaction_id: str, reason: str):
        """Simulated Incident Response"""
        pass

# Global instance for background tasks
hallucination_auditor = GroundednessEvaluator()