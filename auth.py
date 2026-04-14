import streamlit as st

def initialize_auth_db():
    """Initializes the user database in the session state."""
    if "users_db" not in st.session_state:
        # In a real-world scenario, this would be a connection to a secure database.
        st.session_state["users_db"] = {"admin": "solar123"}

def render_login_form():
    """Renders the login form and handles authentication logic."""
    st.markdown("<h1 style='text-align: center; color: #002B5B;'>SolarPulse AI Login</h1>", unsafe_allow_html=True)
    
    with st.form("login_form"):
        username = st.text_input("Username", placeholder="Enter your username")
        password = st.text_input("Password", type="password", placeholder="Enter your password")
        submitted = st.form_submit_button("Login")

        if submitted:
            users_db = st.session_state.get("users_db", {})
            if username in users_db and users_db[username] == password:
                st.session_state["authenticated"] = True
                st.session_state["username"] = username
                st.rerun()
            else:
                st.error("Invalid username or password.")
    
    # Simple signup link (can be expanded later)
    st.info("Don't have an account? For now, use admin/solar123 to explore.")

def render_logout_button():
    """Renders a logout button in the sidebar."""
    if st.sidebar.button("Logout"):
        st.session_state["authenticated"] = False
        st.session_state["username"] = ""
        st.rerun()