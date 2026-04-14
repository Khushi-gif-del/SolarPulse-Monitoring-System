import streamlit as st

def render_chatbot(site_name, health_score, health_status, risk_level, maintenance_status, gen_df, inv_df):
    """
    SolarPulse AI Chatbot Interface
    """
    st.markdown("""
    <style>
    .chat-message {
        padding: 15px;
        border-radius: 10px;
        margin: 10px 0;
        background: #f8f9fa;
        border-left: 4px solid #ff8000;
    }
    .chat-input {
        border: 1px solid #e2e8f0;
        border-radius: 8px;
        padding: 15px;
    }
    </style>
    """, unsafe_allow_html=True)
    
    # Initialize chat history
    if "chat_history" not in st.session_state:
        st.session_state["chat_history"] = []
    
    # Display chat history
    for message in st.session_state["chat_history"]:
        if message["role"] == "user":
            st.markdown(f"""
            <div class='chat-message' style='background: #e3f2fd; border-left-color: #1976d2;'>
                <strong>👤 You:</strong> {message["content"]}
            </div>
            """, unsafe_allow_html=True)
        else:
            st.markdown(f"""
            <div class='chat-message'>
                <strong>🤖 SolarPulse AI:</strong> {message["content"]}
            </div>
            """, unsafe_allow_html=True)
    
    # Chat input
    user_input = st.text_input(
        "Ask about your solar plant...",
        key="chat_input",
        placeholder="e.g., What is today's generation?"
    )
    
    if st.button("Send", key="send_chat"):
        if user_input:
            # Add user message
            st.session_state["chat_history"].append({
                "role": "user",
                "content": user_input
            })
            
            # Generate AI response (simplified rules-based)
            response = generate_response(user_input.lower(), site_name, health_score, gen_df)
            
            # Add AI response
            st.session_state["chat_history"].append({
                "role": "assistant",
                "content": response
            })
            
            st.rerun()
    
    # Clear chat button
    if st.button("🗑️ Clear Chat"):
        st.session_state["chat_history"] = []
        st.rerun()

def generate_response(query, site_name, health_score, gen_df):
    """
    Generate chatbot responses based on query
    """
    if "generation" in query or "energy" in query:
        if not gen_df.empty:
            total = gen_df["actual_generation_kwh"].sum()
            return f"📊 **{site_name}** has generated **{total:.2f} kWh** total. Current health score: {health_score}%"
        else:
            return "No generation data available yet."
    
    elif "health" in query or "status" in query:
        if health_score >= 80:
            return f"✅ System is **Healthy** with {health_score}% performance score!"
        elif health_score >= 60:
            return f"⚠️ System needs attention. Health score: {health_score}%"
        else:
            return f"🚨 System requires immediate maintenance! Health score: {health_score}%"
    
    elif "maintenance" in query:
        return "🔧 Next scheduled maintenance: Check inverter filters and panel cleaning. Contact support for details."
    
    elif "risk" in query:
        return "📈 Current risk level is LOW. System operating within normal parameters."
    
    else:
        return "🤔 I can help with generation data, health status, maintenance schedules, and risk analysis. Try asking about these topics!"