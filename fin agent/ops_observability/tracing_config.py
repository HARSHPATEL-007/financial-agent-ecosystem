import os
from contextlib import contextmanager
from langchain_core.tracers.context import tracing_v2_enabled

def configure_llmops(environment: str = "production", tenant_id: str = "system"):
    """
    Injects LangSmith environment variables dynamically to separate 
    tracing projects by environment and client tenant.
    """
    os.environ["LANGCHAIN_TRACING_V2"] = "true"
    os.environ["LANGCHAIN_ENDPOINT"] = "https://api.smith.langchain.com"
    os.environ["LANGCHAIN_API_KEY"] = os.getenv("LANGSMITH_API_KEY", "your-api-key")
    
    # Dynamically name the project so you can filter dashboards by tenant
    project_name = f"fin_nervous_system_{environment}_{tenant_id}"
    os.environ["LANGCHAIN_PROJECT"] = project_name
    
    print(f"[LLMOps] Tracing enabled for project: {project_name}")

@contextmanager
def trace_transaction(transaction_id: str):
    """
    Context manager to tag specific financial transaction IDs to LangSmith traces.
    Allows you to search LangSmith for 'txn_894' and see the exact LLM thoughts.
    """
    with tracing_v2_enabled(project_name=os.environ.get("LANGCHAIN_PROJECT"), tags=[transaction_id]) as cb:
        yield cb