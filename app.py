import io
import streamlit as st
import os
import json
from pathlib import Path

from google import genai
from ddgs import DDGS
from memory import save_memory, get_memories
from pypdf import PdfReader
from streamlit_mic_recorder import speech_to_text
from gtts import gTTS


# ==========================================
# PAGE SETTINGS
# ==========================================

st.set_page_config(
    page_title="My AI Assistant",
    page_icon="🤖",
    layout="wide"
)


# ==========================================
# CUSTOM DESIGN
# ==========================================

st.markdown("""
<style>

.stApp {
    background: linear-gradient(135deg, #080c20, #111633);
    color: white;
}

[data-testid="stSidebar"] {
    background: linear-gradient(180deg, #17143b, #10152e);
    border-right: 1px solid #37316e;
}

[data-testid="stSidebar"] * {
    color: #ffffff;
}

h1, h2, h3 {
    color: #ffffff !important;
}

p, label {
    color: #e1e5ff;
}

.stButton > button {
    background: linear-gradient(90deg, #6338e8, #874bff);
    color: white;
    border: none;
    border-radius: 12px;
    padding: 10px 20px;
    font-weight: bold;
}

.stButton > button:hover {
    background: linear-gradient(90deg, #8055ff, #a36aff);
    color: white;
    border: 1px solid #b69aff;
}

.stTextInput input,
.stTextArea textarea {
    background-color: #1c2445;
    color: white;
    border: 1px solid #6552ba;
    border-radius: 10px;
}

[data-testid="stChatMessage"] {
    background-color: #1c2445;
    border: 1px solid #343d68;
    border-radius: 15px;
    padding: 15px;
}

.feature-card {
    background: linear-gradient(135deg, #1c2445, #292653);
    padding: 22px;
    border-radius: 16px;
    border: 1px solid #414078;
    text-align: center;
    min-height: 115px;
}

.feature-icon {
    font-size: 30px;
}

.feature-title {
    font-size: 17px;
    font-weight: bold;
    color: white;
}

.welcome {
    background: linear-gradient(120deg, #27215e, #472d91);
    padding: 28px;
    border-radius: 18px;
    border: 1px solid #7959d9;
    margin-bottom: 20px;
}

.small-text {
    color: #c7c9ec;
}

hr {
    border-color: #34345f;
}

</style>
""", unsafe_allow_html=True)


# ==========================================
# GEMINI CONNECTION
# ==========================================

api_key = st.secrets.get(
    "GEMINI_API_KEY",
    os.getenv("GEMINI_API_KEY", "")
)

if not api_key:
    st.error(
        "Gemini API key not found. "
        "Add GEMINI_API_KEY in Streamlit Secrets."
    )
    st.stop()

client = genai.Client(api_key=api_key)


# ==========================================
# SESSION STATE
# ==========================================

defaults = {
    "messages": [],
    "last_voice_text": "",
    "latest_answer": "",
    "pdf_text": "",
    "pdf_name": "",
    "search_results": ""
}

for key, value in defaults.items():
    if key not in st.session_state:
        st.session_state[key] = value


# ==========================================
# FILE STORAGE
# ==========================================

BASE_DIR = Path(__file__).parent
TASK_FILE = BASE_DIR / "tasks.json"


def load_tasks():
    try:
        if TASK_FILE.exists():
            with open(TASK_FILE, "r", encoding="utf-8") as file:
                data = json.load(file)
                return data if isinstance(data, list) else []
    except (OSError, json.JSONDecodeError):
        pass

    return []


def save_tasks(tasks):
    with open(TASK_FILE, "w", encoding="utf-8") as file:
        json.dump(tasks, file, indent=4)


# ==========================================
# WEB SEARCH
# ==========================================

