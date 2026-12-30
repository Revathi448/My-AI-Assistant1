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


# ==================================
# PAGE SETTINGS
# ==================================

st.set_page_config(
    page_title="My AI Assistant",
    page_icon="🤖",
    layout="wide"
)

st.title("🤖 My AI")
st.caption("Your Personal AI Assistant")


# ==================================
# GEMINI CONNECTION
# ==================================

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


# ==================================
# SESSION STATE
# ==================================

if "messages" not in st.session_state:
    st.session_state.messages = []

if "last_voice_text" not in st.session_state:
    st.session_state.last_voice_text = ""

if "latest_answer" not in st.session_state:
    st.session_state.latest_answer = ""


# ==================================
# MODEL AND MODE
# ==================================

st.sidebar.subheader("⚙️ AI Settings")

ai_choice = st.sidebar.selectbox(
    "Choose AI Model",
    ["Gemini Cloud"]
)

study_mode = st.selectbox(
    "Choose Assistant Mode",
    [
        "General Assistant",
        "Study Assistant",
        "Coding Assistant"
    ]
)


# ==================================
# TASK STORAGE
# ==================================

TASK_FILE = Path(__file__).parent / "tasks.json"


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


# ==================================
# WEB SEARCH
# ==================================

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
                f"\nTitle: {result.get('title', '')}\n"
                f"Summary: {result.get('body', '')}\n"
                f"Link: {result.get('href', '')}\n"
            )

        return output

    except Exception as error:
        return f"Web search error: {error}"


# ==================================
# VOICE OUTPUT
# ==================================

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
        st.error(
            f"Voice output error: {error}"
        )


# ==================================
# PDF UPLOAD
# ==================================

st.divider()
st.subheader("📚 Upload PDF")

uploaded_file = st.file_uploader(
    "Choose a PDF file",
    type=["pdf"]
)

pdf_text = ""

if uploaded_file:
    try:
        reader = PdfReader(uploaded_file)

        pdf_text = "\n".join(
            page.extract_text() or ""
            for page in reader.pages
        )

        st.success("PDF uploaded successfully!")

        st.write(
            "Total pages:",
            len(reader.pages)
        )

        if not pdf_text.strip():
            st.warning(
                "No readable text found in this PDF."
            )

    except Exception as error:
        st.error(f"PDF error: {error}")


# ==================================
# PERSONAL MEMORY
# ==================================

st.divider()
st.subheader("🧠 My Personal Memory")

try:
    memories = get_memories()

    for item in memories:
        st.write("📌", item)

    if not memories:
        st.info(
            "No memories saved yet. Type Remember: in chat."
        )

except Exception as error:
    st.warning(f"Memory error: {error}")


# ==================================
# DAILY TASK MANAGER
# ==================================

st.divider()
st.subheader("📅 My Daily Tasks")

tasks = load_tasks()

new_task = st.text_input(
    "Enter a new task"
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


tasks = load_tasks()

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
            "🗑️ Delete",
            key=f"delete_{i}"
        ):

            tasks.pop(i)

            save_tasks(tasks)

            st.rerun()


# ==================================
# CHAT HISTORY
# ==================================

st.divider()
st.subheader("💬 Chat with My AI")

for message in st.session_state.messages:

    with st.chat_message(message["role"]):

        st.markdown(message["content"])


# ==================================
# VOICE INPUT
# ==================================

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


# ==================================
# PROCESS QUESTION
# ==================================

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
                            "in my memory!"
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

                    document_context = pdf_text[:12000]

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


# ==================================
# SPEAK ANSWER BUTTON
# ==================================

if st.session_state.latest_answer:

    st.divider()

    if st.button(
        "🔊 Speak Answer",
        key="speak_answer"
    ):

        speak_answer(
            st.session_state.latest_answer
        )
