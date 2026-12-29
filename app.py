import streamlit as st
import requests
import os
import tempfile
import json
from pathlib import Path
import pyttsx3

from google import genai
from ddgs import DDGS
from memory import save_memory, get_memories
from pypdf import PdfReader
from streamlit_mic_recorder import speech_to_text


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

ai_choice = st.sidebar.selectbox(
    "Choose AI Model",
    ["Ollama (Local)", "Gemini (Cloud)"]
)


# ==================================
# DAILY TASK STORAGE
# ==================================

TASK_FILE = Path(__file__).parent / "tasks.json"


def load_tasks():
    if TASK_FILE.exists():
        try:
            with open(TASK_FILE, "r", encoding="utf-8") as file:
                data = json.load(file)
            return data if isinstance(data, list) else []
        except (json.JSONDecodeError, OSError):
            return []
    return []


def save_tasks(tasks):
    with open(TASK_FILE, "w", encoding="utf-8") as file:
        json.dump(tasks, file, indent=4)


# ==================================
# WEB SEARCH
# ==================================

def web_search(query):
    try:
        results = DDGS().text(query, max_results=5)

        if not results:
            return "No search results found."

        search_text = ""

        for result in results:
            search_text += (
                f"\nTitle: {result.get('title', '')}\n"
                f"Summary: {result.get('body', '')}\n"
                f"Link: {result.get('href', '')}\n"
            )

        return search_text

    except Exception as error:
        return f"Web search error: {error}"


# ==================================
# OFFLINE VOICE OUTPUT
# ==================================

def speak_answer(answer):
    audio_path = None

    try:
        file_descriptor, audio_path = tempfile.mkstemp(
            suffix=".wav"
        )
        os.close(file_descriptor)

        engine = pyttsx3.init()
        engine.setProperty("rate", 165)
        engine.save_to_file(answer, audio_path)
        engine.runAndWait()
        engine.stop()

        if os.path.exists(audio_path) and os.path.getsize(audio_path) > 0:
            with open(audio_path, "rb") as audio_file:
                audio_bytes = audio_file.read()

            st.audio(audio_bytes, format="audio/wav")
        else:
            st.warning("Voice audio could not be generated.")

    except Exception as error:
        st.warning(f"Offline voice error: {error}")

    finally:
        if audio_path and os.path.exists(audio_path):
            try:
                os.remove(audio_path)
            except OSError:
                pass


# ==================================
# ASSISTANT MODES
# ==================================

study_mode = st.selectbox(
    "Choose your assistant mode",
    [
        "General Assistant",
        "Study Assistant",
        "Coding Assistant"
    ]
)


# ==================================
# CHAT HISTORY
# ==================================

if "messages" not in st.session_state:
    st.session_state.messages = []

if "last_voice_text" not in st.session_state:
    st.session_state.last_voice_text = ""


# ==================================
# PDF UPLOAD
# ==================================

st.divider()
st.subheader("📚 Upload your PDF")

uploaded_file = st.file_uploader(
    "Choose a PDF document",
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
        st.write("Total pages:", len(reader.pages))

        if not pdf_text.strip():
            st.warning("No readable text found in this PDF.")

    except Exception as error:
        st.error(f"PDF error: {error}")


# ==================================
# PERSONAL MEMORY
# ==================================

st.divider()
st.subheader("🧠 My Personal Memory")

memories = get_memories()

if memories:
    for item in memories:
        st.write("📌", item)
else:
    st.info("No memories saved yet. Use Remember: in chat.")


# ==================================
# DAILY TASK MANAGER
# ==================================

st.divider()
st.subheader("📅 My Daily Tasks")

tasks = load_tasks()

new_task = st.text_input(
    "Enter a new task",
    key="new_task_input"
)

if st.button("➕ Add Task"):
    if new_task.strip():
        tasks.append({
            "task": new_task.strip(),
            "completed": False
        })

        save_tasks(tasks)
        st.success("Task added successfully!")
        st.rerun()
    else:
        st.warning("Please enter a task.")


st.write("### Your Tasks")

tasks = load_tasks()

if tasks:
    for i, task in enumerate(tasks):
        col1, col2 = st.columns([4, 1])

        with col1:
            completed = st.checkbox(
                task["task"],
                value=task["completed"],
                key=f"task_{i}_{task['task']}"
            )

            if completed != task["completed"]:
                tasks[i]["completed"] = completed
                save_tasks(tasks)
                st.rerun()

        with col2:
            if st.button("🗑️ Delete", key=f"delete_{i}"):
                tasks.pop(i)
                save_tasks(tasks)
                st.rerun()
else:
    st.info("No tasks yet. Add your first task!")


# ==================================
# DISPLAY CHAT HISTORY
# ==================================

st.divider()
st.subheader("💬 Chat with My AI")

for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])


# ==================================
# TEXT INPUT
# ==================================

prompt = st.chat_input("Ask My AI anything...")


# ==================================
# VOICE INPUT
# ==================================

voice_text = speech_to_text(
    language="en",
    start_prompt="🎤 Speak",
    stop_prompt="⏹️ Stop",
    key="voice_input"
)

if voice_text:
    if voice_text != st.session_state.last_voice_text:
        prompt = voice_text
        st.session_state.last_voice_text = voice_text


# ==================================
# PROCESS USER QUESTION
# ==================================

