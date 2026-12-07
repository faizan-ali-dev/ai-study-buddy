# AI Study Buddy

A beginner level semester project. A Flask web app that helps students study with AI powered by Groq.

Upload notes (PDF or TXT), get an AI summary, key points, flashcards, MCQ quiz, ask doubts from your own notes, plan study goals, and track quiz scores on a dashboard.

## Features (17)

1. Signup with password hashing
2. Login, logout, and session auth
3. Upload notes as PDF or TXT, or paste text
4. Extract text from PDF with PyPDF2
5. Short summary with Groq AI
6. Detailed summary with Groq AI
7. Key points with Groq AI
8. Flashcards with Groq AI and flip cards in the browser
9. MCQ quiz with Groq AI, difficulty easy, medium, or hard
10. Quiz attempt, instant score, and saved attempts
11. Ask a doubt chatbot, answers only from the selected note
12. Study planner with goals, target dates, and done toggle
13. Search notes by title or text
14. Favourite notes toggle
15. Export summary as PDF with fpdf2
16. Dashboard with totals, average score, and a Chart.js chart
17. Translate summary to Roman Urdu or English with Groq AI

## Tech Stack

- Python 3.10+
- Flask
- SQLite (file database.db, 8 tables)
- Groq API, primary model openai/gpt-oss-20b, fallback qwen/qwen3.8-27b
- HTML, CSS, JavaScript, Tailwind CSS via CDN, Chart.js via CDN

## Model Choice

Primary model is openai/gpt-oss-20b. It was chosen for high load and low token cost. Groq lists it at $0.075 input and $0.30 output per 1M tokens, at about 1,000 tokens per second, with a free tier of 1,000 requests per day and 200,000 tokens per day. The fallback is qwen/qwen3.8-27b, which is much more expensive at $0.80 input and $4.00 output per 1M tokens and about 450 tokens per second, so it is only used if the primary model fails.

The earlier plan used llama-3.3-70b-versatile at $0.59 input and $0.79 output per 1M tokens, about 394 tokens per second, with a free tier of only 1,000 requests per day and 100,000 tokens per day, and llama-3.1-8b-instant at $0.05 input and $0.08 output per 1M tokens, about 840 tokens per second, with a free tier of 14,400 requests per day and 500,000 tokens per day. A live test on 2026-12-08 showed both Llama models are no longer available on Groq, the 70B model returned model not found and the 8B model timed out, while gpt-oss-20b and qwen/qwen3.8-27b both worked. The app keeps token use low by truncating notes to 6,000 characters before sending them to Groq, using low temperature, and using small max token limits per task.

## How to get a free Groq API key

1. Go to https://console.groq.com and create a free account.
2. Open API Keys and create a new key.
3. Copy the key. It starts with gsk_.
4. Paste it in the app under Settings, or put it in the .env file as GROQ_API_KEY=your-key-here.

Without a key the app still starts and runs, but AI features show a clear message asking for the key.

## Setup and Run on Windows

First install Python 3.10 or newer from python.org. During install, tick the box that says Add Python to PATH.

Then open Command Prompt in the project folder and run these commands one by one:

```
python --version
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
python app.py
```

Then open http://127.0.0.1:5000 in your browser.

Signup with any name, email, and password, then upload the included sample_note.txt to try it.

If you prefer, just double click run.bat in the project folder. It creates the venv, installs the packages, and starts the app for you.

## Setup and Run on Linux or Mac

```
python3 --version
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
python3 app.py
```

Then open http://127.0.0.1:5000 in your browser.

## Project Structure

- app.py - main Flask app with all routes
- database.py - SQLite tables and helpers
- groq_helper.py - all Groq API calls and JSON parsing
- pdf_helper.py - PDF and TXT text extraction
- run.bat - one click start on Windows
- run.sh - one click start on Linux and Mac
- templates/ - base, login, signup, dashboard, upload, note_detail, flashcards, quiz, planner, history, settings, 404
- static/css/style.css - extra styling for cards, flashcards, and forms
- static/js/main.js - chat box and flashcard interaction
- sample_note.txt - sample Python notes for testing

## Database Tables

users, notes, summaries, flashcards, quizzes, quiz_attempts, chat_history, study_goals

## Troubleshooting

Python is not recognized: Python is not on PATH. Reinstall Python from python.org and tick Add Python to PATH, then close and reopen Command Prompt.

pip install fails: First run python -m pip install --upgrade pip, then run pip install -r requirements.txt again. Check your internet connection.

Port 5000 is already in use: Another app is using port 5000. Close the other app, or change the port in app.py to 5001 and open http://127.0.0.1:5001 instead.

Groq API key is missing: The app opens fine but AI features redirect to Settings. Go to Settings, paste your free key from console.groq.com, and save it. Then use Test Connection on the same page.

PDF upload fails: Only PDF and TXT files up to 16 MB are allowed. If a PDF has scanned images instead of text, PyPDF2 cannot read it. Try a normal text PDF or paste the text instead.

ModuleNotFoundError for Flask: The venv is not active. Run venv\Scripts\activate on Windows or source venv/bin/activate on Linux or Mac, then run pip install -r requirements.txt again.

## Notes

- Uploaded files are saved in uploads/.
- The database file database.db is created automatically on first run.
- Do not commit your real .env file or your Groq API key.