def web_search(query):
    try:
        results = DDGS().text(
            query,
            max_results=5
        )

        if not results:
            return "No search results found."

        output = ""

        for result in results:
            output += (
                f"\n### {result.get('title', '')}\n"
                f"{result.get('body', '')}\n\n"
                f"[Read more]({result.get('href', '')})\n\n"
            )

        return output

    except Exception as error:
        return f"Web search error: {error}"


# ==========================================
# VOICE OUTPUT
# ==========================================

def speak_answer(answer):
    try:
        audio_buffer = io.BytesIO()

        tts = gTTS(
            text=str(answer),
            lang="en"
        )

        tts.write_to_fp(audio_buffer)
        audio_buffer.seek(0)

        st.audio(
            audio_buffer,
            format="audio/mp3"
        )

    except Exception as error:
        st.error(f"Voice output error: {error}")


# ==========================================
# SIDEBAR
# ==========================================

with st.sidebar:

    st.markdown(
        "<h1 style='text-align:center;'>🤖 My AI</h1>",
        unsafe_allow_html=True
    )

    st.markdown(
        "<p style='text-align:center;'>"
        "Your Personal AI Assistant 💜"
        "</p>",
        unsafe_allow_html=True
    )

    st.divider()

    page = st.radio(
        "NAVIGATION",
        [
            "💬 AI Chat Assistant",
            "📚 PDF Reader",
            "🌐 Web Search",
            "📅 Daily Tasks",
            "🧠 Personal Memory"
        ]
    )

    st.divider()

    st.markdown("### ⚙️ AI Settings")

    ai_choice = st.selectbox(
        "AI Model",
        ["Gemini Cloud"]
    )

    study_mode = st.selectbox(
        "Assistant Mode",
        [
            "General Assistant",
            "Study Assistant",
            "Coding Assistant"
        ]
    )

    st.divider()

    st.markdown(
        "<div style='text-align:center;'>"
        "✨ Powered by Google Gemini"
        "</div>",
        unsafe_allow_html=True
    )


# ==========================================
# WELCOME HEADER
# ==========================================

st.markdown("""
<div class="welcome">
    <h1>✨ Welcome to My AI!</h1>
    <h3>Ask anything, get help, learn and be productive! 🚀</h3>
    <p class="small-text">
        Your smart personal AI companion.
    </p>
</div>
""", unsafe_allow_html=True)


# ==========================================
# FEATURE CARDS
# ==========================================

col1, col2, col3, col4 = st.columns(4)

features = [
    ("⚡", "Fast Responses"),
    ("🛡️", "Smart & Helpful"),
    ("💜", "Personal Assistant"),
    ("⭐", "Powered by Gemini")
]

for col, (icon, title) in zip(
    [col1, col2, col3, col4],
    features
):
    with col:
        st.markdown(
            f"""
            <div class="feature-card">
                <div class="feature-icon">{icon}</div>
                <div class="feature-title">{title}</div>
            </div>
            """,
            unsafe_allow_html=True
        )


st.divider()


# ==========================================
# PDF READER
# ==========================================

if page == "📚 PDF Reader":

    st.header("📚 PDF Reader")

    st.write(
        "Upload your PDF and ask My AI questions about it."
    )

    uploaded_file = st.file_uploader(
        "Choose a PDF file",
        type=["pdf"]
    )

    if uploaded_file:

        try:
            reader = PdfReader(uploaded_file)

            extracted_text = "\n".join(
                page.extract_text() or ""
                for page in reader.pages
            )

            st.session_state.pdf_text = extracted_text
            st.session_state.pdf_name = uploaded_file.name

            st.success("PDF uploaded successfully!")

            st.write("File:", uploaded_file.name)
            st.write("Total pages:", len(reader.pages))

            if not extracted_text.strip():
                st.warning(
                    "No readable text found in this PDF."
                )
            else:
                st.info(
                    "PDF is ready! Open AI Chat Assistant "
                    "and ask questions about your PDF."
                )

        except Exception as error:
            st.error(f"PDF error: {error}")

    if st.session_state.pdf_name:
        st.write(
            "Current PDF:",
            st.session_state.pdf_name
        )