if prompt:

    st.session_state.messages.append({
        "role": "user",
        "content": prompt
    })

    with st.chat_message("user"):
        st.markdown(prompt)

    with st.chat_message("assistant"):

        with st.spinner(f"{ai_choice} is thinking..."):

            try:
                command = prompt.lower().strip()

                # --------------------------
                # PERSONAL MEMORY COMMAND
                # --------------------------

                if command.startswith("remember:"):

                    information = prompt[9:].strip()

                    if information:
                        save_memory(information)
                        answer = "I've saved that information in my memory!"
                    else:
                        answer = "Please tell me what to remember."

                # --------------------------
                # ADD TASK COMMAND
                # --------------------------

                elif command.startswith("add task:"):

                    task_name = prompt[len("add task:"):].strip()

                    if task_name:
                        tasks = load_tasks()

                        tasks.append({
                            "task": task_name,
                            "completed": False
                        })

                        save_tasks(tasks)
                        answer = f"Task added successfully: {task_name}"
                    else:
                        answer = "Please enter a task name."

                # --------------------------
                # SHOW PENDING TASKS
                # --------------------------

                elif command in [
                    "show my pending tasks",
                    "show pending tasks"
                ]:

                    tasks = load_tasks()

                    pending = [
                        task["task"]
                        for task in tasks
                        if not task["completed"]
                    ]

                    if pending:
                        answer = (
                            "Your pending tasks:\n"
                            + "\n".join(f"- {task}" for task in pending)
                        )
                    else:
                        answer = "You have no pending tasks!"

                # --------------------------
                # SHOW COMPLETED TASKS
                # --------------------------

                elif command in [
                    "show my completed tasks",
                    "show completed tasks"
                ]:

                    tasks = load_tasks()

                    completed = [
                        task["task"]
                        for task in tasks
                        if task["completed"]
                    ]

                    if completed:
                        answer = (
                            "Your completed tasks:\n"
                            + "\n".join(f"- {task}" for task in completed)
                        )
                    else:
                        answer = "You have no completed tasks yet."

                # --------------------------
                # COUNT PENDING TASKS
                # --------------------------

                elif command in [
                    "how many tasks are remaining",
                    "how many pending tasks",
                    "count my pending tasks"
                ]:

                    tasks = load_tasks()

                    remaining = sum(
                        1 for task in tasks
                        if not task["completed"]
                    )

                    answer = f"You have {remaining} pending tasks."

                # --------------------------
                # SHOW ALL TASKS
                # --------------------------

                elif command in [
                    "show all my tasks",
                    "show all tasks"
                ]:

                    tasks = load_tasks()

                    if tasks:
                        answer = "Your tasks:\n" + "\n".join(
                            "- " + task["task"] +
                            (
                                " (Completed)"
                                if task["completed"]
                                else " (Pending)"
                            )
                            for task in tasks
                        )
                    else:
                        answer = "You have not added any tasks yet."

                # --------------------------
                # NORMAL AI CHAT
                # --------------------------

                else:

                    memories = get_memories()

                    memory_text = "\n".join(
                        f"- {item}" for item in memories
                    )

                    if study_mode == "Study Assistant":
                        system_prompt = (
                            "You are My AI Study Assistant. "
                            "Explain topics in simple English. "
                            "Prepare 2-mark, 6-mark and 12-mark answers. "
                            "Generate MCQs and quizzes. "
                            "Help with college exam preparation."
                        )

                    elif study_mode == "Coding Assistant":
                        system_prompt = (
                            "You are My AI Coding Assistant. "
                            "Write correct Python programs. "
                            "Explain code step by step. "
                            "Find and fix programming errors. "
                            "Give examples and outputs."
                        )

                    else:
                        system_prompt = (
                            "You are My AI, a helpful personal assistant. "
                            "Answer clearly and accurately."
                        )

                    system_prompt += (
                        "\nSaved personal memories:\n"
                        + memory_text
                    )

                    # WEB SEARCH

                    if command.startswith("search:"):
                        search_query = prompt[7:].strip()

                        if search_query:
                            search_results = web_search(search_query)

                            system_prompt += (
                                "\n\nInternet search results:\n"
                                + search_results
                                + "\nAnswer using these search results. "
                                "Include relevant source links. "
                                "If search fails, say so instead of "
                                "inventing current information."
                            )

                    # PDF CONTENT

                    if pdf_text:
                        system_prompt += (
                            "\nUse this uploaded PDF when relevant:\n"
                            + pdf_text[:12000]
                        )

                    # --------------------------
                    # GEMINI CLOUD AI
                    # --------------------------

                    if ai_choice == "Gemini (Cloud)":

                        client = genai.Client(
                            api_key=st.secrets["GEMINI_API_KEY"]
                        )

                        conversation = []

                        for message in st.session_state.messages:
                            role = (
                                "user"
                                if message["role"] == "user"
                                else "model"
                            )

                            conversation.append({
                                "role": role,
                                "parts": [
                                    {"text": message["content"]}
                                ]
                            })

                        response = client.models.generate_content(
                            model="gemini-3.5-flash-lite",
                            contents=conversation,
                            config={
                                "system_instruction": system_prompt
                            }
                        )

                        answer = response.text

                        if not answer:
                            answer = "Gemini returned an empty response."

                    # --------------------------
                    # OLLAMA LOCAL AI
                    # --------------------------

                    else:

                        messages = [
                            {
                                "role": "system",
                                "content": system_prompt
                            }
                        ] + st.session_state.messages

                        response = requests.post(
                            "http://localhost:11434/api/chat",
                            json={
                                "model": "llama3.2:1b",
                                "messages": messages,
                                "stream": False
                            },
                            timeout=120
                        )

                        response.raise_for_status()

                        answer = response.json()["message"]["content"]

                # --------------------------
                # DISPLAY ANSWER
                # --------------------------

                st.markdown(answer)

                # VOICE OUTPUT

                speak_answer(answer)

                # SAVE CHAT RESPONSE

                st.session_state.messages.append({
                    "role": "assistant",
                    "content": answer
                })

            except Exception as error:
                st.error(f"Connection error: {error}")