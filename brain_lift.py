# Brain Lift MVP with AI Tutor, Flashcards, Homework, Tutorial Videos, Documents, Calendar, and pyttsx3 TTS

import streamlit as st
import openai
import sqlite3
import pyttsx3
import os
import datetime

# ----------------------------
# CONFIGURATION
# ----------------------------
st.set_page_config(page_title="Brain Lift 🧠", page_icon="🧠", layout="wide")
st.title("Brain Lift – Study Companion")

# Initialize database
conn = sqlite3.connect("brainlift.db")
c = conn.cursor()

# Create tables if not exist
c.execute('''CREATE TABLE IF NOT EXISTS users (username TEXT PRIMARY KEY)''')
c.execute('''CREATE TABLE IF NOT EXISTS flashcards (id INTEGER PRIMARY KEY AUTOINCREMENT, username TEXT, question TEXT, answer TEXT)''')
c.execute('''CREATE TABLE IF NOT EXISTS homework (id INTEGER PRIMARY KEY AUTOINCREMENT, username TEXT, title TEXT, description TEXT, completed INTEGER DEFAULT 0)''')
c.execute('''CREATE TABLE IF NOT EXISTS tutorial_videos (id INTEGER PRIMARY KEY AUTOINCREMENT, username TEXT, title TEXT, description TEXT, video_path TEXT, youtube_url TEXT)''')
c.execute('''CREATE TABLE IF NOT EXISTS tutorial_docs (id INTEGER PRIMARY KEY AUTOINCREMENT, username TEXT, title TEXT, description TEXT, file_path TEXT)''')
c.execute('''CREATE TABLE IF NOT EXISTS calendar_events (id INTEGER PRIMARY KEY AUTOINCREMENT, username TEXT, title TEXT, description TEXT, event_date TEXT)''')
conn.commit()

# Create folders for uploads
os.makedirs('videos', exist_ok=True)
os.makedirs('docs', exist_ok=True)

# Set up API key input
st.sidebar.header("API Configuration")
api_key = st.sidebar.text_input("Enter your OpenAI API key", type="password")
if api_key:
    openai.api_key = api_key

# ----------------------------
# USER LOGIN
# ----------------------------
st.sidebar.header("User Login")
username = st.sidebar.text_input("Enter your username")
if username:
    c.execute("INSERT OR IGNORE INTO users (username) VALUES (?)", (username,))
    conn.commit()
else:
    st.warning("Please enter a username to start")

# Initialize pyttsx3 engine for TTS
engine = pyttsx3.init()
engine.setProperty('rate', 180)
engine.setProperty('volume', 1.0)
voices = engine.getProperty('voices')
if voices:
    engine.setProperty('voice', voices[0].id)

# ----------------------------
# NAVIGATION
# ----------------------------
nav_choice = st.sidebar.radio("Navigate", ["AI Tutor", "Flashcards", "Homework", "Tutorial Videos", "Documents", "Calendar"], key="main_nav")

# ----------------------------
# AI TUTOR
# ----------------------------
if nav_choice == "AI Tutor" and username:
    st.header("AI Tutor – Ask Anything")
    question = st.text_area("Ask a question or describe what you want to learn:", key="ai_question")
    tts = st.checkbox("Read Aloud Answer", key="ai_tts")

    if st.button("Get Explanation", key="ai_get_explanation"):
        if not api_key:
            st.warning("Enter your OpenAI API key.")
        elif question.strip() == "":
            st.warning("Enter a question.")
        else:
            with st.spinner("Thinking..."):
                try:
                    response = openai.chat.completions.create(
                        model="gpt-4o-mini",
                        messages=[
                            {"role": "system", "content": "You are a helpful AI tutor."},
                            {"role": "user", "content": question}
                        ]
                    )
                    answer = response.choices[0].message.content.encode('utf-8', errors='replace').decode('utf-8')
                    st.success(answer)
                    if tts:
                        engine.say(answer)
                        engine.runAndWait()
                except Exception as e:
                    st.error(f"Error: {e}")

# ----------------------------
# FLASHCARDS
# ----------------------------
elif nav_choice == "Flashcards" and username:
    st.header("Flashcards")
    q = st.text_input("Question", key="flashcard_q")
    a = st.text_area("Answer", key="flashcard_a")
    if st.button("Save Flashcard", key="flashcard_save") and q and a:
        c.execute("INSERT INTO flashcards (username, question, answer) VALUES (?, ?, ?)", (username, q, a))
        conn.commit()
        st.success("Flashcard saved!")