# ==========================================
# WEB SEARCH
# ==========================================

elif page == "🌐 Web Search":

    st.header("🌐 Web Search")

    st.write(
        "Search the internet using DuckDuckGo."
    )

    search_query = st.text_input(
        "What do you want to search?"
    )

    if st.button("🔍 Search Web"):

        if search_query.strip():

            with st.spinner("Searching the web..."):

                st.session_state.search_results = web_search(
                    search_query
                )

        else:
            st.warning("Enter a search query.")

    if st.session_state.search_results:
        st.markdown(st.session_state.search_results)


# ==========================================
# DAILY TASKS
# ==========================================

elif page == "📅 Daily Tasks":

    st.header("📅 My Daily Tasks")

    tasks = load_tasks()

    new_task = st.text_input(
        "Enter a new task",
        key="new_task"
    )

    if st.button("➕ Add Task"):

        if new_task.strip():

            tasks.append({
                "task": new_task.strip(),
                "completed": False
            })

            save_tasks(tasks)

            st.success("Task added!")
            st.rerun()

        else:
            st.warning("Enter a task first.")

    st.divider()

    if not tasks:
        st.info("No tasks yet. Add your first task!")

    for i, task in enumerate(tasks):

        col1, col2 = st.columns([4, 1])

        with col1:

            completed = st.checkbox(
                task["task"],
                value=task["completed"],
                key=f"task_{i}"
            )

            if completed != task["completed"]:

                tasks[i]["completed"] = completed
                save_tasks(tasks)
                st.rerun()

        with col2:

            if st.button(
                "🗑️",
                key=f"delete_{i}"
            ):

                tasks.pop(i)
                save_tasks(tasks)
                st.rerun()


# ==========================================
# PERSONAL MEMORY
# ==========================================

elif page == "🧠 Personal Memory":

    st.header("🧠 My Personal Memory")

    st.write(
        "Information saved by you will appear here."
    )

    try:

        memories = get_memories()

        if memories:

            for i, item in enumerate(memories, 1):
                st.markdown(
                    f"""
                    <div class="feature-card"
                         style="text-align:left; margin-bottom:10px;">
                        📌 <b>Memory {i}</b><br>
                        {item}
                    </div>
                    """,
                    unsafe_allow_html=True
                )

        else:
            st.info("No memories saved yet.")

        st.caption(
            "To save a memory, open AI Chat and type "
            "'Remember: your information'."
        )

    except Exception as error:
        st.error(f"Memory error: {error}")


# ==========================================
# AI CHAT ASSISTANT
# ==========================================

