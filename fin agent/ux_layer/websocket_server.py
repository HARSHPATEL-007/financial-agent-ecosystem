from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from ux_layer.conversational_agent import ControlRoomAgent

app = FastAPI(title="Control Room UX Layer API")
cfo_agent = ControlRoomAgent()

@app.websocket("/ws/control-room")
async def websocket_endpoint(websocket: WebSocket):
    """
    Establishes a persistent, real-time connection between the React frontend 
    and the Solo CFO Agent.
    """
    await websocket.accept()
    chat_history = []
    
    # Send welcome message
    await websocket.send_json({
        "type": "message",
        "sender": "agent",
        "content": "Good morning. I am your Solo CFO Agent. I have monitored the overnight batch processing. How can I assist you today?"
    })

    try:
        while True:
            # Wait for user input from the frontend UI
            data = await websocket.receive_json()
            user_text = data.get("content", "")
            
            # Acknowledge receipt (e.g., show "Agent is typing..." in UI)
            await websocket.send_json({"type": "status", "content": "typing..."})
            
            # Process the query through our tool-calling agent
            agent_reply = await cfo_agent.process_user_query(user_text, chat_history)
            
            # Update memory state (simplified for blueprint)
            chat_history.append(HumanMessage(content=user_text))
            chat_history.append(SystemMessage(content=agent_reply)) # Keep history short in memory
            
            # Send the final response back to the UI
            await websocket.send_json({
                "type": "message",
                "sender": "agent",
                "content": agent_reply
            })
            
    except WebSocketDisconnect:
        print("[UX LAYER] Client disconnected from Control Room.")