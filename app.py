import os
import io
from datetime import datetime
from functools import wraps

from flask import Flask, render_template, request, redirect, url_for, session, flash, jsonify, send_file, abort
from fpdf import FPDF
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename

from dotenv import load_dotenv

load_dotenv()

import database
from database import get_db, init_db
import groq_helper
from groq_helper import GroqNotConfigured
from pdf_helper import extract_text

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
UPLOAD_FOLDER = os.path.join(BASE_DIR, "uploads")
ALLOWED_EXTENSIONS = {"pdf", "txt", "md"}

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "ai-study-buddy-dev-secret-key")
app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER
app.config["MAX_CONTENT_LENGTH"] = 16 * 1024 * 1024
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
init_db()


def now_str():
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def allowed_file(filename):
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS


def login_required(f):
    @wraps(f)
    def wrapper(*args, **kwargs):
        if "user_id" not in session:
            flash("Please login first.", "warning")
            return redirect(url_for("login"))
        return f(*args, **kwargs)
    return wrapper


def current_user():
    if "user_id" not in session:
        return None
    conn = get_db()
    user = conn.execute("SELECT * FROM users WHERE id = ?", (session["user_id"],)).fetchone()
    conn.close()
    return user


def get_note_or_404(note_id, user_id):
    conn = get_db()
    note = conn.execute("SELECT * FROM notes WHERE id = ? AND user_id = ?", (note_id, user_id)).fetchone()
    conn.close()
    if note is None:
        abort(404)
    return note


def save_env_key(key, value):
    env_path = os.path.join(BASE_DIR, ".env")
    lines = []
    found = False
    if os.path.exists(env_path):
        with open(env_path, "r", encoding="utf-8") as f:
            lines = f.read().splitlines()
    new_lines = []
    for line in lines:
        if line.startswith(key + "="):
            new_lines.append(key + "=" + value)
            found = True
        else:
            new_lines.append(line)
    if not found:
        new_lines.append(key + "=" + value)
    with open(env_path, "w", encoding="utf-8") as f:
        f.write("\n".join(new_lines) + "\n")
    os.environ[key] = value


@app.route("/")
def index():
    if "user_id" in session:
        return redirect(url_for("dashboard"))
    return redirect(url_for("login"))