elif page == "💬 AI Chat Assistant":

    st.header("💬 Chat with My AI")

    st.caption(
        f"Current mode: {study_mode}"
    )

    if st.session_state.pdf_name:
        st.info(
            f"📄 PDF available: {st.session_state.pdf_name}"
        )

    # DISPLAY CHAT HISTORY

    for message in st.session_state.messages:

        with st.chat_message(message["role"]):
            st.markdown(message["content"])


    # VOICE INPUT

    voice_text = speech_to_text(
        language="en",
        start_prompt="🎤 Start voice input",
        stop_prompt="⏹️ Stop recording",
        key="voice_input"
    )

    prompt = st.chat_input(
        "Ask My AI anything..."
    )

    if (
        voice_text
        and voice_text != st.session_state.last_voice_text
    ):

        prompt = voice_text

        st.session_state.last_voice_text = voice_text


    # PROCESS QUESTION

    if prompt:

        st.session_state.messages.append({
            "role": "user",
            "content": prompt
        })

        with st.chat_message("user"):
            st.markdown(prompt)

        with st.chat_message("assistant"):

            with st.spinner("My AI is thinking..."):

                try:

                    command = prompt.lower().strip()

                    # SAVE MEMORY

                    if command.startswith("remember:"):

                        information = prompt[
                            len("remember:"):
                        ].strip()

                        if information:

                            save_memory(information)

                            answer = (
                                "I've saved that information "
                                "in my memory! 💜"
                            )

                        else:
                            answer = (
                                "Please tell me what to remember."
                            )


                    # ADD TASK

                    elif command.startswith("add task:"):

                        task_name = prompt[
                            len("add task:"):
                        ].strip()

                        if task_name:

                            tasks = load_tasks()

                            tasks.append({
                                "task": task_name,
                                "completed": False
                            })

                            save_tasks(tasks)

                            answer = f"Task added: {task_name}"

                        else:
                            answer = "Please enter a task name."


                    # SHOW PENDING TASKS

                    elif command in [
                        "show pending tasks",
                        "show my pending tasks"
                    ]:

                        pending = [
                            t["task"]
                            for t in load_tasks()
                            if not t["completed"]
                        ]

                        answer = (
                            "Your pending tasks:\n"
                            + "\n".join(
                                f"- {task}" for task in pending
                            )
                            if pending
                            else "You have no pending tasks!"
                        )


                    # SHOW COMPLETED TASKS

                    elif command in [
                        "show completed tasks",
                        "show my completed tasks"
                    ]:

                        completed = [
                            t["task"]
                            for t in load_tasks()
                            if t["completed"]
                        ]

                        answer = (
                            "Your completed tasks:\n"
                            + "\n".join(
                                f"- {task}" for task in completed
                            )
                            if completed
                            else "You have no completed tasks yet."
                        )


                    # GEMINI AI RESPONSE

                    else:

                        search_context = ""

                        if command.startswith("search:"):

                            query = prompt[
                                len("search:"):
                            ].strip()

                            search_context = web_search(query)


                        memory_context = "\n".join(
                            str(item)
                            for item in get_memories()
                        )

                        document_context = (
                            st.session_state.pdf_text[:12000]
                        )

                        mode_instructions = {

                            "General Assistant":
                                "Answer clearly and helpfully.",

                            "Study Assistant":
                                "Explain in simple student-friendly "
                                "language with examples.",

                            "Coding Assistant":
                                "Explain code step by step and "
                                "provide working examples."
                        }

                        system_prompt = f"""
You are My AI, a helpful personal AI assistant.

Mode: {study_mode}

Instructions:
{mode_instructions[study_mode]}

User memories:
{memory_context}

Uploaded PDF content:
{document_context}

Web search results:
{search_context}

Use the provided PDF and search results when relevant.
Do not invent information.
"""

                        response = client.models.generate_content(
                            model="gemini-3.5-flash-lite",
                            contents=[
                                system_prompt,
                                *[
                                    f"{m['role']}: {m['content']}"
                                    for m in st.session_state.messages[-10:]
                                ]
                            ]
                        )

                        answer = (
                            response.text
                            or "I couldn't generate an answer."
                        )


                    # DISPLAY ANSWER

                    st.markdown(answer)

                    st.session_state.messages.append({
                        "role": "assistant",
                        "content": answer
                    })

                    st.session_state.latest_answer = answer

                except Exception as error:

                    answer = f"Error: {error}"

                    st.error(answer)

                    st.session_state.messages.append({
                        "role": "assistant",
                        "content": answer
                    })

                    st.session_state.latest_answer = answer


    # VOICE OUTPUT

    if st.session_state.latest_answer:

        st.divider()

        if st.button(
            "🔊 Speak Answer",
            key="speak_answer"
        ):

            speak_answer(
                st.session_state.latest_answer
            )


# ==========================================
# FOOTER
# ==========================================

st.divider()

st.markdown(
    """
    <div style="text-align:center; color:#aaa;">
        🤖 My AI Assistant |
        Built with Python, Streamlit and Google Gemini 💜
    </div>
    """,
    unsafe_allow_html=True
)