# ----------------------------
# HOMEWORK
# ----------------------------
elif nav_choice == "Homework" and username:
    st.header("📚 Homework To-Do List")
    title = st.text_input("Homework Title", key="hw_title")
    description = st.text_area("Description", key="hw_description")

    if st.button("Add Homework", key="hw_add") and title:
        c.execute("INSERT INTO homework (username, title, description, completed) VALUES (?, ?, ?, 0)", (username, title, description))
        conn.commit()
        st.success(f"Homework '{title}' added!")

    st.subheader("Your Homework List")
    c.execute("SELECT id, title, description, completed FROM homework WHERE username = ?", (username,))
    homework_list = c.fetchall()

    if homework_list:
        for hw in homework_list:
            col1, col2, col3 = st.columns([3, 5, 2])
            with col1: st.markdown(f"**{hw[1]}**")
            with col2: st.write(hw[2])
            with col3:
                if hw[3] == 0:
                    if st.button("✅ Mark Done", key=f"done_{hw[0]}"):
                        c.execute("UPDATE homework SET completed = 1 WHERE id = ?", (hw[0],))
                        conn.commit()
                        st.experimental_rerun()
                else:
                    st.success("Completed ✅")

# ----------------------------
# TUTORIAL VIDEOS
# ----------------------------
elif nav_choice == "Tutorial Videos" and username:
    st.header("🎥 Tutorial Videos")
    search_query = st.text_input("Search videos by title or description", key="video_search")

    # Upload video
    st.subheader("Upload Your Video")
    upload_title = st.text_input("Video Title", key="upload_title")
    upload_desc = st.text_area("Description", key="upload_desc")
    uploaded_file = st.file_uploader("Upload video (MP4, MOV, AVI)", type=["mp4", "mov", "avi"], key="video_file")

    if st.button("Add Uploaded Video", key="add_uploaded_video") and upload_title:
        if uploaded_file:
            video_path = os.path.join('videos', uploaded_file.name)
            with open(video_path, 'wb') as f: f.write(uploaded_file.getbuffer())
            c.execute("INSERT INTO tutorial_videos (username, title, description, video_path, youtube_url) VALUES (?, ?, ?, ?, NULL)",
                      (username, upload_title, upload_desc, video_path))
            conn.commit()
            st.success(f"Video '{upload_title}' uploaded!")

    # YouTube video
    st.subheader("Add YouTube Video")
    yt_title = st.text_input("YouTube Video Title", key="yt_title")
    yt_desc = st.text_area("Description", key="yt_desc")
    yt_url = st.text_input("YouTube URL", key="yt_url")

    if st.button("Add YouTube Video", key="add_yt_video") and yt_title and yt_url:
        c.execute("INSERT INTO tutorial_videos (username, title, description, video_path, youtube_url) VALUES (?, ?, ?, NULL, ?)",
                  (username, yt_title, yt_desc, yt_url))
        conn.commit()
        st.success(f"YouTube video '{yt_title}' added!")

# ----------------------------
# DOCUMENTS
# ----------------------------
elif nav_choice == "Documents" and username:
    st.header("📄 Tutorial Documents")
    search_query_doc = st.text_input("Search documents by title or description", key="doc_search")

    st.subheader("Upload a Document")
    doc_title = st.text_input("Document Title", key="doc_title")
    doc_desc = st.text_area("Description", key="doc_desc")
    uploaded_doc = st.file_uploader("Upload document (PDF, DOCX, PPTX)", type=["pdf", "docx", "pptx"], key="doc_file")

    if st.button("Add Document", key="add_doc") and doc_title:
        if uploaded_doc:
            doc_path = os.path.join('docs', uploaded_doc.name)
            with open(doc_path, 'wb') as f: f.write(uploaded_doc.getbuffer())
            c.execute("INSERT INTO tutorial_docs (username, title, description, file_path) VALUES (?, ?, ?, ?)",
                      (username, doc_title, doc_desc, doc_path))
            conn.commit()
            st.success(f"Document '{doc_title}' uploaded!")

# ----------------------------
# CALENDAR
# ----------------------------
elif nav_choice == "Calendar" and username:
    st.header("📅 Calendar")
    cal_title = st.text_input("Event Title", key="cal_title")
    cal_desc = st.text_area("Description", key="cal_desc")
    cal_date = st.date_input("Select Date", key="cal_date")

    if st.button("Add Event", key="add_event") and cal_title:
        c.execute("INSERT INTO calendar_events (username, title, description, event_date) VALUES (?, ?, ?, ?)",
                  (username, cal_title, cal_desc, cal_date.isoformat()))
        conn.commit()
        st.success(f"Event '{cal_title}' added for {cal_date}")

    st.subheader("My Calendar Events")
    c.execute("SELECT title, description, event_date FROM calendar_events WHERE username = ? ORDER BY event_date", (username,))
    events = c.fetchall()

    for ev in events:
        st.markdown(f"**{ev[0]}** ({ev[2]})")
        st.write(ev[1])
