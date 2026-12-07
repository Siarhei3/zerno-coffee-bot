# ☕ AI-консультант кофейни «Зерно»

![Python](https://img.shields.io/badge/Python-3.10+-3776AB?logo=python&logoColor=white)
![Gradio](https://img.shields.io/badge/Gradio-UI-F97316?logo=gradio&logoColor=white)
![Groq](https://img.shields.io/badge/LLM-Groq-6f4e37)
![Level](https://img.shields.io/badge/уровень-🟢_База-2ea44f)

Веб-чат на Gradio, который отвечает гостям по меню, ценам и часам работы и бронирует столики.
Уровень задания: 🟢 База, голый Python-код.

## 🚀 Запуск (Windows)
```
git clone https://github.com/Siarhei3/zerno-coffee-bot.git
cd zerno-coffee-bot
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```
Создайте файл `.env` и впишите ключ Groq (бесплатно: https://console.groq.com/keys):
```
GROQ_API_KEY=ваш_ключ
```
Запуск:
```
python app.py
```
Чат: http://localhost:7860/?__theme=light

## ✨ Функции
- Отвечает по базе знаний кофейни (меню, цены, часы, правила).
- Бронирует столик через чат или форму: запись в `bookings.csv` и уведомление владельцу (консоль / Telegram).
- Веб-интерфейс с быстрыми кнопками и вкладкой брони.

## 🧩 Паттерны и где они в коде
| Паттерн | Где |
|---|---|
| Контекст (база знаний) | `KNOWLEDGE_BASE` → `SYSTEM_PROMPT` |
| Tool Calling | `book_table` + `TOOLS`; цикл в `chat()` выполняет вызов и отдаёт результат модели |
| Gradio | `gr.Blocks`: вкладки «Чат» и «Бронь столика» |

## 🤔 Почему голый код
Для базового уровня хватает одного вызова API и одного инструмента — фреймворк добавил бы лишние слои без пользы.

## 🧠 LLM
По умолчанию Groq (`openai/gpt-oss-120b`), бесплатный тариф.
Локально без ключа — Ollama: в `.env` укажите `LLM_BASE_URL=http://localhost:11434/v1` и `LLM_MODEL=llama3.1`.
