"""
AI-консультант кофейни «Зерно» — уровень 🟢 База (голый код).

Паттерны:
  - Контекст (база знаний)  -> KNOWLEDGE_BASE в системном промпте
  - Tool Calling            -> инструмент book_table (бронь столика + уведомление владельцу)
  - Gradio                  -> веб-чат внизу файла

LLM бесплатно:
  - Groq (по умолчанию): ключ на https://console.groq.com/keys -> впишите в файл .env
  - Ollama (локально):   LLM_BASE_URL=http://localhost:11434/v1  LLM_MODEL=llama3.1
"""
import csv
import json
import os
from datetime import datetime

import gradio as gr
from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()  # читает секреты из файла .env (он НЕ попадает в Git)

# ---------- Настройки LLM ----------
BASE_URL = os.getenv("LLM_BASE_URL", "https://api.groq.com/openai/v1")
MODEL = os.getenv("LLM_MODEL", "openai/gpt-oss-120b")
API_KEY = os.getenv("GROQ_API_KEY") or "ollama"  # ключ берётся из .env; для Ollama не нужен

client = OpenAI(base_url=BASE_URL, api_key=API_KEY)

# ---------- База знаний (контекст) ----------
KNOWLEDGE_BASE = """
Кофейня «Зерно», ул. Ленина, 12.
Часы работы: пн–пт 8:00–21:00, сб–вс 9:00–22:00.
Меню и цены:
- Эспрессо — 150 ₽
- Капучино — 220 ₽ (0,3 л), 260 ₽ (0,4 л)
- Латте — 240 ₽
- Раф ванильный — 280 ₽
- Чай листовой (чайник) — 250 ₽
- Круассан — 180 ₽, чизкейк — 290 ₽
Альтернативное молоко (овсяное, миндальное) — +50 ₽.
Есть Wi-Fi (пароль у бариста) и розетки у каждого столика.
Можно с собаками, на веранде.
Бронь столика: до 8 гостей, бронь держим 15 минут.
"""

SYSTEM_PROMPT = f"""Ты — дружелюбный консультант кофейни «Зерно». Отвечай кратко, по-русски.
Отвечай ТОЛЬКО по фактам ниже. Если ответа нет в фактах — честно скажи и предложи позвонить: +7 900 000-00-00.

ФАКТЫ:
{KNOWLEDGE_BASE}

Если гость хочет забронировать столик — собери имя, телефон, дату, время и число гостей,
затем вызови инструмент book_table. Не выдумывай данные, спрашивай недостающие."""

# ---------- Инструмент (Tool Calling) ----------
BOOKINGS_FILE = "bookings.csv"


