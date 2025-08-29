import streamlit as st
import requests
from datetime import datetime

BASE_URL = "http://127.0.0.1:8000"

st.set_page_config(page_title="ChatGPT Clone", layout="wide")

# -----------------------
# Helpers
# -----------------------
def auth_headers():
    token = st.session_state.get("token")
    return {"Authorization": f"Bearer {token}"} if token else {}

def refresh_sessions():
    """Fetch sessions from backend and store in session_state."""
    try:
        res = requests.get(f"{BASE_URL}/chat/sessions", headers=auth_headers(), timeout=10)
        if res.status_code == 200:
            st.session_state.sessions = res.json().get("sessions", [])
        else:
            st.session_state.sessions = []
    except Exception:
        st.session_state.sessions = []

def load_chats_for_session(session_id: int):
    """Load chats for a session from backend and put into messages_by_session."""
    try:
        res = requests.get(f"{BASE_URL}/chat/sessions/{session_id}/chats", headers=auth_headers(), timeout=10)
        if res.status_code == 200:
            chats = res.json().get("chats", [])
            msgs = []
            for c in chats:
                role = "user" if c.get("sender") == "user" else "assistant"
                msgs.append({"role": role, "content": c.get("message", ""), "timestamp": c.get("timestamp")})
            st.session_state["messages_by_session"][str(session_id)] = msgs
        else:
            st.session_state["messages_by_session"][str(session_id)] = []
    except Exception:
        st.session_state["messages_by_session"][str(session_id)] = []

def ensure_session_state():
    if "token" not in st.session_state:
        st.session_state.token = None
    if "sessions" not in st.session_state:
        st.session_state.sessions = []
    if "selected_session" not in st.session_state:
        st.session_state.selected_session = None
    if "messages_by_session" not in st.session_state:
        st.session_state.messages_by_session = {}
    if "ui_last_response" not in st.session_state:
        st.session_state.ui_last_response = None
    # inputs for modes
    if "normal_message" not in st.session_state:
        st.session_state.normal_message = ""
    if "topic_message" not in st.session_state:
        st.session_state.topic_message = ""
    if "rag_query" not in st.session_state:
        st.session_state.rag_query = ""
    if "weather_city" not in st.session_state:
        st.session_state.weather_city = ""

ensure_session_state()

# -----------------------
# Sidebar - Login / Signup
# -----------------------
st.sidebar.title("User Authentication")
auth_option = st.sidebar.radio("Select action:", ["Login", "Signup"])

if auth_option == "Signup":
    username = st.sidebar.text_input("Username", key="signup_username")
    email = st.sidebar.text_input("Email", key="signup_email")
    password = st.sidebar.text_input("Password", type="password", key="signup_password")
    if st.sidebar.button("Sign Up"):
        try:
            res = requests.post(f"{BASE_URL}/auth/signup", json={
                "username": username,
                "email": email,
                "password": password
            }, timeout=10)
            if res.status_code == 201:
                st.sidebar.success("Signup successful! Please login.")
            else:
                err = res.json().get("detail") if res.headers.get("content-type","").find("application/json")!=-1 else res.text
                st.sidebar.error(err)
        except Exception as e:
            st.sidebar.error(f"Signup failed: {e}")

elif auth_option == "Login":
    username = st.sidebar.text_input("Username", key="login_username")
    password = st.sidebar.text_input("Password", type="password", key="login_password")
    if st.sidebar.button("Login"):
        try:
            res = requests.post(f"{BASE_URL}/auth/login", json={
                "username": username,
                "password": password
            }, timeout=10)
            if res.status_code == 200:
                st.session_state.token = res.json()["access_token"]
                st.sidebar.success("Logged in successfully!")
                # refresh sessions after login
                refresh_sessions()
            else:
                err = res.json().get("detail") if res.headers.get("content-type","").find("application/json")!=-1 else res.text
                st.sidebar.error(err)
        except Exception as e:
            st.sidebar.error(f"Login failed: {e}")

# -----------------------
# Sidebar - Session Management
# -----------------------
st.sidebar.markdown("---")
st.sidebar.subheader("Chat Sessions")

if st.session_state.token:
    refresh_sessions()

    # create new chat on click
    if st.sidebar.button("➕ New Chat"):
        try:
            res = requests.post(f"{BASE_URL}/chat/sessions/new", headers=auth_headers(), timeout=10)
            if res.status_code == 200:
                payload = res.json()
                refresh_sessions()
                new_id = payload.get("session_id")
                st.session_state.selected_session = {"session_id": new_id, "session_name": payload.get("session_name"), "created_at": payload.get("created_at")}
                st.session_state["messages_by_session"][str(new_id)] = []
                st.sidebar.success("New chat created!")
            else:
                st.sidebar.error("Failed to create a new chat")
        except Exception as e:
            st.sidebar.error(f"Failed to create new chat: {e}")

    if st.session_state.sessions:
        display_list = []
        for s in st.session_state.sessions:
            name = s.get("session_name")
            if name:
                label = f"{name} ({s.get('created_at', '')[:16]})"
            else:
                label = f"New Chat ({s.get('created_at', '')[:16]})"
            display_list.append(label)

        sel_index = st.sidebar.selectbox(
            "Select a session:",
            range(len(display_list)),
            format_func=lambda i: display_list[i]
        )
        st.session_state.selected_session = st.session_state.sessions[sel_index]
        sid = str(st.session_state.selected_session["session_id"])
        if sid not in st.session_state["messages_by_session"]:
            load_chats_for_session(st.session_state.selected_session["session_id"])
    else:
        st.sidebar.info("No previous sessions found.")
