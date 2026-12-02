import os

import requests
from flask import Flask, request
from google import genai


TELEGRAM_TOKEN = os.environ.get("TELEGRAM_TOKEN", "")
GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY", "")
GEMINI_MODEL = os.environ.get("GEMINI_MODEL", "gemini-2.5-flash-lite")

app = Flask(__name__)


@app.route("/", methods=["GET"])
def home():
    return "Startap Shark Bot is running!", 200


class StartupPitch:
    def __init__(self, author, idea, score, verdict, comment):
        self.author = author
        self.idea = idea
        self.score = score
        self.verdict = verdict
        self.comment = comment

    def format_card(self):
        return (
            f"СТАРТАП-ПИТЧ ОТ: {self.author}\n"
            f"Идея: {self.idea}\n\n"
            f"Оценка инвестора: {self.score}/100\n"
            f"Вердикт: {self.verdict}\n"
            f"Разбор от инвестора: {self.comment}"
        )


class StartupArchive:
    def __init__(self):
        self.pitches = []

    def add_pitch(self, pitch):
        self.pitches.append(pitch)

    def clear(self):
        self.pitches = []

    def get_top(self, limit=5):
        if not self.pitches:
            return []

        sorted_list = bubble_sort_pitches(self.pitches)
        return sorted_list[:limit]

    def format_leaderboard(self):
        top_list = self.get_top()
        if not top_list:
            return "Пока нет ни одного стартапа. Напиши свою первую идею!"

        lines = ["ТОП СТАРТАПОВ ГРУППЫ"]
        for place, pitch in enumerate(top_list, start=1):
            lines.append(
                f"{place}. {pitch.author}. {pitch.score}/100 | {pitch.verdict}\n"
                f"({pitch.comment})"
            )
        return "\n".join(lines)

    
    def format_user_pitches(self,author_name):
        my_list = []
        for pitch in self.pitches:
            if pitch.author == author_name:
                my_list.append(pitch)
        if len(my_list) == 0:
            return f"У тебя пока нет оценненых идей {author_name}. Отправь первый стартап!"
        sorted_my = bubble_sort_pitches(my_list)
        best_score = sorted_my[0].score
        lines = [
            f"Мои стартапы ({author_name})",
            f"Всего идей: {len(sorted_my)} : Личный рекорд: {best_score}/100\n"

        ]
        num = 1
        for pitch in sorted_my:
            lines.append(f"{num}) {pitch.score}/100 ({pitch.verdict}) - {pitch.idea}")
            num += 1
        return "\n".join(lines)
        

    def format_stats(self):
        total = len(self.pitches)
        if total == 0:
            return "Пока нет данных для статистики. Пришли первую идею стартапа!"

        score_sum = 0
        best_pitch = self.pitches[0]
        worst_pitch = self.pitches[0]
        invest_count = 0

        for pitch in self.pitches:
            score_sum += pitch.score

            if pitch.score > best_pitch.score:
                best_pitch = pitch
            if pitch.score < worst_pitch.score:
                worst_pitch = pitch
            if pitch.verdict == "Инвестирую!":
                invest_count += 1

        average = score_sum / total
        return (
            f"Статистика стартапов:\n"
            f"Всего: {total}\n"
            f"Средняя оценка: {average:.1f}/100\n"
            f"Лучший: {best_pitch.author} — {best_pitch.score}/100\n"
            f"Худший: {worst_pitch.author} — {worst_pitch.score}/100\n"
            f"Инвестиционных решений: {invest_count}"
        )


def bubble_sort_pitches(items):
    sorted_list = items.copy()
    n = len(sorted_list)

    for i in range(n):
        swapped = False
        for j in range(n - i - 1):
            if sorted_list[j].score < sorted_list[j + 1].score:
                sorted_list[j], sorted_list[j + 1] = (
                    sorted_list[j + 1],
                    sorted_list[j],
                )
                swapped = True

        if not swapped:
            break

    return sorted_list


