import json
from langchain_openai import ChatOpenAI
from langchain_core.messages import SystemMessage, HumanMessage, ToolMessage
from langchain_core.tools import tool
from ux_layer.hitl_queue import hitl_queue
from shared_memory.graph_db_client import financial_graph

# --- Define the Agent's Tools ---

@tool
def fetch_inbox() -> str:
    """Fetches the current list of accounting exceptions requiring human review."""
    queue = hitl_queue.get_pending_queue()
    if not queue:
        return "The inbox is zero. No pending exceptions."
    return json.dumps(queue, indent=2)

@tool
def approve_transaction(transaction_id: str, notes: str) -> str:
    """Approves a pending transaction and pushes it to the ERP."""
    return hitl_queue.resolve_exception(transaction_id, approved=True, human_notes=notes)

@tool
def query_vendor_context(vendor_name: str) -> str:
    """Queries the Financial Knowledge Graph for vendor policies and SOX limits."""
    context = financial_graph.get_vendor_and_entity_context(vendor_name, "ENT-001")
    return json.dumps(context, indent=2)

# --- Define the Agent ---

class ControlRoomAgent:
    def __init__(self):
        # Bind the specialized tools to a frontier model
        self.llm = ChatOpenAI(model="gpt-4o", temperature=0.2)
        self.tools = [fetch_inbox, approve_transaction, query_vendor_context]
        self.agent = self.llm.bind_tools(self.tools)
        
        self.system_prompt = SystemMessage(content=(
            "You are the Solo CFO and Conversational Interface for an Autonomous Accounting Ecosystem. "
            "Your job is to assist the human accountant. "
            "You can fetch exceptions from their inbox, approve transactions on their behalf, "
            "and query the knowledge graph for contextual data. "
            "Always be concise, professional, and transparent about what actions you are taking."
        ))

    async def process_user_query(self, user_input: str, chat_history: list = None) -> str:
        """
        Processes a natural language query, executes tools if necessary, 
        and returns the final response to the UI.
        """
        messages = [self.system_prompt]
        if chat_history:
            messages.extend(chat_history)
            
        messages.append(HumanMessage(content=user_input))

        # First Pass: Let the LLM decide if it needs to call a tool
        response = await self.agent.ainvoke(messages)
        
        if not response.tool_calls:
            # No tools needed, return conversational response
            return response.content
            
        # Second Pass: Execute the tools requested by the LLM
        messages.append(response)
        for tool_call in response.tool_calls:
            tool_name = tool_call["name"]
            tool_args = tool_call["args"]
            
            # Map the tool name to the actual Python function
            selected_tool = next(t for t in self.tools if t.name == tool_name)
            tool_output = selected_tool.invoke(tool_args)
            
            # Append the tool's result to the message chain
            messages.append(ToolMessage(content=str(tool_output), tool_call_id=tool_call["id"]))
            
        # Final Pass: Generate the user-friendly response based on tool outputs
        final_response = await self.agent.ainvoke(messages)
        return final_response.content