else:
    st.sidebar.info("Login to manage sessions.")

# -----------------------
# Main Chat Interface
# -----------------------
if st.session_state.token:
    st.title("ChatGPT Clone")

    sel = st.session_state.get("selected_session")

    st.markdown("---")

    # INPUT first (so users see this at top)
    chat_mode = st.radio("Select Chat Mode:", ["Normal", "Topic", "RAG", "Weather"])

    # NORMAL mode input + send
    if chat_mode == "Normal":
        # Use a multi-line text area for message entry (keeps your original style)
        st.session_state.normal_message = st.text_area("Enter your message:", st.session_state.normal_message, key="normal_input")
        if st.button("Send Normal Chat"):
            text = st.session_state.normal_message.strip()
            if not text:
                st.warning("Please enter a message.")
            else:
                data = {"message": text}
                if sel:
                    data["session_id"] = sel["session_id"]
                try:
                    res = requests.post(f"{BASE_URL}/chat/normal", data=data, headers=auth_headers(), timeout=30)
                    if res.status_code == 200:
                        payload = res.json()
                        reply = payload.get("response", "")
                        returned_sid = payload.get("session_id")
                        returned_name = payload.get("session_name")

                        # If backend created or renamed session, refresh and select it
                        if returned_sid:
                            refresh_sessions()
                            # select the returned session if present in sessions list
                            for s in st.session_state.sessions:
                                if s["session_id"] == returned_sid:
                                    st.session_state.selected_session = s
                                    # update session_name locally if provided
                                    if returned_name:
                                        st.session_state.selected_session["session_name"] = returned_name
                                    break
                            # ensure messages map exists
                            st.session_state["messages_by_session"].setdefault(str(returned_sid), [])

                        # append messages to the selected session (choose returned_sid or currently selected)
                        target_sid = str(returned_sid or (sel["session_id"] if sel else None))
                        if target_sid:
                            st.session_state["messages_by_session"].setdefault(target_sid, [])
                            st.session_state["messages_by_session"][target_sid].append({"role": "user", "content": text})
                            st.session_state["messages_by_session"][target_sid].append({"role": "assistant", "content": reply})

                            # clear input
                            st.session_state.normal_message = ""

                            # >>> Show immediate response <<<
                            st.markdown(reply)
                        else:
                            st.error("No session available to append chat.")
                    else:
                        st.error(f"Error: {res.text}")
                except Exception as e:
                    st.error(f"Failed to send message: {e}")

    # TOPIC mode
    if chat_mode == "Topic":
        topic = st.selectbox("Choose Topic:", ["science", "sports", "history"])
        st.session_state.topic_message = st.text_area("Enter your message:", st.session_state.topic_message, key="topic_input")
        if st.button("Send Topic Chat"):
            text = st.session_state.topic_message.strip()
            if not text:
                st.warning("Enter a message.")
            else:
                data = {"query": text, "topic": topic}
                if sel:
                    data["session_id"] = sel["session_id"]
                try:
                    res = requests.post(f"{BASE_URL}/chat/topic", data=data, headers=auth_headers(), timeout=30)
                    if res.status_code == 200:
                        payload = res.json()
                        reply = payload.get("response", "")
                        returned_sid = payload.get("session_id")
                        returned_name = payload.get("session_name")

                        if returned_sid:
                            refresh_sessions()
                            for s in st.session_state.sessions:
                                if s["session_id"] == returned_sid:
                                    st.session_state.selected_session = s
                                    if returned_name:
                                        st.session_state.selected_session["session_name"] = returned_name
                                    break
                            st.session_state["messages_by_session"].setdefault(str(returned_sid), [])

                        target_sid = str(returned_sid or (sel["session_id"] if sel else None))
                        if target_sid:
                            st.session_state["messages_by_session"].setdefault(target_sid, [])
                            st.session_state["messages_by_session"][target_sid].append({"role": "user", "content": text})
                            st.session_state["messages_by_session"][target_sid].append({"role": "assistant", "content": reply})
                            st.session_state.topic_message = ""

                            # >>> Show immediate response <<<
                            st.markdown(reply)
                        else:
                            st.error("No session available to append chat.")
                    else:
                        st.error(f"Error: {res.text}")
                except Exception as e:
                    st.error(f"Failed to send topic chat: {e}")

    # RAG mode (upload + query)
    if chat_mode == "RAG":
        st.subheader("Upload Document")
        uploaded_file = st.file_uploader("Choose a file to upload", type=["txt", "pdf"])
        if uploaded_file is not None:
            file_bytes = uploaded_file.read()
            files = {"file": (uploaded_file.name, file_bytes)}
            data = {}
            if sel:
                data["session_id"] = sel["session_id"]
            try:
                res = requests.post(f"{BASE_URL}/chat/rag/upload", files=files, data=data, headers=auth_headers(), timeout=30)
                if res.status_code == 200:
                    st.success("Document uploaded successfully!")
                else:
                    st.error(res.text)
            except Exception as e:
                st.error(f"Upload failed: {e}")

        st.session_state.rag_query = st.text_area("Ask a question based on uploaded documents:", st.session_state.rag_query, key="rag_input")
        if st.button("Send RAG Query"):
            text = st.session_state.rag_query.strip()
            if not text:
                st.warning("Enter a query.")
            else:
                data = {"query": text}
                if sel:
                    data["session_id"] = sel["session_id"]
                try:
                    res = requests.post(f"{BASE_URL}/chat/rag/query", data=data, headers=auth_headers(), timeout=30)
                    if res.status_code == 200:
                        payload = res.json()
                        reply = payload.get("response", "")
                        returned_sid = payload.get("session_id")
                        returned_name = payload.get("session_name")

                        if returned_sid:
                            refresh_sessions()
                            for s in st.session_state.sessions:
                                if s["session_id"] == returned_sid:
                                    st.session_state.selected_session = s
                                    if returned_name:
                                        st.session_state.selected_session["session_name"] = returned_name
                                    break
                            st.session_state["messages_by_session"].setdefault(str(returned_sid), [])

                        target_sid = str(returned_sid or (sel["session_id"] if sel else None))
                        if target_sid:
                            st.session_state["messages_by_session"].setdefault(target_sid, [])
                            st.session_state["messages_by_session"][target_sid].append({"role": "user", "content": text})
                            st.session_state["messages_by_session"][target_sid].append({"role": "assistant", "content": reply})
                            st.session_state.rag_query = ""

                            # >>> Show immediate response <<<
                            st.markdown(reply)
                        else:
                            st.error("No session available to append chat.")
                    else:
                        st.error(res.text)
                except Exception as e:
                    st.error(f"RAG query failed: {e}")

    # WEATHER mode
    if chat_mode == "Weather":
        st.session_state.weather_city = st.text_input("Enter city name:", st.session_state.weather_city, key="weather_input")
        if st.button("Get Weather"):
            city = st.session_state.weather_city.strip()
            if not city:
                st.warning("Enter a city.")
            else:
                data = {"city": city}
                if sel:
                    data["session_id"] = sel["session_id"]
                try:
                    res = requests.post(f"{BASE_URL}/chat/weather", data=data, headers=auth_headers(), timeout=30)
                    if res.status_code == 200:
                        payload = res.json()
                        reply = payload.get("response", "")
                        returned_sid = payload.get("session_id")
                        returned_name = payload.get("session_name")

                        if returned_sid:
                            refresh_sessions()
                            for s in st.session_state.sessions:
                                if s["session_id"] == returned_sid:
                                    st.session_state.selected_session = s
                                    if returned_name:
                                        st.session_state.selected_session["session_name"] = returned_name
                                    break
                            st.session_state["messages_by_session"].setdefault(str(returned_sid), [])

                        target_sid = str(returned_sid or (sel["session_id"] if sel else None))
                        if target_sid:
                            st.session_state["messages_by_session"].setdefault(target_sid, [])
                            st.session_state["messages_by_session"][target_sid].append({"role": "assistant", "content": reply})
                            st.session_state.weather_city = ""

                            # >>> Show immediate response <<<
                            st.markdown(reply)
                        else:
                            st.error("No session available to append chat.")
                    else:
                        st.error(res.text)
                except Exception as e:
                    st.error(f"Weather API failed: {e}")

    # -----------------------
    # Chat History on Demand (uses sidebar selection)
    # -----------------------
    if sel:
        if st.button("Show Chat History"):
            try:
                res = requests.get(
                    f"{BASE_URL}/chat/sessions/{sel['session_id']}/chats",
                    headers={"Authorization": f"Bearer {st.session_state['token']}"}
                )
                if res.status_code == 200:
                    chats = res.json().get("chats", [])
                    st.markdown(f"### Chat History - {sel.get('session_name') or 'Unnamed'}")
                    for chat in chats:
                        if chat["sender"] == "user":
                            st.markdown(f"**You:** {chat['message']}")
                        else:
                            st.markdown(f"**AI:** {chat['message']}")
                else:
                    st.error(res.text)
            except Exception as e:
                st.error(f"Error fetching chat history: {e}")




else:
    st.title("ChatGPT Clone (Please log in)")
    st.info("Login from the sidebar to start chatting.")
