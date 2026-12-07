# AI Study Buddy - Semester Project Plan

Project: AI Study Buddy - Notes Summarizer and Quiz App
Level: Beginner
Language: Python
AI: Groq API (NOT Gemini), primary model openai/gpt-oss-20b, fallback qwen/qwen3.8-27b
Frontend: Flask + HTML + CSS + JavaScript + Tailwind CSS via CDN
Backend: Flask
Database: SQLite, file database.db

## Project Kya Hai
Student apne notes (PDF ya text) upload karega. AI un notes ka summary banayega, key points nikalega, flashcards banayega, MCQ quiz banayega, aur notes se related sawalon ka jawab dega. Sath mein study planner aur progress dashboard bhi hoga.

## Tech Stack
- Python 3.10+
- Flask - web framework
- SQLite - database
- Groq API - AI summary, quiz, chatbot, translation, free key from console.groq.com
- PyPDF2 - PDF se text nikalne ke liye
- fpdf2 - summary PDF export ke liye
- Chart.js via CDN - dashboard chart ke liye
- Tailwind CSS via CDN - professional frontend

## Model Choice

Primary model is openai/gpt-oss-20b, fallback is qwen/qwen3.8-27b. Groq lists gpt-oss-20b at $0.075 input and $0.30 output per 1M tokens, about 1,000 tokens per second, free tier 1,000 requests per day and 200,000 tokens per day. Qwen is $0.80 input and $4.00 output per 1M tokens, about 450 tokens per second, and is a preview model, so it is only a fallback. The earlier Llama models are no longer available on Groq, confirmed by a live test on 2026-12-08. Notes are truncated to 6,000 characters, temperature is low, and max tokens are small per task to keep cost low for high load.

## Pages / Screens
1. Login / Signup Page
2. Dashboard Page
3. Upload Notes Page
4. Note Detail Page (summary, key points, flashcards, quiz preview, chatbot, translate, export)
5. Flashcards Page
6. Quiz Page (attempt, instant score, review answers)
7. Study Planner Page
8. History and Search Page
9. Settings Page (save Groq API key, test connection)

## Database Tables

### 1. users
- id (INTEGER, PRIMARY KEY)
- name (TEXT)
- email (TEXT, UNIQUE)
- password_hash (TEXT)
- created_at (TEXT)

### 2. notes
- id (INTEGER, PRIMARY KEY)
- user_id (INTEGER)
- title (TEXT)
- content (TEXT)
- file_name (TEXT)
- is_favourite (INTEGER, 0 ya 1)
- created_at (TEXT)

### 3. summaries
- id (INTEGER, PRIMARY KEY)
- note_id (INTEGER)
- short_summary (TEXT)
- detailed_summary (TEXT)
- key_points (TEXT)
- created_at (TEXT)

### 4. flashcards
- id (INTEGER, PRIMARY KEY)
- note_id (INTEGER)
- question (TEXT)
- answer (TEXT)
- is_favourite (INTEGER, 0 ya 1)

### 5. quizzes
- id (INTEGER, PRIMARY KEY)
- note_id (INTEGER)
- question (TEXT)
- option_a (TEXT)
- option_b (TEXT)
- option_c (TEXT)
- option_d (TEXT)
- correct_option (TEXT)
- difficulty (TEXT)

### 6. quiz_attempts
- id (INTEGER, PRIMARY KEY)
- user_id (INTEGER)
- quiz_id (INTEGER)
- selected_option (TEXT)
- is_correct (INTEGER)
- score (INTEGER)
- attempted_at (TEXT)

### 7. chat_history
- id (INTEGER, PRIMARY KEY)
- user_id (INTEGER)
- note_id (INTEGER)
- question (TEXT)
- answer (TEXT)
- created_at (TEXT)

### 8. study_goals
- id (INTEGER, PRIMARY KEY)
- user_id (INTEGER)
- goal_text (TEXT)
- target_date (TEXT)
- is_completed (INTEGER, 0 ya 1)

## 17 Main Functions

1. register_user(name, email, password) - signup, password hashing ke sath
2. login_user(email, password) - login, logout, session auth
3. upload_notes(file) - PDF aur text file upload
4. extract_text_from_pdf(file) - PyPDF2 se PDF text
5. generate_short_summary(text) - Groq se chhota summary
6. generate_detailed_summary(text) - Groq se detailed summary
7. extract_key_points(text) - Groq se important points
8. generate_flashcards(text) - Groq se flashcards, JSON parsing with fallback
9. generate_mcq_quiz(text, difficulty) - Groq se MCQ quiz, easy / medium / hard
10. attempt_quiz(quiz_id, selected_option) - quiz attempt, score calculate, attempts save
11. ask_doubt(note_id, question) - notes se sawal ka Groq jawab, sirf note context se
12. create_study_plan(goal, date) - study goals aur planner
13. search_notes(keyword) - notes mein search
14. save_favourite_note(note_id) - favourite toggle
15. export_summary_pdf(note_id) - fpdf2 se summary PDF
16. show_progress_dashboard(user_id) - totals, average score, Chart.js chart
17. translate_summary(text, language) - Groq se Roman Urdu / English translate

## Folder Structure
ai-study-buddy/
- app.py (main Flask app, all routes)
- database.py (SQLite init and helpers)
- groq_helper.py (Groq calls, prompts, JSON parsing)
- pdf_helper.py (PDF and TXT extraction)
- requirements.txt
- .env.example
- README.md
- PLAN.md
- sample_note.txt
- templates/base.html, login.html, signup.html, dashboard.html, upload.html, note_detail.html, flashcards.html, quiz.html, planner.html, history.html, settings.html, 404.html
- static/css/style.css
- static/js/main.js
- uploads/ (uploaded files)

## How to Run

Windows:
- python -m venv venv
- venv\Scripts\activate
- pip install -r requirements.txt
- copy .env.example .env
- .env mein GROQ_API_KEY set karo (ya Settings page se save karo)
- python app.py
- Browser mein http://127.0.0.1:5000 kholo
- Ya run.bat par double click karo

Linux or Mac:
- python3 -m venv venv
- source venv/bin/activate
- pip install -r requirements.txt
- cp .env.example .env
- .env mein GROQ_API_KEY set karo (ya Settings page se save karo)
- python3 app.py
- Browser mein http://127.0.0.1:5000 kholo

## Viva Mein Poochhe Jane Wale Sawal
1. Groq API kaise kaam karta hai?
2. SQLite kyun use kiya?
3. PDF se text kaise nikala?
4. Quiz ka score kaise calculate hota hai?
5. Flask kya hai aur isko kyun chuna?
6. AI ko prompt kaise diya jata hai?

## Demo Flow Viva Ke Liye
1. Signup aur login karo
2. sample_note.txt upload karo
3. Generate AI Content par click karo (Groq key ke sath)
4. Short summary aur key points dikhao
5. Flashcards flip karke dikhao
6. Quiz attempt karo aur score dikhao
7. Chatbot se ek sawal poochho
8. Dashboard par progress aur chart dikhao
9. Summary PDF export karke dikhao