@app.route("/signup", methods=["GET", "POST"])
def signup():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        if not name or not email or not password:
            flash("All fields are required.", "danger")
            return render_template("signup.html")
        if len(password) < 6:
            flash("Password must be at least 6 characters.", "danger")
            return render_template("signup.html")
        conn = get_db()
        existing = conn.execute("SELECT id FROM users WHERE email = ?", (email,)).fetchone()
        if existing:
            conn.close()
            flash("This email is already registered. Please login.", "danger")
            return render_template("signup.html")
        conn.execute(
            "INSERT INTO users (name, email, password_hash, created_at) VALUES (?, ?, ?, ?)",
            (name, email, generate_password_hash(password), now_str()),
        )
        conn.commit()
        conn.close()
        flash("Account created. Please login.", "success")
        return redirect(url_for("login"))
    return render_template("signup.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        conn = get_db()
        user = conn.execute("SELECT * FROM users WHERE email = ?", (email,)).fetchone()
        conn.close()
        if user and check_password_hash(user["password_hash"], password):
            session["user_id"] = user["id"]
            session["user_name"] = user["name"]
            flash("Welcome back, " + user["name"] + "!", "success")
            return redirect(url_for("dashboard"))
        flash("Invalid email or password.", "danger")
    return render_template("login.html")


@app.route("/logout")
def logout():
    session.clear()
    flash("You have been logged out.", "info")
    return redirect(url_for("login"))


@app.route("/dashboard")
@login_required
def dashboard():
    user_id = session["user_id"]
    conn = get_db()
    total_notes = conn.execute("SELECT COUNT(*) AS c FROM notes WHERE user_id = ?", (user_id,)).fetchone()["c"]
    total_flashcards = conn.execute(
        "SELECT COUNT(*) AS c FROM flashcards WHERE note_id IN (SELECT id FROM notes WHERE user_id = ?)", (user_id,)
    ).fetchone()["c"]
    total_quizzes = conn.execute(
        "SELECT COUNT(*) AS c FROM quizzes WHERE note_id IN (SELECT id FROM notes WHERE user_id = ?)", (user_id,)
    ).fetchone()["c"]
    attempts = conn.execute(
        "SELECT COUNT(*) AS c, COALESCE(AVG(is_correct), 0) AS avg_score FROM quiz_attempts WHERE user_id = ?", (user_id,)
    ).fetchone()
    total_attempts = attempts["c"]
    avg_score = round((attempts["avg_score"] or 0) * 100)
    goals_done = conn.execute(
        "SELECT COUNT(*) AS c FROM study_goals WHERE user_id = ? AND is_completed = 1", (user_id,)
    ).fetchone()["c"]
    goals_total = conn.execute("SELECT COUNT(*) AS c FROM study_goals WHERE user_id = ?", (user_id,)).fetchone()["c"]
    recent_notes = conn.execute(
        "SELECT * FROM notes WHERE user_id = ? ORDER BY id DESC LIMIT 6", (user_id,)
    ).fetchall()
    recent_attempts = conn.execute(
        "SELECT qa.*, q.question FROM quiz_attempts qa JOIN quizzes q ON q.id = qa.quiz_id WHERE qa.user_id = ? ORDER BY qa.id DESC LIMIT 5",
        (user_id,),
    ).fetchall()
    conn.close()
    groq_ready = bool(groq_helper.get_api_key())
    return render_template(
        "dashboard.html",
        total_notes=total_notes,
        total_flashcards=total_flashcards,
        total_quizzes=total_quizzes,
        total_attempts=total_attempts,
        avg_score=avg_score,
        goals_done=goals_done,
        goals_total=goals_total,
        recent_notes=recent_notes,
        recent_attempts=recent_attempts,
        groq_ready=groq_ready,
        user_name=session.get("user_name", ""),
    )


@app.route("/upload", methods=["GET", "POST"])
@login_required
def upload():
    if request.method == "POST":
        title = request.form.get("title", "").strip()
        pasted_text = request.form.get("pasted_text", "").strip()
        file = request.files.get("file")
        content = ""
        file_name = ""
        if file and file.filename:
            if not allowed_file(file.filename):
                flash("Only PDF and TXT files are allowed.", "danger")
                return render_template("upload.html")
            filename = secure_filename(file.filename)
            file_path = os.path.join(app.config["UPLOAD_FOLDER"], filename)
            file.save(file_path)
            file_name = filename
            try:
                content = extract_text(file_path, filename)
            except Exception as exc:
                flash("Could not read this file: " + str(exc), "danger")
                return render_template("upload.html")
            if not title:
                title = os.path.splitext(filename)[0].replace("_", " ").replace("-", " ").title()
        elif pasted_text:
            content = pasted_text
            if not title:
                title = content[:40].strip()
        else:
            flash("Please upload a file or paste some text.", "danger")
            return render_template("upload.html")
        if not content or len(content) < 20:
            flash("The note text is too short. Please add more content.", "danger")
            return render_template("upload.html")
        conn = get_db()
        cur = conn.execute(
            "INSERT INTO notes (user_id, title, content, file_name, created_at) VALUES (?, ?, ?, ?, ?)",
            (session["user_id"], title, content, file_name, now_str()),
        )
        note_id = cur.lastrowid
        conn.commit()
        conn.close()
        flash("Note uploaded. Now click Generate AI Content to create summary, flashcards and quiz.", "success")
        return redirect(url_for("note_detail", note_id=note_id))
    return render_template("upload.html")


@app.route("/notes/<int:note_id>")
@login_required
def note_detail(note_id):
    note = get_note_or_404(note_id, session["user_id"])
    conn = get_db()
    summary = conn.execute("SELECT * FROM summaries WHERE note_id = ? ORDER BY id DESC LIMIT 1", (note_id,)).fetchone()
    cards = conn.execute("SELECT * FROM flashcards WHERE note_id = ?", (note_id,)).fetchall()
    questions = conn.execute("SELECT * FROM quizzes WHERE note_id = ?", (note_id,)).fetchall()
    chats = conn.execute(
        "SELECT * FROM chat_history WHERE note_id = ? AND user_id = ? ORDER BY id DESC LIMIT 10",
        (note_id, session["user_id"]),
    ).fetchall()
    translated = request.args.get("translated", "")
    conn.close()
    return render_template(
        "note_detail.html",
        note=note,
        summary=summary,
        cards=cards,
        questions=questions,
        chats=chats,
        translated=translated,
        groq_ready=bool(groq_helper.get_api_key()),
    )


@app.route("/notes/<int:note_id>/generate", methods=["POST"])
@login_required
def generate_content(note_id):
    note = get_note_or_404(note_id, session["user_id"])
    difficulty = request.form.get("difficulty", "medium")
    if difficulty not in ("easy", "medium", "hard"):
        difficulty = "medium"
    try:
        short_summary = groq_helper.generate_short_summary(note["content"])
        detailed_summary = groq_helper.generate_detailed_summary(note["content"])
        key_points = groq_helper.extract_key_points(note["content"])
        cards = groq_helper.generate_flashcards(note["content"], count=8)
        questions = groq_helper.generate_mcq_quiz(note["content"], difficulty=difficulty, count=5)
    except GroqNotConfigured as exc:
        flash(str(exc), "warning")
        return redirect(url_for("settings"))
    except Exception as exc:
        flash("AI generation failed: " + str(exc), "danger")
        return redirect(url_for("note_detail", note_id=note_id))
    conn = get_db()
    conn.execute("DELETE FROM summaries WHERE note_id = ?", (note_id,))
    conn.execute("DELETE FROM flashcards WHERE note_id = ?", (note_id,))
    conn.execute("DELETE FROM quizzes WHERE note_id = ?", (note_id,))
    conn.execute(
        "INSERT INTO summaries (note_id, short_summary, detailed_summary, key_points, created_at) VALUES (?, ?, ?, ?, ?)",
        (note_id, short_summary, detailed_summary, key_points, now_str()),
    )
    for card in cards:
        conn.execute(
            "INSERT INTO flashcards (note_id, question, answer) VALUES (?, ?, ?)",
            (note_id, card["question"], card["answer"]),
        )
    for q in questions:
        conn.execute(
            "INSERT INTO quizzes (note_id, question, option_a, option_b, option_c, option_d, correct_option, difficulty) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (note_id, q["question"], q["option_a"], q["option_b"], q["option_c"], q["option_d"], q["correct_option"], difficulty),
        )
    conn.commit()
    conn.close()
    flash("AI content generated: summary, key points, flashcards and quiz are ready.", "success")
    return redirect(url_for("note_detail", note_id=note_id))


@app.route("/notes/<int:note_id>/favourite", methods=["POST"])
@login_required
def toggle_favourite(note_id):
    note = get_note_or_404(note_id, session["user_id"])
    new_value = 0 if note["is_favourite"] else 1
    conn = get_db()
    conn.execute("UPDATE notes SET is_favourite = ? WHERE id = ?", (new_value, note_id))
    conn.commit()
    conn.close()
    return redirect(url_for("note_detail", note_id=note_id))


@app.route("/notes/<int:note_id>/delete", methods=["POST"])
@login_required
def delete_note(note_id):
    get_note_or_404(note_id, session["user_id"])
    conn = get_db()
    conn.execute("DELETE FROM chat_history WHERE note_id = ?", (note_id,))
    conn.execute("DELETE FROM summaries WHERE note_id = ?", (note_id,))
    conn.execute("DELETE FROM flashcards WHERE note_id = ?", (note_id,))
    conn.execute("DELETE FROM quizzes WHERE note_id = ?", (note_id,))
    conn.execute("DELETE FROM notes WHERE id = ?", (note_id,))
    conn.commit()
    conn.close()
    flash("Note deleted.", "info")
    return redirect(url_for("history"))


@app.route("/notes/<int:note_id>/translate", methods=["POST"])
@login_required
def translate_note(note_id):
    note = get_note_or_404(note_id, session["user_id"])
    language = request.form.get("language", "Urdu")
    conn = get_db()
    summary = conn.execute("SELECT * FROM summaries WHERE note_id = ? ORDER BY id DESC LIMIT 1", (note_id,)).fetchone()
    conn.close()
    if not summary:
        flash("Generate the summary first, then translate it.", "warning")
        return redirect(url_for("note_detail", note_id=note_id))
    try:
        translated = groq_helper.translate_summary(summary["short_summary"], language=language)
    except GroqNotConfigured as exc:
        flash(str(exc), "warning")
        return redirect(url_for("settings"))
    except Exception as exc:
        flash("Translation failed: " + str(exc), "danger")
        return redirect(url_for("note_detail", note_id=note_id))
    return redirect(url_for("note_detail", note_id=note_id, translated=translated))


@app.route("/flashcards")
@login_required
def flashcards_page():
    conn = get_db()
    cards = conn.execute(
        "SELECT f.*, n.title FROM flashcards f JOIN notes n ON n.id = f.note_id WHERE n.user_id = ? ORDER BY f.id DESC",
        (session["user_id"],),
    ).fetchall()
    conn.close()
    return render_template("flashcards.html", cards=cards)


@app.route("/quiz/<int:note_id>", methods=["GET", "POST"])
@login_required
def quiz_page(note_id):
    note = get_note_or_404(note_id, session["user_id"])
    conn = get_db()
    questions = conn.execute("SELECT * FROM quizzes WHERE note_id = ?", (note_id,)).fetchall()
    conn.close()
    if not questions:
        flash("No quiz yet. Click Generate AI Content on the note page first.", "warning")
        return redirect(url_for("note_detail", note_id=note_id))
    if request.method == "POST":
        correct_count = 0
        total = len(questions)
        results = []
        conn = get_db()
        for q in questions:
            selected = request.form.get("q_" + str(q["id"]), "")
            is_correct = 1 if selected == q["correct_option"] else 0
            if is_correct:
                correct_count += 1
            score = 100 if is_correct else 0
            conn.execute(
                "INSERT INTO quiz_attempts (user_id, quiz_id, selected_option, is_correct, score, attempted_at) VALUES (?, ?, ?, ?, ?, ?)",
                (session["user_id"], q["id"], selected, is_correct, score, now_str()),
            )
            results.append({"question": q, "selected": selected, "is_correct": bool(is_correct)})
        conn.commit()
        conn.close()
        percent = round((correct_count / total) * 100) if total else 0
        return render_template("quiz.html", note=note, questions=questions, results=results, score=percent, correct_count=correct_count, total=total, submitted=True)
    return render_template("quiz.html", note=note, questions=questions, results=None, submitted=False)


@app.route("/api/chat/<int:note_id>", methods=["POST"])
@login_required
def api_chat(note_id):
    note = get_note_or_404(note_id, session["user_id"])
    data = request.get_json(silent=True) or {}
    question = (data.get("question") or request.form.get("question") or "").strip()
    if not question:
        return jsonify({"error": "Please type a question."}), 400
    try:
        answer = groq_helper.ask_doubt(note["content"], question)
    except GroqNotConfigured as exc:
        return jsonify({"error": str(exc)}), 400
    except Exception as exc:
        return jsonify({"error": "AI answer failed: " + str(exc)}), 500
    conn = get_db()
    conn.execute(
        "INSERT INTO chat_history (user_id, note_id, question, answer, created_at) VALUES (?, ?, ?, ?, ?)",
        (session["user_id"], note_id, question, answer, now_str()),
    )
    conn.commit()
    conn.close()
    return jsonify({"answer": answer})


@app.route("/planner", methods=["GET", "POST"])
@login_required
def planner():
    user_id = session["user_id"]
    if request.method == "POST":
        goal_text = request.form.get("goal_text", "").strip()
        target_date = request.form.get("target_date", "").strip()
        if goal_text:
            conn = get_db()
            conn.execute(
                "INSERT INTO study_goals (user_id, goal_text, target_date) VALUES (?, ?, ?)",
                (user_id, goal_text, target_date),
            )
            conn.commit()
            conn.close()
            flash("Study goal added.", "success")
        else:
            flash("Please write a goal.", "danger")
        return redirect(url_for("planner"))
    conn = get_db()
    goals = conn.execute("SELECT * FROM study_goals WHERE user_id = ? ORDER BY id DESC", (user_id,)).fetchall()
    conn.close()
    return render_template("planner.html", goals=goals)


@app.route("/planner/<int:goal_id>/toggle", methods=["POST"])
@login_required
def toggle_goal(goal_id):
    conn = get_db()
    goal = conn.execute("SELECT * FROM study_goals WHERE id = ? AND user_id = ?", (goal_id, session["user_id"])).fetchone()
    if goal:
        new_value = 0 if goal["is_completed"] else 1
        conn.execute("UPDATE study_goals SET is_completed = ? WHERE id = ?", (new_value, goal_id))
        conn.commit()
    conn.close()
    return redirect(url_for("planner"))


@app.route("/planner/<int:goal_id>/delete", methods=["POST"])
@login_required
def delete_goal(goal_id):
    conn = get_db()
    conn.execute("DELETE FROM study_goals WHERE id = ? AND user_id = ?", (goal_id, session["user_id"]))
    conn.commit()
    conn.close()
    return redirect(url_for("planner"))


@app.route("/history")
@login_required
def history():
    user_id = session["user_id"]
    q = request.args.get("q", "").strip()
    conn = get_db()
    if q:
        notes = conn.execute(
            "SELECT * FROM notes WHERE user_id = ? AND (title LIKE ? OR content LIKE ?) ORDER BY id DESC",
            (user_id, "%" + q + "%", "%" + q + "%"),
        ).fetchall()
    else:
        notes = conn.execute("SELECT * FROM notes WHERE user_id = ? ORDER BY id DESC", (user_id,)).fetchall()
    attempts = conn.execute(
        "SELECT qa.*, q.question, n.title FROM quiz_attempts qa JOIN quizzes q ON q.id = qa.quiz_id JOIN notes n ON n.id = q.note_id WHERE qa.user_id = ? ORDER BY qa.id DESC LIMIT 20",
        (user_id,),
    ).fetchall()
    chats = conn.execute(
        "SELECT c.*, n.title FROM chat_history c JOIN notes n ON n.id = c.note_id WHERE c.user_id = ? ORDER BY c.id DESC LIMIT 20",
        (user_id,),
    ).fetchall()
    conn.close()
    return render_template("history.html", notes=notes, attempts=attempts, chats=chats, q=q)


@app.route("/settings", methods=["GET", "POST"])
@login_required
def settings():
    if request.method == "POST":
        api_key = request.form.get("groq_api_key", "").strip()
        if api_key:
            save_env_key("GROQ_API_KEY", api_key)
            flash("Groq API key saved.", "success")
        else:
            flash("Please paste a Groq API key.", "danger")
        return redirect(url_for("settings"))
    current_key = groq_helper.get_api_key()
    masked = ""
    if current_key:
        masked = current_key[:4] + "..." + current_key[-4:] if len(current_key) > 8 else "****"
    return render_template("settings.html", groq_ready=bool(current_key), masked=masked)


@app.route("/settings/test", methods=["POST"])
@login_required
def test_groq():
    try:
        result = groq_helper.groq_chat(
            [{"role": "user", "content": "Reply with only the word OK."}],
            temperature=0.0,
            max_tokens=10,
        )
        flash("Groq connection works. Reply: " + result, "success")
    except GroqNotConfigured as exc:
        flash(str(exc), "warning")
    except Exception as exc:
        flash("Groq test failed: " + str(exc), "danger")
    return redirect(url_for("settings"))


def safe_text(text):
    return (text or "").encode("latin-1", "ignore").decode("latin-1")


@app.route("/export/<int:note_id>")
@login_required
def export_pdf(note_id):
    note = get_note_or_404(note_id, session["user_id"])
    conn = get_db()
    summary = conn.execute("SELECT * FROM summaries WHERE note_id = ? ORDER BY id DESC LIMIT 1", (note_id,)).fetchone()
    conn.close()
    if not summary:
        flash("Generate the summary first, then export it.", "warning")
        return redirect(url_for("note_detail", note_id=note_id))
    pdf = FPDF()
    pdf.add_page()
    pdf.set_font("Helvetica", "B", 16)
    pdf.multi_cell(0, 10, "AI Study Buddy - " + note["title"])
    pdf.ln(4)
    pdf.set_font("Helvetica", "B", 13)
    pdf.cell(0, 10, "Short Summary", new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("Helvetica", "", 11)
    pdf.multi_cell(0, 7, safe_text(summary["short_summary"]))
    pdf.ln(4)
    pdf.set_font("Helvetica", "B", 13)
    pdf.cell(0, 10, "Detailed Summary", new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("Helvetica", "", 11)
    pdf.multi_cell(0, 7, safe_text(summary["detailed_summary"]))
    pdf.ln(4)
    pdf.set_font("Helvetica", "B", 13)
    pdf.cell(0, 10, "Key Points", new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("Helvetica", "", 11)
    pdf.multi_cell(0, 7, safe_text(summary["key_points"]))
    buffer = io.BytesIO(pdf.output())
    buffer.seek(0)
    return send_file(buffer, mimetype="application/pdf", as_attachment=True, download_name="summary-note-" + str(note_id) + ".pdf")


@app.errorhandler(404)
def page_not_found(e):
    return render_template("404.html"), 404


@app.errorhandler(413)
def file_too_large(e):
    flash("File is too large. Maximum size is 16 MB.", "danger")
    return redirect(url_for("upload"))


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=False)
