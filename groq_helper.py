import json
import os
import re
import requests

GROQ_API_URL = "https://api.groq.com/openai/v1/chat/completions"
PRIMARY_MODEL = "llama-3.3-70b-versatile"
FALLBACK_MODEL = "llama-3.1-8b-instant"


class GroqNotConfigured(Exception):
    pass


def get_api_key():
    key = os.environ.get("GROQ_API_KEY", "").strip()
    return key


def groq_chat(messages, temperature=0.7, max_tokens=2000):
    api_key = get_api_key()
    if not api_key:
        raise GroqNotConfigured("Groq API key is not set. Go to Settings and save your free Groq API key first.")
    headers = {
        "Authorization": "Bearer " + api_key,
        "Content-Type": "application/json",
    }
    last_error = "Groq API request failed."
    for model in [PRIMARY_MODEL, FALLBACK_MODEL]:
        payload = {
            "model": model,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": max_tokens,
        }
        try:
            resp = requests.post(GROQ_API_URL, headers=headers, json=payload, timeout=60)
        except requests.RequestException as exc:
            last_error = str(exc)
            continue
        if resp.status_code == 200:
            data = resp.json()
            return data["choices"][0]["message"]["content"].strip()
        last_error = "Groq API error " + str(resp.status_code) + ": " + resp.text[:300]
    raise Exception(last_error)


def shorten(text, limit=8000):
    if len(text) > limit:
        return text[:limit]
    return text


def generate_short_summary(text):
    messages = [
        {"role": "system", "content": "You are a helpful study assistant. Write clear and simple summaries for students."},
        {"role": "user", "content": "Write a short summary of the following notes in 5 to 7 lines. Use simple English.\n\n" + shorten(text)},
    ]
    return groq_chat(messages, temperature=0.5, max_tokens=800)


def generate_detailed_summary(text):
    messages = [
        {"role": "system", "content": "You are a helpful study assistant. Write detailed and well structured summaries for students."},
        {"role": "user", "content": "Write a detailed summary of the following notes with headings and bullet points. Cover all important ideas.\n\n" + shorten(text)},
    ]
    return groq_chat(messages, temperature=0.5, max_tokens=2000)


def extract_key_points(text):
    messages = [
        {"role": "system", "content": "You are a helpful study assistant. Extract only the most important points."},
        {"role": "user", "content": "Extract 8 to 10 key points from the following notes. Return one point per line, starting with a hyphen.\n\n" + shorten(text)},
    ]
    return groq_chat(messages, temperature=0.4, max_tokens=1000)


def find_json_list(raw):
    raw = raw.strip()
    match = re.search(r"\[.*\]", raw, re.DOTALL)
    if match:
        try:
            return json.loads(match.group(0))
        except json.JSONDecodeError:
            pass
    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        return None


def generate_flashcards(text, count=8):
    messages = [
        {"role": "system", "content": "You are a helpful study assistant. Return only valid JSON, no extra text."},
        {"role": "user", "content": "Create " + str(count) + " flashcards from the following notes. Return only a JSON array like this: [{\"question\": \"...\", \"answer\": \"...\"}]. Keep answers short, one or two lines.\n\n" + shorten(text)},
    ]
    raw = groq_chat(messages, temperature=0.5, max_tokens=2000)
    parsed = find_json_list(raw)
    cards = []
    if parsed:
        for item in parsed:
            if isinstance(item, dict) and item.get("question") and item.get("answer"):
                cards.append({"question": str(item["question"]).strip(), "answer": str(item["answer"]).strip()})
    if cards:
        return cards
    for line in raw.splitlines():
        line = line.strip(" -•\t")
        if "?" in line and len(line) > 5:
            cards.append({"question": line, "answer": "See your notes summary for the answer."})
        if len(cards) >= count:
            break
    if not cards:
        cards = [{"question": "What is the main topic of these notes?", "answer": raw[:200]}]
    return cards


def generate_mcq_quiz(text, difficulty="medium", count=5):
    messages = [
        {"role": "system", "content": "You are a helpful study assistant. Return only valid JSON, no extra text."},
        {"role": "user", "content": "Create " + str(count) + " multiple choice questions from the following notes. Difficulty: " + difficulty + ". Return only a JSON array like this: [{\"question\": \"...\", \"option_a\": \"...\", \"option_b\": \"...\", \"option_c\": \"...\", \"option_d\": \"...\", \"correct_option\": \"a\"}]. correct_option must be one of a, b, c, d.\n\n" + shorten(text)},
    ]
    raw = groq_chat(messages, temperature=0.6, max_tokens=2500)
    parsed = find_json_list(raw)
    questions = []
    if parsed:
        for item in parsed:
            if not isinstance(item, dict) or not item.get("question"):
                continue
            correct = str(item.get("correct_option", "a")).strip().lower()
            if correct not in ("a", "b", "c", "d"):
                correct = "a"
            questions.append({
                "question": str(item["question"]).strip(),
                "option_a": str(item.get("option_a", "Option A")).strip(),
                "option_b": str(item.get("option_b", "Option B")).strip(),
                "option_c": str(item.get("option_c", "Option C")).strip(),
                "option_d": str(item.get("option_d", "Option D")).strip(),
                "correct_option": correct,
                "difficulty": difficulty,
            })
    if questions:
        return questions
    return [{
        "question": "What is the main topic of these notes?",
        "option_a": "The topic covered in the notes",
        "option_b": "An unrelated topic",
        "option_c": "No topic at all",
        "option_d": "None of the above",
        "correct_option": "a",
        "difficulty": difficulty,
    }]


def ask_doubt(note_text, question):
    messages = [
        {"role": "system", "content": "You are a study tutor. Answer only from the notes given below. If the answer is not in the notes, say clearly that it is not in the notes. Keep the answer short and simple."},
        {"role": "user", "content": "Notes:\n" + shorten(note_text, 6000) + "\n\nQuestion: " + question},
    ]
    return groq_chat(messages, temperature=0.4, max_tokens=1000)


def translate_summary(text, language="Urdu"):
    if language.lower() == "urdu":
        target = "Roman Urdu (Urdu written in English letters)"
    else:
        target = "simple English"
    messages = [
        {"role": "system", "content": "You are a translator. Keep the meaning and the structure of the text."},
        {"role": "user", "content": "Translate the following summary into " + target + ".\n\n" + shorten(text, 6000)},
    ]
    return groq_chat(messages, temperature=0.4, max_tokens=2000)