def book_table(name: str, phone: str, date: str, time: str, guests: int) -> str:
    """Сохраняет бронь в CSV и уведомляет владельца."""
    if int(guests) > 8:
        return "Ошибка: максимум 8 гостей на одну бронь."
    is_new = not os.path.exists(BOOKINGS_FILE)
    with open(BOOKINGS_FILE, "a", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        if is_new:
            w.writerow(["created_at", "name", "phone", "date", "time", "guests"])
        w.writerow([datetime.now().isoformat(timespec="seconds"), name, phone, date, time, guests])
    notify_owner(f"☕ Новая бронь: {name}, {phone}, {date} {time}, гостей: {guests}")
    return f"Бронь создана: {name}, {date} в {time}, {guests} чел."


def notify_owner(text: str) -> None:
    """Уведомление владельцу: в консоль + в Telegram, если заданы TG_TOKEN и TG_CHAT_ID."""
    print(text)
    token, chat_id = os.getenv("TG_TOKEN"), os.getenv("TG_CHAT_ID")
    if token and chat_id:
        import urllib.parse
        import urllib.request
        data = urllib.parse.urlencode({"chat_id": chat_id, "text": text}).encode()
        try:
            urllib.request.urlopen(f"https://api.telegram.org/bot{token}/sendMessage", data, timeout=10)
        except Exception as e:
            print("Telegram не отправлен:", e)


TOOLS = [{
    "type": "function",
    "function": {
        "name": "book_table",
        "description": "Забронировать столик в кофейне и уведомить владельца.",
        "parameters": {
            "type": "object",
            "properties": {
                "name": {"type": "string", "description": "Имя гостя"},
                "phone": {"type": "string", "description": "Телефон гостя"},
                "date": {"type": "string", "description": "Дата, например 2026-12-10"},
                "time": {"type": "string", "description": "Время, например 18:30"},
                "guests": {"type": "integer", "description": "Количество гостей"},
            },
            "required": ["name", "phone", "date", "time", "guests"],
        },
    },
}]
TOOL_FUNCS = {"book_table": book_table}


# ---------- Логика чата ----------
def chat(message, history):
    # история из Gradio -> формат OpenAI (в Базе история живёт только в окне чата)
    messages = [{"role": "system", "content": SYSTEM_PROMPT}]
    for m in history:
        if isinstance(m, dict) and isinstance(m.get("content"), str):
            messages.append({"role": m["role"], "content": m["content"]})
    messages.append({"role": "user", "content": message})

    for _ in range(3):  # модель может вызвать инструмент, затем ответить
        resp = client.chat.completions.create(model=MODEL, messages=messages, tools=TOOLS)
        msg = resp.choices[0].message
        if not msg.tool_calls:
            return msg.content
        messages.append(msg)
        for call in msg.tool_calls:
            args = json.loads(call.function.arguments or "{}")
            try:
                result = TOOL_FUNCS[call.function.name](**args)
            except Exception as e:
                result = f"Ошибка инструмента: {e}"
            messages.append({"role": "tool", "tool_call_id": call.id, "content": result})
    return "Извините, не получилось обработать запрос. Попробуйте ещё раз."


# ---------- Веб-интерфейс (Gradio) ----------
CSS = """
.gradio-container {max-width: 760px !important; margin: auto; background: #fbf7f2;}
#header {text-align: center; padding: 18px; border-radius: 16px;
         background: linear-gradient(135deg, #6f4e37, #a47551); color: white;}
#header h1 {margin: 0; color: white;}
#header p {margin: 4px 0 0; opacity: .9; color: white;}
.quick button {background: #f1e4d6 !important; color: #4a3426 !important; border-radius: 20px !important;}
#send {background: #6f4e37 !important; color: white !important;}
"""
THEME = gr.themes.Soft(primary_hue="orange", neutral_hue="stone")


def respond(message, history):
    """Пользователь написал -> добавляем в чат -> получаем ответ бота."""
    if not message.strip():
        return "", history
    try:
        answer = chat(message, history)
    except Exception as e:
        answer = f"⚠️ Ошибка связи с моделью: {e}"
    history = history + [{"role": "user", "content": message},
                         {"role": "assistant", "content": answer}]
    return "", history


def book_from_form(name, phone, date, time, guests):
    """Бронь через форму — без LLM, сразу вызывает инструмент."""
    if not all([name, phone, date, time]):
        return "⚠️ Заполните все поля."
    return "✅ " + book_table(name, phone, date, time, int(guests))


with gr.Blocks(title="Кофейня «Зерно»") as demo:
    gr.HTML('<div id="header"><h1>☕ Кофейня «Зерно»</h1>'
            '<p>ул. Ленина, 12 · пн–пт 8–21 · сб–вс 9–22</p></div>')

    with gr.Tab("💬 Чат"):
        chatbot = gr.Chatbot(
            value=[{"role": "assistant", "content": "Привет! Я консультант «Зерна». Спросите про меню, цены или забронируйте столик 🙂"}],
            height=420, show_label=False,
        )
        with gr.Row(elem_classes="quick"):
            b_menu = gr.Button("☕ Меню и цены", size="sm")
            b_hours = gr.Button("🕐 Часы работы", size="sm")
            b_book = gr.Button("📅 Забронировать", size="sm")
        with gr.Row():
            box = gr.Textbox(placeholder="Напишите вопрос…", show_label=False, scale=5, autofocus=True)
            send = gr.Button("Отправить", elem_id="send", scale=1)

        send.click(respond, [box, chatbot], [box, chatbot])
        box.submit(respond, [box, chatbot], [box, chatbot])
        for btn, text in [(b_menu, "Покажите меню и цены"),
                          (b_hours, "Какие у вас часы работы?"),
                          (b_book, "Хочу забронировать столик")]:
            btn.click(lambda h, t=text: respond(t, h), [chatbot], [box, chatbot])

    with gr.Tab("📅 Бронь столика"):
        gr.Markdown("Заполните форму — владелец сразу получит уведомление.")
        f_name = gr.Textbox(label="Имя")
        f_phone = gr.Textbox(label="Телефон")
        with gr.Row():
            f_date = gr.Textbox(label="Дата", placeholder="2026-12-10")
            f_time = gr.Textbox(label="Время", placeholder="18:30")
        f_guests = gr.Slider(1, 8, value=2, step=1, label="Гостей")
        f_btn = gr.Button("Забронировать", elem_id="send")
        f_out = gr.Markdown()
        f_btn.click(book_from_form, [f_name, f_phone, f_date, f_time, f_guests], f_out)

if __name__ == "__main__":
    demo.launch(server_name="0.0.0.0", server_port=int(os.getenv("PORT", 7860)),
                theme=THEME, css=CSS)