def ask_gemini(idea_text):
    if not GEMINI_API_KEY:
        return 0, "Ошибка настройки", "Не задан GEMINI_API_KEY на сервере"

    client = genai.Client(api_key=GEMINI_API_KEY)
    prompt = (
        "Ты харизматичный венчурный инвестор из Астаны (в стиле Shark Tank). "
        "Студент предлагает тебе идею стартапа. Оцени ее с легким юмором, но конструктивно.\n"
        "Ответь строго в таком формате из трех строк:\n"
        "SCORE:<целое число от 1 до 100>\n"
        "VERDICT:<одна из фраз: Инвестирую! / Подумаю. / Мимо>\n"
        "COMMENT:<2-3 коротких предложения: что круто, какой главный риск и один совет>\n"
        f"Идея стартапа: {idea_text}"
    )

    try:
        response = client.models.generate_content(
            model=GEMINI_MODEL,
            contents=prompt,
        )
        raw_text = response.text or ""
    except Exception as error:
        return 0, "Ошибка ИИ", f"Не удалось связаться с Gemini: {error}"

    score = 50
    verdict = "Подумаю"
    comment = raw_text.strip()

    for line in raw_text.strip().splitlines():
        clean_line = line.strip()

        if clean_line.startswith("SCORE:"):
            value = clean_line.removeprefix("SCORE:").strip()
            digits = "".join(ch for ch in value if ch.isdigit())
            if digits:
                score = min(max(int(digits), 1), 100)
        elif clean_line.startswith("VERDICT:"):
            verdict = clean_line.removeprefix("VERDICT:").strip()
        elif clean_line.startswith("COMMENT:"):
            comment = clean_line.removeprefix("COMMENT:").strip()

    return score, verdict, comment


def send_telegram_message(chat_id, text):
    if not TELEGRAM_TOKEN:
        print("Ошибка настройки: TELEGRAM_TOKEN не задан")
        return False

    url = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendMessage"
    payload = {
        "chat_id": chat_id,
        "text": text,
    }

    try:
        response = requests.post(url, json=payload, timeout=10)
        if not response.ok:
            print(f"Ошибка отправки в Telegram: {response.text}")
            return False
        return True
    except Exception as error:
        print(f"Ошибка отправки в Telegram: {error}")
        return False


archive = StartupArchive()

@app.route("/webhook", methods=["POST"])
def webhook():
    data = request.get_json(silent=True)
    if not data or "message" not in data:
        return "OK", 200

    message = data["message"]
    chat_id = message["chat"]["id"]
    username = message.get("from", {}).get("first_name", "Стартапер")
    text = message.get("text", "").strip()

    if not text:
        send_telegram_message(chat_id, "Пришли текстовую идею стартапа!")
        return "OK", 200

    if text == "/start":
        welcome = (
            f"Привет, {username}!\n"
            "Я стартап Shark Bot — ИИ-инвестор\n\n"
            "Напиши мне идею стартапа, и я оценю ее от 1 до 100!\n"
            "/top — рейтинг лучших стартапов\n"
            "/clear — очистить рейтинг\n"
            "/help — помощь"
        )
        send_telegram_message(chat_id, welcome)
    elif text == "/help":
        help_text = (
            "Как пользоваться ботом:\n"
            "1. Просто отправь сообщение с идеей стартапа\n"
            "2. Получи оценку и разбор от ИИ-инвестора\n"
            "3. Нажми /top, чтобы увидеть рейтинг лучших идей"
        )
        send_telegram_message(chat_id, help_text)
    elif text == "/top":
        send_telegram_message(chat_id, archive.format_leaderboard())
    elif text == "/stats":
        send_telegram_message(chat_id, archive.format_stats())
    elif text == "/clear":
        archive.clear()
        send_telegram_message(chat_id, "Рейтинг стартапов очищен. Можно начать раунд с нуля!")
    else:
        score, verdict, comment = ask_gemini(text)
        new_pitch = StartupPitch(username, text, score, verdict, comment)
        archive.add_pitch(new_pitch)
        send_telegram_message(chat_id, new_pitch.format_card())

    return "OK", 200


if __name__ == "__main__":
    app.run(debug=True, port=5000)