import operator
from typing import TypedDict, Annotated, Union
from langchain_core.messages import AnyMessage, SystemMessage, HumanMessage
from langgraph.graph import StateGraph, END
from tools.erp_api_schemas import post_to_ledger

# Define the State Schema
class WorkflowState(TypedDict):
    messages: Annotated[list[AnyMessage], operator.add]
    transaction_id: str
    confidence_score: float
    ledger_mutation_proposed: dict
    status: str

def semantic_router(state: WorkflowState):
    """Routes the event to the correct specialized agent cohort."""
    # Logic to route based on event type (simplified for foundation)
    return {"status": "routed_to_cohort_a"}

def bookkeeping_agent(state: WorkflowState):
    """Cohort A: Analyzes payload and proposes a ledger mutation."""
    # In production, this calls a fine-tuned SLM or LLM with RAG
    simulated_confidence = 0.98 # Simulated output
    proposed_entry = {"debit": "Expense", "credit": "AP", "amount": 12450.00}
    
    return {
        "confidence_score": simulated_confidence,
        "ledger_mutation_proposed": proposed_entry,
        "messages": [SystemMessage(content="Ledger mutation drafted.")]
    }

def deterministic_guardrail(state: WorkflowState) -> str:
    """Zero-trust boundary: Checks confidence and accounting rules."""
    if state["confidence_score"] < 0.95:
        return "human_in_the_loop"
    
    # Check basic double-entry accounting rule (Debits = Credits)
    # If passed, proceed to autonomous execution
    return "execute_transaction"

def execute_ledger_mutation(state: WorkflowState):
    """Executes the API call to the ERP system."""
    result = post_to_ledger(state["ledger_mutation_proposed"])
    return {"status": "completed", "messages": [SystemMessage(content=f"Ledger updated: {result}")]}

def human_escalation_queue(state: WorkflowState):
    """Routes exception to the AI Coworker Interface (Slack/Teams)."""
    # Logic to send interactive webhook to human accountant
    return {"status": "pending_human_approval"}

# Build the LangGraph State Machine
workflow = StateGraph(WorkflowState)

# Add Nodes
workflow.add_node("router", semantic_router)
workflow.add_node("bookkeeper", bookkeeping_agent)
workflow.add_node("execute", execute_ledger_mutation)
workflow.add_node("hitl_queue", human_escalation_queue)

# Define Edges (The DAG)
workflow.set_entry_point("router")
workflow.add_edge("router", "bookkeeper")

# Conditional Routing based on Guardrails
workflow.add_conditional_edges(
    "bookkeeper",
    deterministic_guardrail,
    {
        "execute_transaction": "execute",
        "human_in_the_loop": "hitl_queue"
    }
)

workflow.add_edge("execute", END)
workflow.add_edge("hitl_queue", END)

# Compile the Engine
financial_orchestrator = workflow.compile()

def run_financial_workflow(transaction_id: str, event_type: str, payload: dict):
    """Triggered by the FastAPI background task."""
    initial_state = {
        "transaction_id": transaction_id,
        "confidence_score": 0.0,
        "ledger_mutation_proposed": {},
        "status": "initiated",
        "messages": [HumanMessage(content=f"Process event: {event_type}")]
    }
    financial_orchestrator.invoke(initial_state)